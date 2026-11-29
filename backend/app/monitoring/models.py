"""C11 tables: MONITORING_FLAG and SENT_REMINDER."""

from ..extensions import db
from ..models import utcnow


class MonitoringFlag(db.Model):
    """An automated or manual monitoring flag raised on a mentorship."""

    __tablename__ = "monitoring_flag"

    id = db.Column(db.Integer, primary_key=True)
    mentorship_id = db.Column(db.Integer, db.ForeignKey("mentorship.id", ondelete="CASCADE"), nullable=False)
    timing_window_id = db.Column(db.Integer, db.ForeignKey("timing_window.id"))
    # first_session_overdue, inactive, feedback_overdue, reassignment_needed
    flag_type = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(32), nullable=False, default="active")  # active, resolved
    raised_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    resolved_at = db.Column(db.DateTime(timezone=True))

    mentorship = db.relationship("Mentorship", backref=db.backref("monitoring_flags", cascade="all, delete-orphan"))
    timing_window = db.relationship("TimingWindow")

    def __repr__(self) -> str:
        return f"<MonitoringFlag {self.id} flag_type={self.flag_type}>"


class SentReminder(db.Model):
    """A reminder the checks have sent (C11: "a record of reminders sent").

    One row per reminder and recipient, so running the checks again sends nothing twice. occurrence
    tells apart the reminders that repeat for the same thing, such as each two-week feedback checkpoint.
    """

    __tablename__ = "sent_reminder"
    __table_args__ = (db.UniqueConstraint("kind", "subject_id", "occurrence", "recipient_user_id"),)

    id = db.Column(db.Integer, primary_key=True)
    kind = db.Column(db.String(64), nullable=False)  # the check's name for it, such as session_reminder
    subject_id = db.Column(db.Integer, nullable=False)  # the session, assignment or mentorship it is about
    occurrence = db.Column(db.Integer, nullable=False, default=0)
    recipient_user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="CASCADE"), nullable=False)
    notification_id = db.Column(db.Integer, db.ForeignKey("notification.id", ondelete="SET NULL"))
    sent_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    recipient = db.relationship("User")
    notification = db.relationship("Notification")

    def __repr__(self) -> str:
        return f"<SentReminder {self.kind} subject={self.subject_id} to={self.recipient_user_id}>"
