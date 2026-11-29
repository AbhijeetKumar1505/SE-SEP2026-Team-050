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
}
