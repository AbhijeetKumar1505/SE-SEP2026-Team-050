from ..auth.access import get_current_user
from ..openapi import ApiBlueprint
from . import services
from .schemas import FeedbackQuerySchema, FeedbackSchema, FeedbackWriteSchema

blp = ApiBlueprint(
    "feedback",
    __name__,
    url_prefix="/api/feedback",
    description=("C10 Progress feedback: Progress status from student and mentor, seen only by IIC (US-08, US-12)."),
)


@blp.route("")
@blp.stories("US-08", "US-12")
@blp.auth("iic")
@blp.errors(404)
@blp.arguments(FeedbackQuerySchema, location="query")
@blp.response(200, FeedbackSchema(many=True))
def list_feedback(query):
    """Read progress feedback (IIC only)

    Returns progress feedback entries submitted by students and mentors, newest first. Only IIC
    may read feedback; students, mentors and leadership are refused with 403.
    """
    rows = services.list_feedback(query.get("mentorship_id"))
    return [services.serialize_feedback(item) for item in rows]


@blp.route("/mentorships/<int:mentorship_id>")
@blp.stories("US-08", "US-12")
@blp.auth("iic")
@blp.errors(404)
@blp.response(200, FeedbackSchema(many=True))
def list_mentorship_feedback(mentorship_id):
    """Read progress feedback for a mentorship (IIC only)

    Returns every student and mentor progress feedback entry for one mentorship, newest first.
    """
    return [services.serialize_feedback(item) for item in services.list_feedback(mentorship_id)]


@blp.route("", methods=["POST"])
@blp.stories("US-08", "US-12")
@blp.auth("student", "mentor")
@blp.errors(403, 404, 409, 422)
@blp.arguments(FeedbackWriteSchema)
@blp.response(201, FeedbackSchema)
def submit_feedback(values):
    """Submit progress feedback

    The student and the mentor each report progress separately: no progress, some progress or goal
    met. The comment is optional. Only IIC reads it; it is never shown to the other participant.
    """
    feedback = services.submit_feedback(values["mentorship_id"], values, user=get_current_user())
    return services.serialize_feedback(feedback)
