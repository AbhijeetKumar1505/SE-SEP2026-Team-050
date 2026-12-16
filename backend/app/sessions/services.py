"""C9 business rules for sessions (US-11). A session records when, where and how long, never content."""

from datetime import datetime, timedelta
from datetime import time as clock_time

from flask_smorest import abort

from ..audit import services as audit
from ..auth.models import User
from ..extensions import db
from ..mentorships.access import participant_side
from ..mentorships.models import Mentorship
from ..models import as_utc, utcnow
from ..monitoring import flags
from ..monitoring.escalations import INACTIVE_HOURS
from ..settings.services import timing_hours
from .models import Session


def get_mentorship(mentorship_id: int) -> Mentorship:
    mentorship = db.session.get(Mentorship, mentorship_id)
    if mentorship is None:
        abort(404, message=f"No mentorship with ID {mentorship_id}.")
    return mentorship


def get_participant_session(session_id: int, *, user: User) -> Session:
    session = db.session.get(Session, session_id)
    if session is None:
        abort(404, message=f"No session with ID {session_id}.")
    participant_side(session.mentorship, user)
    return session


def serialize_session(session: Session) -> dict:
    when = session.held_at or session.planned_at or session.created_at or utcnow()
    logged_by_id = session.logged_by_user_id
    if logged_by_id == session.mentorship.problem.student.user_id:
        logged_by = "student"
    elif logged_by_id == session.mentorship.mentor.user_id:
        logged_by = "mentor"
    else:
        logged_by = None
    planned_at = as_utc(session.planned_at) if session.planned_at else None
    held_at = as_utc(session.held_at) if session.held_at else None
    planned_time = planned_at.strftime("%H:%M") if session.status == "planned" and planned_at else None
    return {
        "id": session.id,
        "date": when.date(),
        "time": planned_time,
        "planned_at": planned_at if session.status == "planned" else None,
        "held_at": held_at if session.status == "held" else None,
        "duration": session.duration_minutes,
        "topic": session.topic_category,
        "channel": session.channel,
        "link": session.meeting_link,
        "status": session.status,
        "confirmed": session.confirmed_by_user_id is not None,
        "logged_by": logged_by,
    }


def _resolve_when(values: dict) -> datetime:
    scheduled_at = values.get("scheduled_at")
    if scheduled_at is not None:
        return as_utc(scheduled_at)
    day = values.get("date")
    if day is None:
        abort(422, message="Choose a date.", errors={"json": {"date": ["Choose a date."]}})
    raw_time = values.get("time")
    if values["status"] == "planned" and raw_time is None:
        abort(422, message="Choose a start time.", errors={"json": {"time": ["Choose a start time."]}})
    return as_utc(datetime.combine(day, raw_time or clock_time(0, 0)))


def _apply_values(session: Session, mentorship: Mentorship, values: dict, *, user: User) -> None:
    when = _resolve_when(values)
    now = utcnow()
    if values["status"] == "planned":
        if when <= now:
            abort(
                422,
                message="A planned session must be in the future.",
                errors={"json": {"date": ["A planned session must be in the future."]}},
            )
    else:
        if when > now:
            abort(
                422,
                message="A held session cannot be in the future.",
                errors={"json": {"date": ["A held session cannot be in the future."]}},
            )
        if values.get("duration") is None:
            abort(
                422,
                message="Enter how long the session lasted.",
                errors={"json": {"duration": ["Enter how long the session lasted (5 to 240 minutes)."]}},
            )

    session.status = values["status"]
    session.channel = values.get("channel") or "Google Meet"
    session.logged_by_user_id = user.id
    session.confirmed_by_user_id = None  # an edit needs confirming again
    if values["status"] == "planned":
        session.planned_at = when
        session.held_at = None
        session.duration_minutes = None
        session.topic_category = None
        session.meeting_link = values.get("link")
    else:
        session.held_at = when
        session.duration_minutes = values.get("duration")
        session.topic_category = (values.get("topic") or "").strip() or None
        session.meeting_link = None
        _resolve_activity_flags(mentorship, held_at=when, now=now)


def _resolve_activity_flags(mentorship: Mentorship, *, held_at: datetime, now: datetime) -> None:
    """Resolve session-inactivity flags immediately when a recent held session is saved."""
    flags.resolve(mentorship, flags.FIRST_SESSION_OVERDUE, now=now)
    window = timedelta(hours=timing_hours("session_inactive", INACTIVE_HOURS))
    if now - held_at < window:
        flags.resolve(mentorship, flags.INACTIVE, now=now)


def create_session(values: dict, *, user: User) -> Session:
    mentorship_id = values.get("mentorship_id")
    if mentorship_id is None:
        abort(422, message="mentorship_id is required.")
    mentorship = get_mentorship(mentorship_id)
    participant_side(mentorship, user)
    if mentorship.status != "active":
        abort(409, message="Only an active mentorship can log or schedule sessions.")
    session = Session(mentorship_id=mentorship.id, status=values["status"])
    _apply_values(session, mentorship, values, user=user)
    db.session.add(session)
    db.session.flush()
    audit.record("log_session", "session", session.id, actor=user, details="Session details saved.")
    db.session.commit()
    return session


def update_session(session: Session, values: dict, *, user: User) -> Session:
    _apply_values(session, session.mentorship, values, user=user)
    audit.record("update_session", "session", session.id, actor=user, details="Session details edited.")
    db.session.commit()
    return session


def confirm_session(session: Session, *, user: User) -> Session:
    if session.confirmed_by_user_id is not None:
        abort(409, message="This session is already confirmed.")
    if session.logged_by_user_id == user.id:
        abort(409, message="The other participant confirms a session you logged.")
    session.confirmed_by_user_id = user.id
    audit.record(
        "confirm_session",
        "session",
        session.id,
        actor=user,
        details="Session confirmed by the other participant.",
    )
    db.session.commit()
    return session


def cancel_session(session: Session, *, user: User) -> Session:
    if session.status != "planned":
        abort(409, message="Only a planned session can be cancelled.")
    session.status = "cancelled"
    audit.record("cancel_session", "session", session.id, actor=user, details="Planned session cancelled.")
    db.session.commit()
    return session
