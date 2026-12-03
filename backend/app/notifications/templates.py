"""The text of every notification, one template per event (Milestone 2 design, C13).

Each template has a subject and a body. {name} placeholders are filled from the keyword
arguments given to notify(); a missing one is an error, so a notice never goes out half-filled.
Use plain names only, without dots or brackets.

This file is the source of the text. The EMAIL_TEMPLATE table holds a copy, kept in step by
notify() and by `flask seed-data`, so each notification row can point at its template.

Add a template here with the story that sends it. Never put conversation content in a notice.
"""

from typing import NamedTuple


class Template(NamedTuple):
    subject: str
    body: str


TEMPLATES: dict[str, Template] = {
    # Email only (send_email): the student cannot log in to see a notice until they use the link.
    "email_verification": Template(
        subject="Confirm your email for IITM BS Mentoring",
        body=(
            "Hello {name}, confirm your email address to finish signing up for IITM BS Mentoring. "
            "The link works for {hours} hours. If you did not sign up, you can ignore this email."
        ),
    ),
    # Email only (send_email): password reset (SCRUM-172). The reset link works for one hour, once.
    "password_reset": Template(
        subject="Reset your IITM BS Mentoring password",
        body=(
            "Hello {name}, we received a request to reset your password. Open the link below to choose a new "
            "one. It works once, for one hour. If you did not ask for this, ignore this email: your password "
            "stays the same."
        ),
    ),
    "password_changed": Template(
        subject="Your IITM BS Mentoring password was changed",
        body=(
            "Hello {name}, the password for your account was just changed with a reset link. If this was not "
            "you, reset it again now with the link below, and tell IIC."
        ),
    ),
    # Email only (send_email): the mentor has no password until they use the link (US-14).
    "mentor_activation": Template(
        subject="Activate your IITM BS Mentoring account",
        body=(
            "Hello {name}, {verified_by} from IIC has verified your mentor profile. Open the link below to "
            "set a password and activate your account, then set your availability so IIC can match you with "
            "students. The link works for {days} days."
        ),
    ),
    "assignment_notice": Template(
        subject="New student problem assigned to you",
        body="Hello {mentor_name}, a student has been assigned to you. Please review and respond within 72 hours.",
    ),
    # Sent when a student withdraws a problem with a pending assignment (SCRUM-186).
    "assignment_withdrawn": Template(
        subject="An assignment has been withdrawn",
        body=(
            'Hello {mentor_name}, {student_name} has withdrawn their request "{title}", '
            "so the assignment is closed and your capacity is free. You do not need to do anything."
        ),
    ),
    "mentor_requested": Template(
        subject="IIC has asked a mentor to take your request",
        body=(
            'Hello {student_name}, IIC has reviewed your request "{title}" and asked a mentor to take it. '
            "You will hear from us as soon as they accept."
        ),
    ),
    "problem_closed": Template(
        subject="Your mentoring request has been closed",
        body='Hello {student_name}, IIC has closed your request "{title}". Reason: {reason}',
    ),
    "capacity_request": Template(
        subject="Could you take one more student?",
        body=(
            "Hello {mentor_name}, {asked_by} from IIC asks whether you could mentor one more student, which "
            "would raise your capacity from {current} to {proposed}. Please accept or decline from your dashboard."
        ),
    ),
    "acceptance_notice": Template(
        subject="Your mentor has accepted your request",
        body="Hello {student_name}, {mentor_name} has accepted your request. Here are their preferred contact details.",
    ),
    # Sent by the session_reminders check (C11, US-11), to each participant, once per planned time.
    "session_reminder": Template(
        subject="Mentoring session with {other_name} on {date} at {time}",
        body=(
            "Hello {name}, this is a reminder of your mentoring session with {other_name} on {date} at {time}, "
            "on {channel}.{meeting_link} If you cannot make it, cancel or move the session on the platform."
        ),
    ),
    # Sent by the escalation checks (C11, US-21). See app/monitoring/escalations.py.
    "assignment_reminder": Template(
        subject="A student is waiting for your answer",
        body=(
            "Hello {mentor_name}, a student was assigned to you {hours} hours ago and is waiting for your answer. "
            "Please accept or decline on your dashboard within {hours_left} hours; after that, IIC will ask "
            "another mentor."
        ),
    ),
    "assignment_expired": Template(
        subject="An assignment has gone back to IIC",
        body=(
            "Hello {mentor_name}, the student assigned to you was not answered within {hours} hours, so IIC "
            "will ask another mentor. You do not need to do anything."
        ),
    ),
    "finding_new_mentor": Template(
        subject="IIC is finding you another mentor",
        body=(
            'Hello {student_name}, IIC is finding you another mentor for your request "{title}", because '
            "{reason} You do not need to do anything; we will tell you when a new mentor accepts."
        ),
    ),
    "reassignment_needed": Template(
        subject='Reassignment needed: "{title}"',
        body=(
            'The request "{title}" from {student_name} needs a new mentor. {reason} '
            "It is at the top of the problem queue."
        ),
    ),
    "first_session_reminder_student": Template(
        subject="Have you reached out to {mentor_name}?",
        body=(
            "Hello {student_name}, {mentor_name} accepted your request {days} days ago, and no session has been "
            "held yet. Reach out to them with the contact details on your mentorship page and plan your first "
            "session."
        ),
    ),
    "first_session_reminder_mentor": Template(
        subject="No session yet with {student_name}",
        body=(
            "Hello {mentor_name}, you accepted {student_name} {days} days ago, and no session has been held yet. "
            "Watch for their message, and plan the session on the platform once you have agreed a time."
        ),
    ),
    "inactive_reassignment": Template(
        subject="IIC will find {student_name} another mentor",
        body=(
            "Hello {mentor_name}, no session with {student_name} has been held for {days} days, so IIC will find "
            "them another mentor. If you are still meeting, log your sessions on the platform and tell IIC."
        ),
    ),
    # Sent when IIC assigns a new mentor to a problem whose mentorship was still active (US-21, US-18).
    "mentorship_reassigned": Template(
        subject="Your mentorship with {student_name} has ended",
        body=(
            "Hello {mentor_name}, IIC has assigned {student_name} a new mentor, so your mentorship with them has "
            "ended. Thank you for your time."
        ),
    ),
    # US-07 / US-18: a change, end or concern case for IIC. What the reporter wrote stays on the case page.
    "case_opened": Template(
        subject="New case: {student_name} and {mentor_name}",
        body=(
            "{reporter_name} has {request} in the mentorship between {student_name} and {mentor_name}. The "
            "mentorship stays active until you decide. Open the case to read it and hear the other side."
        ),
    ),
    # US-18: both participants hear IIC's decision and its reason.
    "case_decided": Template(
        subject="IIC's decision about your mentorship",
        body=(
            "Hello {name}, IIC has looked into the case about the mentorship between {student_name} and "
            "{mentor_name}. {outcome} IIC's reason: {reason}"
        ),
    ),
    # US-12: two-week progress feedback checkpoint reminder for mentors.
    "feedback_checkpoint_reminder": Template(
        subject="Progress feedback due for {student_name}",
        body=(
            "Hello {mentor_name}, your progress feedback checkpoint for {student_name} is due. "
            "Please share a brief status for IIC on your mentorship page."
        ),
    ),
    # US-13: mentor ends an active mentorship from their side.
    "mentorship_ended_student": Template(
        subject="Your mentorship with {mentor_name} has ended",
        body=("Hello {student_name}, {mentor_name} has ended your mentorship ({reason}). {next_step}"),
    ),
    "mentorship_ended_iic": Template(
        subject="Mentor ended mentorship: {student_name} and {mentor_name}",
        body=("{mentor_name} ended their mentorship with {student_name} ({reason}). {next_step}"),
    ),
}
