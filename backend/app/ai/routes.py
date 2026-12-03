from ..auth.models import IIC, STUDENT
from ..openapi import ApiBlueprint
from . import coach as problem_coach
from . import fit
from .schemas import MentorFitRequestSchema, MentorFitSchema, ProblemCoachRequestSchema, ProblemCoachSchema

blp = ApiBlueprint(
    "ai",
    __name__,
    url_prefix="/api/ai",
    description=(
        "AI features: problem coach, mentor fit notes and feedback summaries, through OpenRouter with a free "
        "model and rule-based fallbacks (US-22, US-23, US-24)."
    ),
)


@blp.route("/problem-coach", methods=["POST"])
@blp.stories("US-22")
@blp.auth(STUDENT)
@blp.errors(422)
@blp.arguments(ProblemCoachRequestSchema)
@blp.response(200, ProblemCoachSchema)
def problem_coach_route(values):
    """Coach a problem description

    Suggests up to 5 topic tags from IIC's active list, and hints about what the description is
    missing, such as the role aimed for, a timeframe, or what the student has already tried. The
    student decides what to use.

    Only the description goes to the AI model (OpenRouter, a free model), with emails, roll numbers
    and phone numbers removed. If the model is slow, rate-limited or not configured, the rule-based
    coach answers instead: `source` says which one did.
    """
    return problem_coach.coach(values["description"])


@blp.route("/mentor-fit", methods=["POST"])
@blp.stories("US-23")
@blp.auth(IIC)
@blp.errors(404, 409, 422)
@blp.arguments(MentorFitRequestSchema)
@blp.response(200, MentorFitSchema)
def mentor_fit_route(values):
    """Explain why each recommended mentor fits

    One note per mentor asked about: the problem's topic tags they cover and miss, and how their
    mentoring style fits the student's guidance preference. The notes only explain the ranking
    from US-04: they are keyed by mentor ID, so the order and the mentors listed never change.

    Only the problem's tags and guidance preference, and the mentors' tags and mentoring styles,
    go to the AI model, with no names or contact details. If the model is slow, rate-limited or not
    configured, the rule-based notes answer instead: `source` says which one did. 404 if the
    problem is unknown, 409 if it is no longer waiting for a mentor, 422 if a mentor is unknown.
    """
    return fit.fit_notes(values["problem_id"], values["mentor_ids"])
