"""C11: raise and resolve the monitoring flags on a mentorship (Milestone 2 design, 1.7: flags belong to C11).

    from app.monitoring import flags

    flags.raise_flag(mentorship, flags.INACTIVE, now=now, rule="session_inactive")
    flags.resolve(mentorship, flags.INACTIVE, now=now)

A mentorship has at most one active flag of each type, so raising one that is already active does
nothing. Raising and resolving are recorded in the audit log, with no actor: the checks do them. Like
notify(), both join the current change, which the caller commits.

The wellbeing flag (US-24) is raised by the check on a student's feedback and resolved only by IIC's
answer (monitoring/review.py), so resolve() without a flag type leaves it open.
"""

from datetime import datetime

from ..audit import services as audit
from ..extensions import db
from ..mentorships.models import Mentorship
from ..settings.models import TimingWindow
from .models import MonitoringFlag

WELLBEING = "wellbeing"
FIRST_SESSION_OVERDUE = "first_session_overdue"
INACTIVE = "inactive"
FEEDBACK_OVERDUE = "feedback_overdue"
REASSIGNMENT_NEEDED = "reassignment_needed"

LABELS = {
    WELLBEING: "Wellbeing check",
    FIRST_SESSION_OVERDUE: "First session overdue",
    INACTIVE: "Inactive",
    FEEDBACK_OVERDUE: "Feedback overdue",
    REASSIGNMENT_NEEDED: "Reassignment needed",
}


def active_flag(mentorship: Mentorship, flag_type: str) -> MonitoringFlag | None:
    return next(
        (flag for flag in mentorship.monitoring_flags if flag.flag_type == flag_type and flag.status == "active"),
        None,
    )


def raise_flag(mentorship: Mentorship, flag_type: str, *, now: datetime, rule: str, details: str = "") -> bool:
    """Flag the mentorship unless it already has this flag. Returns whether it was raised now.

    rule is the timing window that set it off, kept with the flag.
    """
    if active_flag(mentorship, flag_type) is not None:
        return False
    window = db.session.query(TimingWindow).filter_by(rule_name=rule).one_or_none()
    flag = MonitoringFlag(
        mentorship=mentorship, flag_type=flag_type, status="active", raised_at=now, timing_window=window
    )
    db.session.add(flag)
    db.session.flush()
    audit.record(
        "raise_flag",
        "mentorship",
        mentorship.id,
        actor=None,
        details=f"{LABELS[flag_type]}. {details}".strip(),
    )
    return True


def resolve(mentorship: Mentorship, flag_type: str | None = None, *, now: datetime) -> int:
    """Resolve the mentorship's active flags of this type, or all but the wellbeing flag. Returns how many."""
    resolved = 0
    for flag in mentorship.monitoring_flags:
        if flag.status == "active" and (
            flag.flag_type == flag_type or (flag_type is None and flag.flag_type != WELLBEING)
        ):
            flag.status = "resolved"
            flag.resolved_at = now
            audit.record(
                "resolve_flag", "mentorship", mentorship.id, actor=None, details=f"{LABELS[flag.flag_type]} resolved."
            )
            resolved += 1
    return resolved
