"""C11: the escalation rules of US-21 (SCRUM-160), and the Inactive flag of US-17 that they build on.

    Assignments without an answer (from when IIC assigned the mentor):
      48 hours   remind the mentor, once                                  assignment_reminder
      72 hours   the assignment expires, the mentor's capacity is freed,  assignment_response
                 and the problem goes back to the top of IIC's queue as
                 Reassignment needed
    Accepted mentorships with no held session yet (from acceptance):
      7 days     remind the student to reach out and the mentor to       first_session_reminder
                 watch for contact, once
      10 days    flag First session overdue                              first_session_overdue
    Active mentorships (from the last held session, or acceptance):
      14 days    flag Inactive                                           session_inactive
      7 days after the Inactive flag, still no session: flag             reassignment_needed
                 Reassignment needed, and the problem goes back to
                 IIC's queue while the mentorship stays active

Each window is a C4 timing window that IIC can change; the numbers above are the defaults. A held
session resolves First session overdue and Inactive. The student keeps their mentor until IIC assigns a
new one, which ends the old mentorship (problems/queue.assign_mentor).
"""

import math
from datetime import datetime, timedelta

from sqlalchemy import select

from ..audit import services as audit
from ..auth.models import IIC, Role, User, user_role
from ..extensions import db
from ..mentorships.models import Mentorship
from ..models import as_utc
from ..notifications import services as notifications
from ..problems.models import Problem
from ..settings.services import timing_hours
from . import flags
from .reminders import send_once

# The defaults (Milestone 1 report, Section 4, item 5), used when IIC has not set a window.
ASSIGNMENT_REMINDER_HOURS = 48
ASSIGNMENT_RESPONSE_HOURS = 72
FIRST_SESSION_REMINDER_HOURS = 7 * 24
FIRST_SESSION_OVERDUE_HOURS = 10 * 24
INACTIVE_HOURS = 14 * 24
REASSIGN_AFTER_INACTIVE_HOURS = 7 * 24


def _hours(rule: str, default: int) -> timedelta:
    return timedelta(hours=timing_hours(rule, default))


def _mentorships(status: str) -> list[Mentorship]:
    return db.session.query(Mentorship).filter_by(status=status).order_by(Mentorship.id).all()


def accepted_at(mentorship: Mentorship) -> datetime:
    """When the mentor accepted: the mentorship's start (the assignment time for older records)."""
    return as_utc(mentorship.answered_at or mentorship.assigned_at)


def last_held_at(mentorship: Mentorship) -> datetime | None:
    """When the latest held session took place, or None before the first one."""
    held = [as_utc(s.held_at or s.planned_at or s.created_at) for s in mentorship.sessions if s.status == "held"]
    return max(held, default=None)


def _coordinators(mentorship: Mentorship) -> list[User]:
    """Who hears about a reassignment: the coordinator who assigned the mentor, or else every IIC user."""
    if mentorship.assigned_by is not None:
        return [mentorship.assigned_by]
    iic = select(user_role.c.user_id).join(Role, Role.id == user_role.c.role_id).where(Role.name == IIC)
    return db.session.query(User).filter(User.id.in_(iic)).order_by(User.id).all()


def _needs_reassignment(mentorship: Mentorship, *, reason: str, student_reason: str) -> None:
    """Put the problem back at the top of IIC's queue, and tell the student and IIC (US-21)."""
    problem: Problem = mentorship.problem
    student = problem.student
    problem.status = "reassignment_needed"
    problem.close_reason = reason  # shown in IIC's queue as the reason to reassign
    if student.user is not None:
        notifications.notify(
            student.user,
            "finding_new_mentor",
            link="/student",
            student_name=student.name,
            title=problem.title,
            reason=student_reason,
        )
    for coordinator in _coordinators(mentorship):
        notifications.notify(
            coordinator,
            "reassignment_needed",
            link=f"/iic/problems/{problem.id}",
            student_name=student.name,
            title=problem.title,
            reason=reason,
        )


def assignment_reminders(now: datetime) -> int:
    """Remind a mentor once when an assignment has waited 48 hours for an answer."""
    remind_after = _hours("assignment_reminder", ASSIGNMENT_REMINDER_HOURS)
    expires_after = _hours("assignment_response", ASSIGNMENT_RESPONSE_HOURS)
    sent = 0
    for mentorship in _mentorships("pending"):
        assigned = as_utc(mentorship.assigned_at)
        waited = now - assigned
        mentor = mentorship.mentor
        if not remind_after <= waited < expires_after or mentor.user is None:
            continue  # too early, or expiring: expire_assignments hands it back instead
        if mentorship.problem.status != "awaiting_mentor":
            continue  # the student withdrew it meanwhile
        sent += send_once(
            "assignment_reminder",
            mentorship.id,
            mentor.user,
            "assignment_reminder",
            now=now,
            occurrence=int(assigned.timestamp()) // 60,  # the assignment's minute, in case an ID is reused
            link="/mentor",
            mentor_name=mentor.name,
            hours=int(waited / timedelta(hours=1)),
            hours_left=math.ceil((expires_after - waited) / timedelta(hours=1)),
        )
    return sent


def expire_assignments(now: datetime) -> int:
    """After 72 hours without an answer, the assignment expires and the problem needs a new mentor."""
    expires_after = _hours("assignment_response", ASSIGNMENT_RESPONSE_HOURS)
    hours = int(expires_after / timedelta(hours=1))
    expired = 0
    for mentorship in _mentorships("pending"):
        if now - as_utc(mentorship.assigned_at) < expires_after:
            continue
        mentor = mentorship.mentor
        mentorship.status = "expired"  # no longer pending: the mentor cannot accept it, and it frees their capacity
        mentorship.ended_at = now
        mentorship.end_reason = f"No answer within {hours} hours."
        details = f"{mentor.name} did not answer within {hours} hours."
        if mentorship.problem.status == "awaiting_mentor":
            _needs_reassignment(
                mentorship, reason=details, student_reason="the mentor we asked did not answer in time."
            )
            if mentor.user is not None:
                notifications.notify(
                    mentor.user, "assignment_expired", link="/mentor", mentor_name=mentor.name, hours=hours
                )
            details += f" Problem {mentorship.problem_id} needs a new mentor."
        else:  # the student withdrew it meanwhile: nothing to hand back, and nobody to tell
            details += f" Problem {mentorship.problem_id} is {mentorship.problem.status}."
        audit.record("expire_assignment", "mentorship", mentorship.id, actor=None, details=details)
        expired += 1
    return expired


def first_session_reminders(now: datetime) -> int:
    """Seven days after acceptance with no held session, remind the student and the mentor, once each."""
    after = _hours("first_session_reminder", FIRST_SESSION_REMINDER_HOURS)
    sent = 0
    for mentorship in _mentorships("active"):
        accepted = accepted_at(mentorship)
        if last_held_at(mentorship) is not None or now - accepted < after:
            continue
        student, mentor = mentorship.problem.student, mentorship.mentor
        details = {"student_name": student.name, "mentor_name": mentor.name, "days": (now - accepted).days}
        reminders = (
            (student.user, "first_session_reminder_student", "/student/mentorship"),
            (mentor.user, "first_session_reminder_mentor", f"/mentor/mentorships/{mentorship.id}"),
        )
        for user, template, link in reminders:
            if user is not None:
                sent += send_once(
                    "first_session_reminder", mentorship.id, user, template, now=now, link=link, **details
                )
    return sent


def first_session_overdue(now: datetime) -> int:
    """Flag First session overdue ten days after acceptance with no held session; a held session resolves it."""
    after = _hours("first_session_overdue", FIRST_SESSION_OVERDUE_HOURS)
    raised = 0
    for mentorship in _mentorships("active"):
        if last_held_at(mentorship) is not None:
            flags.resolve(mentorship, flags.FIRST_SESSION_OVERDUE, now=now)
            continue
        waited = now - accepted_at(mentorship)
        if waited >= after:
            raised += flags.raise_flag(
                mentorship,
                flags.FIRST_SESSION_OVERDUE,
                now=now,
                rule="first_session_overdue",
                details=f"No session held {waited.days} days after acceptance.",
            )
    return raised


def inactive_flags(now: datetime) -> int:
    """US-17: flag Inactive after 14 days without a held session; a session held since resolves it."""
    after = _hours("session_inactive", INACTIVE_HOURS)
    raised = 0
    for mentorship in _mentorships("active"):
        quiet = now - (last_held_at(mentorship) or accepted_at(mentorship))
        if quiet < after:
            flags.resolve(mentorship, flags.INACTIVE, now=now)
            continue
        raised += flags.raise_flag(
            mentorship,
            flags.INACTIVE,
            now=now,
            rule="session_inactive",
            details=f"No session held for {quiet.days} days.",
        )
    return raised


def reassign_inactive(now: datetime) -> int:
    """Seven days after the Inactive flag, with still no session, the problem needs a new mentor."""
    inactive_after = _hours("session_inactive", INACTIVE_HOURS)
    grace = _hours("reassignment_needed", REASSIGN_AFTER_INACTIVE_HOURS)
    escalated = 0
    for mentorship in _mentorships("active"):
        inactive = flags.active_flag(mentorship, flags.INACTIVE)
        if inactive is None or now - as_utc(inactive.raised_at) < grace:
            continue
        quiet = now - (last_held_at(mentorship) or accepted_at(mentorship))
        if quiet < inactive_after or mentorship.problem.status != "mentor_assigned":
            continue  # a session was held after all, or IIC is already dealing with the problem
        mentor, student = mentorship.mentor, mentorship.problem.student
        flags.raise_flag(
            mentorship,
            flags.REASSIGNMENT_NEEDED,
            now=now,
            rule="reassignment_needed",
            details=f"Still no session {grace.days} days after the Inactive flag.",
        )
        _needs_reassignment(
            mentorship,
            reason=f"No session with {mentor.name} for {quiet.days} days.",
            student_reason=f"no session has been held with your mentor for {quiet.days} days.",
        )
        if mentor.user is not None:
            notifications.notify(
                mentor.user,
                "inactive_reassignment",
                link=f"/mentor/mentorships/{mentorship.id}",
                mentor_name=mentor.name,
                student_name=student.name,
                days=quiet.days,
            )
        escalated += 1
    return escalated
