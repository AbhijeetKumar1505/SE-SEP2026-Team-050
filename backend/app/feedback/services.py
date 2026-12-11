"""C10 business rules for progress feedback (US-08, US-12). Only IIC reads the answers.

A student's comment then goes through the wellbeing check (US-24, monitoring/review.py).
"""

from flask_smorest import abort

from ..audit import services as audit
from ..auth.models import User
from ..extensions import db
from ..mentorships.access import participant_side
from ..mentorships.models import Mentorship
from ..models import utcnow
from ..monitoring import flags, review
from .models import Feedback


def submit_feedback(mentorship_id: int, values: dict, *, user: User) -> Feedback:
    mentorship = db.session.get(Mentorship, mentorship_id)
    if mentorship is None:
        abort(404, message=f"No mentorship with ID {mentorship_id}.")
    side = participant_side(mentorship, user)
    if mentorship.status not in ("active", "ended_by_mentor", "ended_by_iic"):
        abort(409, message="Cannot submit feedback for this mentorship.")
    checkpoint = db.session.query(Feedback).filter_by(mentorship_id=mentorship.id, author_user_id=user.id).count() + 1
    feedback = Feedback(
        mentorship_id=mentorship.id,
        author_user_id=user.id,
        progress_status=values["progress_status"],
        comments=(values.get("comment") or "").strip() or None,
        checkpoint_number=checkpoint,
    )
    db.session.add(feedback)
    if side == "mentor":
        flags.resolve(mentorship, flags.FEEDBACK_OVERDUE, now=utcnow())
    db.session.flush()
    audit.record("submit_feedback", "feedback", feedback.id, actor=user, details="Progress feedback submitted.")
    db.session.commit()
    if side == "student" and feedback.comments:
        review.schedule_wellbeing_check(feedback)
    return feedback


def list_feedback(mentorship_id: int | None = None) -> list[Feedback]:
    """Feedback entries visible to IIC only, newest first (US-08, US-12)."""
    query = db.session.query(Feedback)
    if mentorship_id is not None:
        if db.session.get(Mentorship, mentorship_id) is None:
            abort(404, message=f"No mentorship with ID {mentorship_id}.")
        query = query.filter(Feedback.mentorship_id == mentorship_id)
    return query.order_by(Feedback.submitted_at.desc(), Feedback.id.desc()).all()


def serialize_feedback(feedback: Feedback) -> dict:
    return {
        "id": feedback.id,
        "mentorship_id": feedback.mentorship_id,
        "progress_status": feedback.progress_status,
        "comment": feedback.comments,
        "checkpoint_number": feedback.checkpoint_number,
        "submitted_at": feedback.submitted_at,
        "author_side": participant_side(feedback.mentorship, feedback.author),
    }
