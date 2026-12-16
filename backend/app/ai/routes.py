from ..auth.access import get_current_user
from ..auth.models import IIC, MENTOR, STUDENT
from ..openapi import ApiBlueprint
from . import coach as problem_coach
from . import fit, steps, summary
from .schemas import (
    FeedbackSummarySchema,
    MentorFitRequestSchema,
    MentorFitSchema,
    NextStepsSuggestionSchema,
    ProblemCoachRequestSchema,
    ProblemCoachSchema,
)

blp = ApiBlueprint(
    "ai",
    __name__,
    url_prefix="/api/ai",
    description=(
        "AI features: problem coach, mentor fit notes, suggested next steps and feedback summaries, through "
        "OpenRouter with a free model and rule-based fallbacks (US-06, US-22, US-23, US-24)."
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

    The challenges the student is likely to meet, judged from the problem's tags and guidance
    preference (SCRUM-189), and one note per mentor asked about: the problem's topic tags they
    cover and miss, which of those challenges they cover, and how their mentoring style fits the
    student's guidance preference. The notes only explain the ranking from US-04: they are keyed by
    mentor ID, so the order and the mentors listed never change.

    Only the problem's tags and guidance preference, and the mentors' tags, mentoring styles,
    headlines and experience, go to the AI model: nothing that identifies the student, and no names
    or contact details. If the model is slow, rate-limited or not configured, the rule-based notes
    answer instead: `source` says which one did. 404 if the problem is unknown, 409 if it is no
    longer waiting for a mentor, 422 if a mentor is unknown.
    """
    return fit.fit_notes(values["problem_id"], values["mentor_ids"])


@blp.route("/mentorships/<int:mentorship_id>/summary", methods=["POST"])
@blp.stories("US-24")
@blp.auth(IIC)
@blp.errors(404, 409, 503)
@blp.response(200, FeedbackSummarySchema)
def mentorship_summary_route(mentorship_id):
    """Summarise a mentorship's feedback

    A short summary of how each side sees progress, whether they agree, and the session pattern, for
    the feedback review page. It only describes: it never recommends an action.

    Only the feedback (who gave it, when, the progress reported and the comment, with emails, roll
    numbers and phone numbers removed) and the session dates go to the AI model: no names, and sessions
    never record what was said. There is no rule-based summary: 503 when the model is slow,
    rate-limited or not configured, and the page still shows all the feedback. 404 if the mentorship
    is unknown, 409 if it has no feedback yet.
    """
    return summary.summarise(mentorship_id)


@blp.route("/mentorships/<int:mentorship_id>/next-steps", methods=["POST"])
@blp.stories("US-06")
@blp.auth(STUDENT, MENTOR)
@blp.errors(403, 404, 409)
@blp.response(200, NextStepsSuggestionSchema)
def next_steps_route(mentorship_id):
    """Suggest next steps for a mentorship

    Up to 4 short steps towards the mentorship's goal, for the shared next-steps checklist
    (SCRUM-190). Nothing is saved: the student or mentor adds the ones they want with
    `POST /api/mentorships/<id>/steps`. Suggestions never repeat a step already on the list.

    Only the goal, the problem's topic tags, description and desired outcome, and the steps
    already on the list go to the AI model, with emails, roll numbers and phone numbers removed.
    No names, and no session content: sessions never record what was said. If the model is slow,
    rate-limited or not configured, the rule-based steps answer instead: `source` says which one
    did. Only the mentorship's student and mentor can ask: 403 for anyone else, 404 if the
    mentorship is unknown, 409 if it is not active.
    """
    return steps.suggest(mentorship_id, user=get_current_user())
