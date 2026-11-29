from ..auth.access import get_current_user
from ..openapi import ApiBlueprint
from . import services
from .schemas import CaseCreateSchema, CaseSchema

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
