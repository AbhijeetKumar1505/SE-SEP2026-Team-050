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
from ..mentorships.models import Mentorship
from ..models import as_utc
from ..sessions.models import Session as MentoringSession
from ..settings.services import timing_hours
from . import escalations
from .reminders import send_once

SESSION_REMINDER_HOURS = 24  # US-11: "an email reminder 24 hours before it"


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
}
