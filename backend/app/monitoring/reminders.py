"""C11: send each reminder once, however often the checks run.

    from app.monitoring.reminders import send_once

    send_once("session_reminder", session.id, user, "session_reminder", now=now, link="/student/mentorship", ...)

The first call gives the user a dashboard notice and an email (through notifications.notify) and records
it in SENT_REMINDER. Later calls for the same kind, subject, occurrence and recipient do nothing and
return False. Like notify(), it joins the current change: the runner commits it.
"""

from datetime import datetime

from ..auth.models import User
from ..extensions import db
from ..notifications import services as notifications
from .models import SentReminder


def already_sent(kind: str, subject_id: int, recipient: User, *, occurrence: int = 0) -> bool:
    """Whether this reminder has gone to this user before."""
    query = db.session.query(SentReminder.id).filter_by(
        kind=kind, subject_id=subject_id, occurrence=occurrence, recipient_user_id=recipient.id
    )
    return db.session.query(query.exists()).scalar()


def send_once(
    kind: str,
    subject_id: int,
    recipient: User,
    template_key: str,
    *,
    now: datetime,
    occurrence: int = 0,
    link: str | None = None,
    **context,
) -> bool:
    """Notify the user unless this reminder was already sent to them. Returns whether it was sent now.

    kind names the reminder (such as "session_reminder") and subject_id the record it is about. Use
    occurrence for reminders that repeat for the same record, such as the n-th feedback checkpoint.
    now is the time the checks run at, recorded as the time it was sent.
    """
    if already_sent(kind, subject_id, recipient, occurrence=occurrence):
        return False
    notice = notifications.notify(recipient, template_key, link=link, **context)
    db.session.add(
        SentReminder(
            kind=kind,
            subject_id=subject_id,
            occurrence=occurrence,
            recipient_user_id=recipient.id,
            notification_id=notice.id,
            sent_at=now,
        )
    )
    return True
