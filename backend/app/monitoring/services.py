"""C11 business rules: IIC's monitoring view of active mentorships (US-17), with the flags of US-21.

The view reads what the scheduled checks stored: the flags in MONITORING_FLAG (escalations.py raises
and resolves them) and the runs in CHECK_RUN. It shows dates, counts and progress statuses only; never
what was discussed, and never a session's private note (Milestone 2 design, C11 and C14).
"""

from datetime import timedelta

from sqlalchemy.orm import joinedload, selectinload

from ..cases.models import CaseRecord
from ..extensions import db
from ..mentorships.models import Mentorship
from ..models import as_utc
from ..problems.models import Problem
from ..settings.services import timing_hours
from . import escalations, flags
from .models import CheckRun, SentReminder

# Flag types in the order the view lists them; a row's flags come in this order too.
FLAG_TYPES = (flags.REASSIGNMENT_NEEDED, flags.FIRST_SESSION_OVERDUE, flags.INACTIVE, flags.FEEDBACK_OVERDUE)

# The windows the view explains its flags with: name in the response -> (C4 rule, default hours, unit).
# The feedback defaults are the design's, until the checkpoint reminders (SCRUM-136) define them.
WINDOWS = {
    "accept_hours": ("assignment_response", escalations.ASSIGNMENT_RESPONSE_HOURS, "hours"),
    "reminder_hours": ("assignment_reminder", escalations.ASSIGNMENT_REMINDER_HOURS, "hours"),
    "first_session_days": ("first_session_overdue", escalations.FIRST_SESSION_OVERDUE_HOURS, "days"),
    "inactive_days": ("session_inactive", escalations.INACTIVE_HOURS, "days"),
    "reassign_days": ("reassignment_needed", escalations.REASSIGN_AFTER_INACTIVE_HOURS, "days"),
    "feedback_days": ("feedback_checkpoint", 14 * 24, "days"),
    "feedback_overdue_days": ("feedback_overdue", 7 * 24, "days"),
}


def active_flags(mentorship: Mentorship) -> list[str]:
    raised = {flag.flag_type for flag in mentorship.monitoring_flags if flag.status == "active"}
    return [flag_type for flag_type in FLAG_TYPES if flag_type in raised]


def serialize_row(mentorship: Mentorship) -> dict:
    """One active mentorship: who, since when, how many sessions, the latest progress, and its flags."""
    held = [s for s in mentorship.sessions if s.status == "held"]
    latest = max(mentorship.feedbacks, key=lambda f: (as_utc(f.submitted_at), f.id), default=None)
    open_case = next((case for case in mentorship.cases if case.status == "under_review"), None)
    return {
        "id": mentorship.id,
        "student": mentorship.problem.student.name,
        "mentor": mentorship.mentor.name,
        "started_at": escalations.accepted_at(mentorship),
        "logged": len(held),
        "confirmed": sum(1 for s in held if s.confirmed_by_user_id is not None),
        "last_session": escalations.last_held_at(mentorship),
        "progress": latest.progress_status if latest else None,
        "comment": latest.comments if latest else None,
        "flags": active_flags(mentorship),
        "case_id": open_case.id if open_case else None,
    }


def rows(flag: str | None = None) -> list[dict]:
    """Every active mentorship, flagged ones first (most flags first), then the longest running."""
    mentorships = (
        db.session.query(Mentorship)
        .filter_by(status="active")
        .options(  # load what each row shows in a few queries, not a few per row
            joinedload(Mentorship.problem).joinedload(Problem.student),
            joinedload(Mentorship.mentor),
            selectinload(Mentorship.sessions),
            selectinload(Mentorship.feedbacks),
            selectinload(Mentorship.cases),
            selectinload(Mentorship.monitoring_flags),
        )
        .all()
    )
    result = [serialize_row(m) for m in mentorships]
    if flag is not None:
        result = [row for row in result if flag in row["flags"]]
    return sorted(result, key=lambda row: (-len(row["flags"]), row["started_at"], row["id"]))


def open_cases() -> list[dict]:
    """Cases still waiting for IIC's decision (US-18), oldest first. Their details are on the case page."""
    cases = (
        db.session.query(CaseRecord)
        .filter_by(status="under_review")
        .options(
            joinedload(CaseRecord.mentorship).joinedload(Mentorship.problem).joinedload(Problem.student),
            joinedload(CaseRecord.mentorship).joinedload(Mentorship.mentor),
        )
        .order_by(CaseRecord.opened_at, CaseRecord.id)
        .all()
    )
    return [
        {
            "id": case.id,
            "case_type": case.case_type,
            "status": case.status,
            "opened_at": case.opened_at,
            "mentorship_id": case.mentorship_id,
            "student": case.mentorship.problem.student.name,
            "mentor": case.mentorship.mentor.name,
        }
        for case in cases
    ]


def _in_unit(hours: int, unit: str) -> float:
    if unit == "hours":
        return hours
    days = hours / 24
    return int(days) if days.is_integer() else round(days, 1)


def window_settings() -> dict:
    """The current timing windows, which IIC can change (C4), in the units the view shows them in."""
    return {name: _in_unit(timing_hours(rule, default), unit) for name, (rule, default, unit) in WINDOWS.items()}


def daily_checks() -> dict:
    """When the checks last ran, which failed, and how many reminders went out in the day up to that run."""
    last = db.session.query(CheckRun).order_by(CheckRun.ran_at.desc(), CheckRun.id.desc()).first()
    if last is None:
        return {"last_run": None, "reminders": 0, "failed": []}
    ran_at = as_utc(last.ran_at)
    reminders = (
        db.session.query(SentReminder)
        .filter(SentReminder.sent_at > ran_at - timedelta(days=1), SentReminder.sent_at <= ran_at)
        .count()
    )
    return {"last_run": ran_at, "reminders": reminders, "failed": last.failed.split(", ") if last.failed else []}


def monitoring_view(flag: str | None = None) -> dict:
    return {"rows": rows(flag), "cases": open_cases(), "settings": window_settings(), "daily_checks": daily_checks()}
