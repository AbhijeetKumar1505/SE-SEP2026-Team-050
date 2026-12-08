"""C11: the checks that `flask run-checks` runs (Milestone 2 design: "Daily checks, started by the scheduler").

A check is a function that takes the time the checks run at and returns how many reminders it sent or
flags it raised. Every check must be safe to run again at any moment, so the scheduler can run them as
often as it likes:
- send reminders with reminders.send_once, which never sends the same one twice;
- read each window from C4 with timing_hours, so IIC can change it, with the design's value as default;
- use the time it is given, never the clock, so tests and demos can choose the time.

Add a check by writing its function here, or in a module of its own like escalations.py (US-21), and
listing it in CHECKS. Still to come: the checkpoint reminders and Feedback overdue flag of US-12 (SCRUM-136).
"""

from collections.abc import Callable
from datetime import datetime, timedelta

from ..extensions import db
from ..feedback.models import Feedback
from ..mentorships.models import Mentorship
from ..models import as_utc
from ..sessions.models import Session as MentoringSession
from ..settings.services import timing_hours
from . import escalations, flags
from .reminders import send_once

SESSION_REMINDER_HOURS = 24  # US-11: "an email reminder 24 hours before it"
FEEDBACK_CHECKPOINT_HOURS = 14 * 24  # US-12: two weeks
FEEDBACK_OVERDUE_HOURS = 7 * 24  # US-12: 7 days after checkpoint is due


def session_reminders(now: datetime) -> int:
    """US-11: remind both participants of a planned session once, in the 24 hours before it.

    A session that is moved to another time is reminded again: the reminder is kept per planned time.
    """
    horizon = now + timedelta(hours=timing_hours("session_reminder", SESSION_REMINDER_HOURS))
    planned = (
        db.session.query(MentoringSession)
        .join(Mentorship)
        .filter(
            MentoringSession.status == "planned",
            MentoringSession.planned_at.is_not(None),
            Mentorship.status == "active",
        )
        .all()
    )
    sent = 0
    for session in planned:
        starts = as_utc(session.planned_at)
        if not now < starts <= horizon:
            continue
        mentorship = session.mentorship
        student = mentorship.problem.student
        mentor = mentorship.mentor
        details = {
            "date": starts.strftime("%d %b %Y"),
            "time": starts.strftime("%H:%M"),
            "channel": session.channel or "Google Meet",
            "meeting_link": f" Meeting link: {session.meeting_link}" if session.meeting_link else "",
        }
        participants = (
            (student.user, student.name, mentor.name, "/student/mentorship"),
            (mentor.user, mentor.name, student.name, f"/mentor/mentorships/{mentorship.id}"),
        )
        for user, name, other_name, link in participants:
            if user is None:
                continue
            sent += send_once(
                "session_reminder",
                session.id,
                user,
                "session_reminder",
                now=now,
                occurrence=int(starts.timestamp()) // 60,  # the planned minute, so a moved session is reminded again
                link=link,
                name=name,
                other_name=other_name,
                **details,
            )
    return sent


def _latest_mentor_feedback(mentorship: Mentorship) -> Feedback | None:
    mentor_user_id = mentorship.mentor.user_id
    return max(
        (f for f in mentorship.feedbacks if f.author_user_id == mentor_user_id),
        key=lambda f: (as_utc(f.submitted_at), f.id),
        default=None,
    )


def mentor_checkpoint_at(mentorship: Mentorship) -> datetime:
    """When the mentor's next progress feedback is due (US-12): their latest feedback, or else their
    acceptance, plus IIC's checkpoint interval. The same rule as the reminder and the overdue flag below,
    for the mentor's own pages."""
    interval = timedelta(hours=timing_hours("feedback_checkpoint", FEEDBACK_CHECKPOINT_HOURS))
    latest = _latest_mentor_feedback(mentorship)
    base = as_utc(latest.submitted_at) if latest is not None else escalations.accepted_at(mentorship)
    return base + interval


def feedback_reminders(now: datetime) -> int:
    """US-12: remind each active mentorship's mentor once when a feedback checkpoint falls due."""
    interval = timedelta(hours=timing_hours("feedback_checkpoint", FEEDBACK_CHECKPOINT_HOURS))
    active = db.session.query(Mentorship).filter_by(status="active").order_by(Mentorship.id).all()
    sent = 0
    for mentorship in active:
        mentor = mentorship.mentor
        if mentor.user is None:
            continue
        latest = _latest_mentor_feedback(mentorship)
        base = as_utc(latest.submitted_at) if latest is not None else escalations.accepted_at(mentorship)
        if now < base + interval:
            continue
        occurrence = latest.id if latest is not None else 0
        sent += send_once(
            "feedback_checkpoint",
            mentorship.id,
            mentor.user,
            "feedback_checkpoint_reminder",
            now=now,
            occurrence=occurrence,
            link=f"/mentor/mentorships/{mentorship.id}",
            mentor_name=mentor.name,
            student_name=mentorship.problem.student.name,
        )
    return sent


def feedback_overdue(now: datetime) -> int:
    """US-12: flag Feedback overdue 7 days after the mentor's feedback checkpoint is due."""
    interval = timedelta(hours=timing_hours("feedback_checkpoint", FEEDBACK_CHECKPOINT_HOURS))
    grace = timedelta(hours=timing_hours("feedback_overdue", FEEDBACK_OVERDUE_HOURS))
    active = db.session.query(Mentorship).filter_by(status="active").order_by(Mentorship.id).all()
    raised = 0
    for mentorship in active:
        latest = _latest_mentor_feedback(mentorship)
        base = as_utc(latest.submitted_at) if latest is not None else escalations.accepted_at(mentorship)
        due = base + interval
        if now < due + grace:
            flags.resolve(mentorship, flags.FEEDBACK_OVERDUE, now=now)
            continue
        raised += flags.raise_flag(
            mentorship,
            flags.FEEDBACK_OVERDUE,
            now=now,
            rule="feedback_overdue",
            details=f"Mentor progress feedback is {(now - due).days} days overdue.",
        )
    return raised


# The checks, in the order they run. Each runs in its own transaction (see runner.py). Order matters
# where one check reads what another writes: the Inactive flag is raised or resolved before
# reassign_inactive reads it.
CHECKS: dict[str, Callable[[datetime], int]] = {
    "session_reminders": session_reminders,
    "assignment_reminders": escalations.assignment_reminders,
    "expire_assignments": escalations.expire_assignments,
    "first_session_reminders": escalations.first_session_reminders,
    "first_session_overdue": escalations.first_session_overdue,
    "inactive_flags": escalations.inactive_flags,
    "reassign_inactive": escalations.reassign_inactive,
    "feedback_reminders": feedback_reminders,
    "feedback_overdue": feedback_overdue,
}
