"""US-24: IIC's review of one mentorship's feedback (I8), and the wellbeing flag on a student's feedback.

The review shows both sides' feedback, the session dates and durations (never what was said, and never
a session's private note), the goal and next steps, and the latest wellbeing flag.

When a student's feedback is saved, the wellbeing check (ai/wellbeing.py) reads its comment. If the
comment may need IIC's attention, the mentorship gets a wellbeing flag that points to it, which shows on
the monitoring view. A mentorship has at most one open wellbeing flag: a newer flagged comment moves it.
Only IIC closes it, with "I'll follow up" (reviewed) or "Not a concern" (dismissed). The check never
contacts anyone and never changes the mentorship.
"""

import threading

from flask import current_app
from flask_smorest import abort
from sqlalchemy import and_, or_

from ..ai import wellbeing
from ..audit import services as audit
from ..audit.models import AuditLog
from ..auth.models import User
from ..extensions import db
from ..feedback.models import Feedback
from ..mentorships.access import participant_side
from ..mentorships.models import Mentorship
from ..mentorships.services import load_steps
from ..models import as_utc, utcnow
from . import flags
from .escalations import accepted_at
from .models import MonitoringFlag

REVIEWED, DISMISSED = "reviewed", "dismissed"
OUTCOMES = {REVIEWED: "I'll follow up", DISMISSED: "Not a concern"}
SIDES = {"student": "Student", "mentor": "Mentor"}


def get_mentorship(mentorship_id: int) -> Mentorship:
    mentorship = db.session.get(Mentorship, mentorship_id)
    if mentorship is None:
        abort(404, message=f"No mentorship with ID {mentorship_id}.")
    return mentorship


def latest_wellbeing_flag(mentorship: Mentorship) -> MonitoringFlag | None:
    """The open wellbeing flag, or else the latest one IIC closed."""
    raised = [flag for flag in mentorship.monitoring_flags if flag.flag_type == flags.WELLBEING]
    return max(raised, key=lambda flag: (flag.status == "active", as_utc(flag.raised_at), flag.id or 0), default=None)


def serialize_flag(flag: MonitoringFlag | None) -> dict | None:
    if flag is None:
        return None
    return {
        "feedback_id": flag.feedback_id,
        "quote": flag.quote,
        "why": flag.reason,
        "source": flag.source,
        "status": "open" if flag.status == "active" else flag.outcome,
        "raised_at": flag.raised_at,
        "resolved_at": flag.resolved_at,
    }


def history(mentorship: Mentorship) -> list[AuditLog]:
    """The mentorship's audit entries and its feedback's, newest first."""
    feedback_ids = [item.id for item in mentorship.feedbacks]
    return (
        audit.entries()
        .filter(
            or_(
                and_(AuditLog.entity_type == "mentorship", AuditLog.entity_id == mentorship.id),
                and_(AuditLog.entity_type == "feedback", AuditLog.entity_id.in_(feedback_ids)),
            )
        )
        .all()
    )


def review(mentorship_id: int) -> dict:
    mentorship = get_mentorship(mentorship_id)
    sessions = sorted(
        mentorship.sessions, key=lambda s: (as_utc(s.held_at or s.planned_at or s.created_at), s.id), reverse=True
    )
    feedback = sorted(mentorship.feedbacks, key=lambda f: (as_utc(f.submitted_at), f.id), reverse=True)
    open_case = next((case for case in mentorship.cases if case.status == "under_review"), None)
    return {
        "id": mentorship.id,
        "status": mentorship.status,
        "student": mentorship.problem.student.name,
        "mentor": mentorship.mentor.name,
        "started_at": accepted_at(mentorship),
        "case_id": open_case.id if open_case else None,
        "goal": mentorship.goal,
        "steps": load_steps(mentorship),
        "sessions": [
            {
                "id": s.id,
                "date": as_utc(s.held_at or s.planned_at or s.created_at).date(),
                "duration": s.duration_minutes,
                "status": s.status,
                "confirmed": s.confirmed_by_user_id is not None,
            }
            for s in sessions
        ],
        "feedback": [
            {
                "id": item.id,
                "date": item.submitted_at,
                "from": SIDES[participant_side(mentorship, item.author)],
                "progress": item.progress_status,
                "comment": item.comments,
            }
            for item in feedback
        ],
        "flag": serialize_flag(latest_wellbeing_flag(mentorship)),
        "history": history(mentorship),
    }


def check_feedback(feedback: Feedback) -> MonitoringFlag | None:
    """Run the wellbeing check on a student's saved feedback, and flag the mentorship if it needs IIC.

    Called after the feedback is committed, so a failing check never loses it.
    """
    try:
        verdict = wellbeing.check(feedback.comments)
        if verdict is None:
            return None
        mentorship = feedback.mentorship
        flag = flags.active_flag(mentorship, flags.WELLBEING)
        moved = flag is not None
        if flag is None:
            flag = MonitoringFlag(mentorship=mentorship, flag_type=flags.WELLBEING, status="active")
            db.session.add(flag)
        flag.feedback_id, flag.raised_at = feedback.id, utcnow()
        flag.quote, flag.reason, flag.source = verdict["quote"], verdict["why"], verdict["source"]
        checker = "AI" if verdict["source"] == "model" else "rule-based"
        audit.record(
            "raise_flag",
            "mentorship",
            mentorship.id,
            actor=None,
            details=(
                f"Wellbeing check ({checker}) {'moved the flag to' if moved else 'flagged'} the student's "
                f"feedback {feedback.id}."
            ),
        )
        db.session.commit()
        return flag
    except Exception:  # the feedback is saved: a bug in the check must not fail the student's request
        db.session.rollback()
        current_app.logger.exception("The wellbeing check failed for feedback %s.", feedback.id)
        return None


def schedule_wellbeing_check(feedback: Feedback) -> threading.Thread | None:
    """Run the wellbeing check asynchronously after the response, or inline during synchronous tests."""
    run_async = current_app.config.get("ASYNC_WELLBEING_CHECK")
    if run_async is None:
        run_async = not current_app.testing
    if not run_async:
        check_feedback(feedback)
        return None

    app = current_app._get_current_object()
    feedback_id = feedback.id

    def _run() -> None:
        with app.app_context():
            loaded = db.session.get(Feedback, feedback_id)
            if loaded is not None:
                check_feedback(loaded)

    thread = threading.Thread(target=_run, name=f"wellbeing-check-{feedback_id}", daemon=True)
    thread.start()
    return thread


def resolve_wellbeing_flag(mentorship_id: int, outcome: str, *, actor: User) -> dict:
    mentorship = get_mentorship(mentorship_id)
    flag = flags.active_flag(mentorship, flags.WELLBEING)
    if flag is None:
        abort(409, message="This mentorship has no open wellbeing flag.")
    flag.status, flag.outcome, flag.resolved_at, flag.resolved_by = "resolved", outcome, utcnow(), actor
    audit.record(
        "resolve_flag", "mentorship", mentorship.id, actor=actor, details=f"Wellbeing flag: {OUTCOMES[outcome]}."
    )
    db.session.commit()
    return serialize_flag(flag)
