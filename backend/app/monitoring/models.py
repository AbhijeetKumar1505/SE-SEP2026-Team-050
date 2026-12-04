"""C11 tables: MONITORING_FLAG, SENT_REMINDER and CHECK_RUN."""

from ..extensions import db
from ..models import utcnow


class MonitoringFlag(db.Model):
    """An automated or manual monitoring flag raised on a mentorship.

    A wellbeing flag (US-24) also keeps the student's feedback comment it is about, the words that
    raised it and why, and IIC's answer: reviewed (IIC will follow up) or dismissed (not a concern).
    """

    __tablename__ = "monitoring_flag"

    id = db.Column(db.Integer, primary_key=True)
    mentorship_id = db.Column(db.Integer, db.ForeignKey("mentorship.id", ondelete="CASCADE"), nullable=False)
    timing_window_id = db.Column(db.Integer, db.ForeignKey("timing_window.id"))
    # wellbeing, first_session_overdue, inactive, feedback_overdue, reassignment_needed
    flag_type = db.Column(db.String(64), nullable=False)
    status = db.Column(db.String(32), nullable=False, default="active")  # active, resolved
    raised_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    resolved_at = db.Column(db.DateTime(timezone=True))
    feedback_id = db.Column(db.Integer, db.ForeignKey("feedback.id", ondelete="CASCADE"))
    quote = db.Column(db.Text)  # the words in the comment that raised it
    reason = db.Column(db.Text)  # why, for IIC
    source = db.Column(db.String(16))  # model or rules: which check raised it
    outcome = db.Column(db.String(32))  # reviewed or dismissed, once IIC has answered
    resolved_by_user_id = db.Column(db.Integer, db.ForeignKey("user.id", ondelete="SET NULL"))

    mentorship = db.relationship("Mentorship", backref=db.backref("monitoring_flags", cascade="all, delete-orphan"))
    timing_window = db.relationship("TimingWindow")
    feedback = db.relationship("Feedback")
    resolved_by = db.relationship("User")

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


class CheckRun(db.Model):
    """A full run of the scheduled checks, for IIC's "Last daily check" on the monitoring view (US-17).

    `flask run-checks --only ...` runs some checks only, and is not recorded.
    """

    __tablename__ = "check_run"

    id = db.Column(db.Integer, primary_key=True)
    ran_at = db.Column(db.DateTime(timezone=True), nullable=False, index=True)  # the time the checks ran as of
    finished_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    count = db.Column(db.Integer, nullable=False, default=0)  # reminders sent and flags raised
    failed = db.Column(db.String(255))  # the checks that failed, comma-separated

    def __repr__(self) -> str:
        return f"<CheckRun {self.id} ran_at={self.ran_at} count={self.count}>"
