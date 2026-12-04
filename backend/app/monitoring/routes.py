from ..auth.access import get_current_user
from ..auth.models import IIC
from ..openapi import ApiBlueprint
from . import review, services
from .schemas import (
    MentorshipReviewSchema,
    MonitoringQuerySchema,
    MonitoringSchema,
    WellbeingFlagSchema,
    WellbeingResolveSchema,
)

blp = ApiBlueprint(
    "monitoring",
    __name__,
    url_prefix="/api/monitoring",
    description=(
        "C11 Monitoring and alerts: IIC's monitoring view, the daily escalation checks, and the feedback review "
        "with its wellbeing flag (US-17, US-21, US-24)."
    ),
)


@blp.route("")
@blp.stories("US-17", "US-21", "US-24")
@blp.auth(IIC)
@blp.arguments(MonitoringQuerySchema, location="query")
@blp.response(200, MonitoringSchema)
def get_monitoring(args):
    """IIC's monitoring view

    Every active mentorship with its student, mentor, start date, held and confirmed sessions, last
    session date, latest progress feedback and active flags. Flagged mentorships come first. The flags
    are raised by the scheduled checks: *Inactive* after a time without a held session (US-17), and
    *First session overdue* and *Reassignment needed* from the escalation rules (US-21). *Wellbeing*
    is raised by the check on a student's feedback comment (US-24); a mentorship that has ended is
    still listed while its wellbeing flag is open.

    Also: the cases waiting for IIC's decision, the timing windows the flags use, and when the checks
    last ran. Sessions' private notes and conversation content never appear.
    """
    return services.monitoring_view(args.get("flag"))


@blp.route("/mentorships/<int:mentorship_id>/review")
@blp.stories("US-24")
@blp.auth(IIC)
@blp.errors(404)
@blp.response(200, MentorshipReviewSchema)
def get_review(mentorship_id):
    """Review a mentorship's feedback (IIC only)

    Both sides' progress feedback, newest first; the sessions' dates, durations and statuses (never
    what was discussed, and never a private note); the goal and next steps; the history; and the
    wellbeing flag, if the check on a student's comment raised one. Opened from the monitoring view.
    The AI summary is asked for separately: `POST /api/ai/mentorships/{id}/summary`.
    """
    return review.review(mentorship_id)


@blp.route("/mentorships/<int:mentorship_id>/wellbeing-flag/resolve", methods=["POST"])
@blp.stories("US-24")
@blp.auth(IIC)
@blp.errors(404, 409, 422)
@blp.arguments(WellbeingResolveSchema)
@blp.response(200, WellbeingFlagSchema)
def resolve_wellbeing_flag(values, mentorship_id):
    """Answer a wellbeing flag

    IIC records *I'll follow up* (`reviewed`) or *Not a concern* (`dismissed`), and the answer goes in
    the history. Nothing else changes: the check never contacts anyone or changes the mentorship, and
    any follow-up is IIC's. 409 if the mentorship has no open wellbeing flag.
    """
    return review.resolve_wellbeing_flag(mentorship_id, values["outcome"], actor=get_current_user())
