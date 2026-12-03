"""C7 business rules for a mentorship: goal, next steps, reaching out and the student's view (US-05, US-06)."""

import json
import re
import uuid
from datetime import datetime, timedelta

from flask_smorest import abort
from sqlalchemy import func

from ..audit import services as audit
from ..auth.models import User
from ..extensions import db
from ..feedback.models import Feedback
from ..models import as_utc, utcnow
from ..monitoring import flags
from ..problems.models import Problem
from ..sessions.services import serialize_session
from ..settings.services import timing_hours
from .access import participant_side, require_participant_or_iic
from .models import Mentorship

LEGACY_STEP = re.compile(r"(?:^|\s)\d+\.\s*|\s*;\s*|\n+")


def active_mentorship_for(student_id: int) -> Mentorship | None:
    """The student's current mentorship, if a mentor has accepted and it has not ended."""
    return (
        db.session.query(Mentorship)
        .join(Problem)
        .filter(Problem.student_id == student_id, Mentorship.status == "active")
        .order_by(Mentorship.assigned_at.desc(), Mentorship.id.desc())
        .first()
    )


def end_by_iic(mentorship: Mentorship, *, reason: str, details: str, actor: User) -> None:
    """IIC ends a mentorship: it frees the mentor's capacity, resolves its flags and is logged.

    `reason` is kept on the mentorship; `details` goes in the audit log. The caller tells people.
    """
    now = utcnow()
    mentorship.status = "ended_by_iic"
    mentorship.ended_at = now
    mentorship.end_reason = reason
    flags.resolve(mentorship, now=now)
    audit.record("end_mentorship", "mentorship", mentorship.id, actor=actor, details=details)


def get_participant_mentorship(mentorship_id: int, *, user: User) -> Mentorship:
    mentorship = db.session.get(Mentorship, mentorship_id)
    if mentorship is None:
        abort(404, message=f"No mentorship with ID {mentorship_id}.")
    participant_side(mentorship, user)
    return mentorship


def get_readable_mentorship(mentorship_id: int, *, user: User) -> Mentorship:
    mentorship = db.session.get(Mentorship, mentorship_id)
    if mentorship is None:
        abort(404, message=f"No mentorship with ID {mentorship_id}.")
    require_participant_or_iic(mentorship, user)
    return mentorship


def _parse_completed_at(value) -> datetime | None:
    if not value:
        return None
    if isinstance(value, datetime):
        return as_utc(value)
    try:
        return as_utc(datetime.fromisoformat(str(value)))
    except ValueError:
        return None


def load_steps(mentorship: Mentorship) -> list[dict]:
    """Next steps are stored as JSON. Older rows hold plain text, which is split into steps."""
    text = (mentorship.next_steps or "").strip()
    if not text:
        return []
    try:
        data = json.loads(text)
    except (TypeError, ValueError):
        data = None
    if isinstance(data, list):
        steps = []
        for index, item in enumerate(data):
            if isinstance(item, dict) and item.get("text"):
                done = bool(item.get("done")) or item.get("status") == "done"
                completed_at = _parse_completed_at(item.get("completed_at")) if done else None
                steps.append(
                    {
                        "id": str(item.get("id") or f"step-{index + 1}"),
                        "text": str(item["text"]),
                        "status": "done" if done else "open",
                        "done": done,
                        "completed_at": completed_at,
                    }
                )
            elif isinstance(item, str) and item.strip():
                steps.append(
                    {
                        "id": f"step-{index + 1}",
                        "text": item.strip(),
                        "status": "open",
                        "done": False,
                        "completed_at": None,
                    }
                )
        return steps
    return [
        {"id": f"step-{index + 1}", "text": part.strip(), "status": "open", "done": False, "completed_at": None}
        for index, part in enumerate(part for part in LEGACY_STEP.split(text) if part.strip())
    ]


def save_steps(mentorship: Mentorship, steps: list[dict]) -> None:
    serializable = [
        {
            "id": step["id"],
            "text": step["text"],
            "status": step["status"],
            "done": bool(step["done"]),
            "completed_at": (
                step["completed_at"].isoformat()
                if isinstance(step.get("completed_at"), datetime)
                else step.get("completed_at")
            ),
        }
        for step in steps
    ]
    mentorship.next_steps = json.dumps(serializable)


def checkpoint_due(mentorship: Mentorship):
    """The student's next feedback checkpoint: the last student feedback plus IIC's interval."""
    hours = timing_hours("feedback_checkpoint", 336)
    student_user_id = mentorship.problem.student.user_id
    latest = (
        db.session.query(func.max(Feedback.submitted_at))
        .filter(Feedback.mentorship_id == mentorship.id, Feedback.author_user_id == student_user_id)
        .scalar()
    )
    base = latest or mentorship.reached_out_at or mentorship.assigned_at or utcnow()
    return (base + timedelta(hours=hours)).date()


def serialize_mentor(mentor) -> dict:
    biography = (mentor.biography or "").strip()
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", biography) if part.strip()]
    experience = sentences[:3] or ([mentor.organisation] if mentor.organisation else [])
    slots = ", ".join(f"{slot.day_of_week} {slot.start_time}–{slot.end_time}" for slot in mentor.availabilities)
    availability = slots or "Flexible"
    return {
        "name": mentor.name,
        "headline": mentor.organisation or (sentences[0] if sentences else "Mentor"),
        "contact": mentor.user.email,
        "channel": mentor.preferred_channel or "Google Meet",
        "availability": availability,
        "time_zone": mentor.time_zone or "Asia/Kolkata",
        "expertise": [tag.name for tag in mentor.tags],
        "experience": experience,
    }


def serialize_mentorship(mentorship: Mentorship, viewer: User) -> dict:
    """A participant's view of the mentorship. case_open covers only the cases the viewer raised: the
    other participant hears about a case only when IIC decides it (C8)."""
    held = [session for session in mentorship.sessions if session.status == "held"]
    return {
        "id": mentorship.id,
        "status": mentorship.status,
        "goal": mentorship.goal,
        "steps": load_steps(mentorship),
        "assigned_at": mentorship.assigned_at,
        "answered_at": mentorship.answered_at,
        "reached_out_at": mentorship.reached_out_at,
        "ended_at": mentorship.ended_at,
        "end_reason": mentorship.end_reason,
        "checkpoint_due": checkpoint_due(mentorship),
        "case_open": any(
            case.status == "under_review" and case.reporter_user_id == viewer.id for case in mentorship.cases
        ),
        "topics": [tag.name for tag in mentorship.problem.tags],
        "mentor": serialize_mentor(mentorship.mentor),
        "sessions": [serialize_session(session) for session in mentorship.sessions],
        "logged_sessions": len(held),
        "confirmed_sessions": sum(1 for session in held if session.confirmed_by_user_id is not None),
    }


def mark_reached_out(mentorship: Mentorship, *, actor: User) -> None:
    if mentorship.reached_out_at is None:
        mentorship.reached_out_at = utcnow()
        audit.record(
            "mark_reached_out",
            "mentorship",
            mentorship.id,
            actor=actor,
            details="Student made first contact.",
        )
        db.session.commit()


def update_goal(mentorship: Mentorship, goal: str, *, actor: User) -> Mentorship:
    mentorship.goal = goal.strip()
    audit.record("update_goal", "mentorship", mentorship.id, actor=actor, details="Mentorship goal updated.")
    db.session.commit()
    return mentorship


def add_step(mentorship: Mentorship, text: str, *, actor: User) -> list[dict]:
    steps = load_steps(mentorship)
    steps.append(
        {
            "id": uuid.uuid4().hex,
            "text": text.strip(),
            "status": "open",
            "done": False,
            "completed_at": None,
        }
    )
    save_steps(mentorship, steps)
    audit.record("add_next_step", "mentorship", mentorship.id, actor=actor, details="Next step added.")
    db.session.commit()
    return steps


def toggle_step(mentorship: Mentorship, step_id: str, *, actor: User) -> list[dict]:
    steps = load_steps(mentorship)
    step = next((item for item in steps if item["id"] == step_id), None)
    if step is None:
        abort(404, message=f"No next step with ID {step_id}.")
    done = not step["done"]
    step["done"] = done
    step["status"] = "done" if done else "open"
    step["completed_at"] = utcnow() if done else None
    save_steps(mentorship, steps)
    audit.record(
        "toggle_next_step",
        "mentorship",
        mentorship.id,
        actor=actor,
        details="Next step marked done or not done.",
    )
    db.session.commit()
    return steps


def delete_step(mentorship: Mentorship, step_id: str, *, actor: User) -> list[dict]:
    steps = load_steps(mentorship)
    if not any(item["id"] == step_id for item in steps):
        abort(404, message=f"No next step with ID {step_id}.")
    steps = [item for item in steps if item["id"] != step_id]
    save_steps(mentorship, steps)
    audit.record("delete_next_step", "mentorship", mentorship.id, actor=actor, details="Next step removed.")
    db.session.commit()
    return steps
