from marshmallow import Schema, fields, pre_load, validate

CASE_TYPES = ["change", "end", "misconduct"]

# Milestone 2 design, C8: the feedback in a change or end request is at least 30 characters.
DETAILS_MIN, DETAILS_MAX = 30, 500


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
        """Count the characters the reporter wrote, not the spaces around them."""
        if isinstance(data, dict) and isinstance(data.get("details"), str):
            data = {**data, "details": data["details"].strip()}
        return data


class CaseSchema(Schema):
    id = fields.Integer(required=True, metadata={"example": 3})
    mentorship_id = fields.Integer(required=True)
    case_type = fields.String(required=True, metadata={"example": "change"})
    status = fields.String(required=True, metadata={"example": "under_review"})
    details = fields.String(required=True)
    decision = fields.String(allow_none=True, metadata={"example": "reassign"})
    decision_reason = fields.String(allow_none=True)
    opened_at = fields.DateTime(required=True)
    resolved_at = fields.DateTime(allow_none=True)
