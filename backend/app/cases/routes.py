from ..auth.access import get_current_user
from ..auth.models import IIC
from ..openapi import ApiBlueprint
from . import services
from .schemas import CaseCreateSchema, CaseDecisionSchema, CaseDetailSchema, CaseResponseSchema, CaseSchema

blp = ApiBlueprint(
    "cases",
    __name__,
    url_prefix="/api/cases",
    description="C8 Cases: Change, end and misconduct cases, decided by IIC (US-07, US-18).",
)


@blp.route("", methods=["POST"])
@blp.stories("US-07")
@blp.auth("student", "mentor")
@blp.errors(403, 404, 409, 422)
@blp.arguments(CaseCreateSchema)
@blp.response(201, CaseSchema)
def open_case(values):
    """Ask IIC to change or end a mentorship, or raise a concern

    The student asks for a different mentor (`change`) or to end the mentorship (`end`); either
    participant can raise a concern (`misconduct`). They tell IIC what happened in 30 to 500
    characters. IIC is notified, reviews the case and decides (US-18). The mentorship stays active
    until then, and the other participant is not told.

    A mentor asking to change or end gets 403: a mentor ends the mentorship themselves, with a
    reason. A mentorship that is not active, or that already has a case with IIC, gets 409.
    """
    case = services.open_case(values["mentorship_id"], values, user=get_current_user())
    return services.serialize_case(case)


@blp.route("/<int:case_id>")
@blp.stories("US-18")
@blp.auth(IIC)
@blp.errors(404)
@blp.response(200, CaseDetailSchema)
def get_case(case_id):
    """Get a case

    What the reporter wrote, the other participant's side once IIC has recorded it, the mentorship
    at a glance (as on the monitoring view), and the history of the case and the mentorship, newest
    first. After the decision: the decision, its reason, who decided and when.
    """
    return services.serialize_detail(services.get_case(case_id))


@blp.route("/<int:case_id>/response", methods=["PUT"])
@blp.stories("US-18")
@blp.auth(IIC)
@blp.errors(404, 409, 422)
@blp.arguments(CaseResponseSchema)
@blp.response(200, CaseDetailSchema)
def record_response(values, case_id):
    """Record the other participant's side

    IIC speaks to the other participant (the mentor, when the student raised the case) and writes
    down what they said, so the decision hears both sides. Saving again replaces it. A decided case
    gets 409.
    """
    case = services.record_response(case_id, values["text"], actor=get_current_user())
    return services.serialize_detail(case)


@blp.route("/<int:case_id>/decide", methods=["POST"])
@blp.stories("US-18", "US-07")
@blp.auth(IIC)
@blp.errors(404, 409, 422)
@blp.arguments(CaseDecisionSchema)
@blp.response(200, CaseDetailSchema)
def decide_case(values, case_id):
    """Decide a case

    Every decision needs a reason of 10 to 500 characters. Both participants are told the outcome
    and the reason, and the decision, coordinator and time are in the audit log.

    - `no_change`: the mentorship continues.
    - `reassign`: IIC ends the mentorship and the problem returns to the top of the queue for a new
      mentor (US-16).
    - `end_mentorship`: IIC ends the mentorship and closes the problem.
    - `remove_mentor`: only for a concern (`misconduct`), and only once the mentor's side is
      recorded. The mentor is removed from the pool and is never recommended or assigned again;
      all of their mentorships and pending assignments end, and those students return to the queue.

    409 if the case is already decided, if `remove_mentor` does not meet those conditions, or if
    the mentorship has already ended (then only `no_change` or `remove_mentor` remain).
    """
    case = services.decide(case_id, values["decision"], values["reason"], actor=get_current_user())
    return services.serialize_detail(case)
