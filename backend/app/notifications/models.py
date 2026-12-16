"""C13 tables: EMAIL_TEMPLATE, NOTIFICATION and the hosted email outbox."""

from ..extensions import db
from ..models import utcnow

# What happened to a notification's email.
QUEUED = "queued"  # waiting for the change that raised it to commit, or in the email outbox (MAIL_OUTBOX)
SENT = "sent"  # handed to the mail server (or written to the log: MAIL_SUPPRESS_SEND; or a seeded demo account)
FAILED = "failed"  # the mail server refused it, or the outbox gave up on it; the dashboard notice still shows
EMAIL_STATUSES = (QUEUED, SENT, FAILED)


class EmailTemplate(db.Model):
    """Email and notice templates."""

    __tablename__ = "email_template"

    id = db.Column(db.Integer, primary_key=True)
    template_key = db.Column(db.String(64), nullable=False, unique=True)
    subject = db.Column(db.String(255), nullable=False)
    body = db.Column(db.Text, nullable=False)

    def __repr__(self) -> str:
        return f"<EmailTemplate {self.template_key}>"


class Notification(db.Model):
    """A notification notice sent or queued for a user."""

    __tablename__ = "notification"

    id = db.Column(db.Integer, primary_key=True)
    recipient_user_id = db.Column(
        db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False, index=True
    )  # each user's notice list is read by this
    email_template_id = db.Column(db.Integer, db.ForeignKey("email_template.id"))
    subject = db.Column(db.String(255))
    body = db.Column(db.Text)
    link = db.Column(db.String(255))
    status = db.Column(db.String(32), nullable=False, default=QUEUED)  # one of EMAIL_STATUSES
    read = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    sent_at = db.Column(db.DateTime(timezone=True))

    # Loaded only when used: every request loads the logged-in user, and their notices can be many.
    recipient = db.relationship("User", backref=db.backref("notifications", cascade="all, delete-orphan"))
    template = db.relationship("EmailTemplate")

    def __repr__(self) -> str:
        return f"<Notification {self.id} recipient={self.recipient_user_id} read={self.read}>"


class OutboxEmail(db.Model):
    """An email waiting for `flask send-emails`, when MAIL_OUTBOX is on (the hosted demo).

    The row is saved in the same transaction as the change that raised the email, so a change that is
    rolled back never emails anyone. It is deleted as soon as the email is sent or given up. The body
    can hold a one-time link (email verification, password reset), so it is kept no longer than that.
    """

    __tablename__ = "email_outbox"

    id = db.Column(db.Integer, primary_key=True)
    # The dashboard notice whose status the sender updates; None for an email without one (send_email).
    notification_id = db.Column(db.Integer, db.ForeignKey("notification.id", ondelete="CASCADE"))
    recipient = db.Column(db.String(254), nullable=False)
    subject = db.Column(db.String(255), nullable=False)
    body = db.Column(db.Text, nullable=False)
    attempts = db.Column(db.Integer, nullable=False, default=0)  # failed tries so far
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def __repr__(self) -> str:
        return f"<OutboxEmail {self.id} notification={self.notification_id} attempts={self.attempts}>"
