from marshmallow import Schema, fields, pre_load, validate

from .fit import MAX_MENTORS

SOURCE_DESCRIPTION = "model when the AI model answered; rules when it could not and the rule-based answer is shown"


class ProblemCoachRequestSchema(Schema):
    description = fields.String(
        required=True,
        validate=validate.Length(min=1, max=1000, error="Write 1 to 1000 characters."),
        metadata={
            "description": "The problem as the student has written it so far. Nothing else is sent",
            "example": "I want to move into data engineering but don't know which tools to learn first.",
        },
    )

    @pre_load
    def strip(self, data, **kwargs):
        if isinstance(data, dict) and isinstance(data.get("description"), str):
            data = {**data, "description": data["description"].strip()}
        return data


class ProblemCoachSchema(Schema):
    tags = fields.List(
        fields.String(),
        required=True,
        metadata={
            "description": "Suggested topic tags, only from IIC's active list, at most 5",
            "example": ["Data engineering"],
        },
    )
    hints = fields.List(
        fields.String(),
        required=True,
        metadata={"description": "What would make the problem clearer", "example": ["Add a timeframe."]},
    )
    source = fields.String(required=True, metadata={"description": SOURCE_DESCRIPTION, "example": "model"})


class MentorFitRequestSchema(Schema):
    problem_id = fields.Integer(required=True, strict=True, metadata={"example": 12})
    mentor_ids = fields.List(
        fields.Integer(strict=True),
        required=True,
        validate=validate.Length(min=1, max=MAX_MENTORS, error=f"Give 1 to {MAX_MENTORS} mentor IDs."),
        metadata={"description": "The recommended mentors, as listed on the page", "example": [4, 9]},
    )


class MentorFitSchema(Schema):
    notes = fields.Dict(
        keys=fields.String(),
        values=fields.String(),
        required=True,
        metadata={
            "description": "One note per mentor asked about, keyed by mentor ID. The ranking is unchanged",
            "example": {"4": "Covers Data engineering. Doesn't cover SQL and database design."},
        },
    )
    source = fields.String(required=True, metadata={"description": SOURCE_DESCRIPTION, "example": "rules"})


class FeedbackSummarySchema(Schema):
    summary = fields.String(
        required=True,
        metadata={
            "description": "Written by the AI model. Read the feedback before acting on it",
            "example": "Both sides report some progress and agree on the portfolio plan. Sessions were weekly "
            "until a two-week gap in late November.",
        },
    )
    feedback_count = fields.Integer(
        required=True, metadata={"description": "The feedback entries it is based on", "example": 4}
    )
