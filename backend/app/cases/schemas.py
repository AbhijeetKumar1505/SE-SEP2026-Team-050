from marshmallow import Schema, fields, pre_load, validate

from ..audit.schemas import AuditEntrySchema
from ..monitoring.schemas import MonitoringRowSchema

CASE_TYPES = ["change", "end", "misconduct"]
DECISIONS = ["no_change", "reassign", "end_mentorship", "remove_mentor"]

# Milestone 2 design, C8: the feedback in a change or end request is at least 30 characters.
DETAILS_MIN, DETAILS_MAX = 30, 500
RESPONSE_MAX = 1000
REASON_MIN, REASON_MAX = 10, 500


def _strip(data, *names):
    """Count the characters people wrote, not the spaces around them."""
    if isinstance(data, dict):
        data = {**data, **{name: data[name].strip() for name in names if isinstance(data.get(name), str)}}
    return data


class CaseCreateSchema(Schema):
    mentorship_id = fields.Integer(required=True, metadata={"example": 2})
    case_type = fields.String(
        required=True,
        validate=validate.OneOf(CASE_TYPES),
        metadata={
            "description": "change (a different mentor) or end (end the mentorship), from the student only; "
            "misconduct (a concern), from either participant",
            "example": "change",
        },
    )
    details = fields.String(
        required=True,
        validate=validate.Length(
            min=DETAILS_MIN,
            max=DETAILS_MAX,
            error=f"Tell IIC what happened in {DETAILS_MIN} to {DETAILS_MAX} characters.",
        ),
        metadata={
            "description": f"What happened, in the reporter's words ({DETAILS_MIN} to {DETAILS_MAX} characters)",
            "example": "The sessions are not covering the technical depth I asked for.",
        },
    )

    @pre_load
    def strip_details(self, data, **kwargs):
        return _strip(data, "details")


class CaseSchema(Schema):
    id = fields.Integer(required=True, metadata={"example": 3})
    mentorship_id = fields.Integer(required=True)
    case_type = fields.String(required=True, metadata={"example": "change"})
    status = fields.String(
        required=True, metadata={"description": "under_review or decided", "example": "under_review"}
    )
    details = fields.String(required=True)
    decision = fields.String(allow_none=True, metadata={"description": ", ".join(DECISIONS), "example": "reassign"})
    decision_reason = fields.String(allow_none=True)
    opened_at = fields.DateTime(required=True)
    resolved_at = fields.DateTime(allow_none=True)


class CaseDetailSchema(CaseSchema):
    reporter = fields.String(
        required=True, metadata={"description": "Who raised it: student or mentor", "example": "student"}
    )
    student = fields.String(required=True, metadata={"example": "Asha Verma"})
    mentor = fields.String(required=True, metadata={"example": "Rahul Menon"})
    other_party_response = fields.String(
        allow_none=True,
        metadata={"description": "The other participant's side, as IIC recorded it after speaking to them"},
    )
    decided_by = fields.String(allow_none=True, metadata={"description": "The coordinator who decided"})
    mentorship = fields.Nested(
        MonitoringRowSchema,
        required=True,
        metadata={"description": "The mentorship at a glance, as on the monitoring view"},
    )
    history = fields.List(
        fields.Nested(AuditEntrySchema),
        required=True,
        metadata={"description": "The case's and the mentorship's audit entries, newest first"},
    )


class CaseResponseSchema(Schema):
    text = fields.String(
        required=True,
        validate=validate.Length(
            min=1, max=RESPONSE_MAX, error=f"Write the other side in 1 to {RESPONSE_MAX} characters."
        ),
        metadata={
            "description": "What the other participant said, recorded by IIC",
            "example": "The mentor says they were travelling and offered to move the sessions to weekends.",
        },
    )

    @pre_load
    def strip_text(self, data, **kwargs):
        return _strip(data, "text")


class CaseDecisionSchema(Schema):
    decision = fields.String(
        required=True,
        validate=validate.OneOf(DECISIONS),
        metadata={
            "description": "no_change (the mentorship continues), reassign (the problem returns to IIC's queue), "
            "end_mentorship, or remove_mentor (concerns only: ends all of the mentor's mentorships)",
            "example": "reassign",
        },
    )
    reason = fields.String(
        required=True,
        validate=validate.Length(
            min=REASON_MIN, max=REASON_MAX, error=f"Give a reason of {REASON_MIN} to {REASON_MAX} characters."
        ),
        metadata={
            "description": "Why IIC decided this. Both participants are told it",
            "example": "Their schedules no longer overlap; a mentor in the same time zone suits the student better.",
        },
    )

    @pre_load
    def strip_reason(self, data, **kwargs):
        return _strip(data, "reason")
