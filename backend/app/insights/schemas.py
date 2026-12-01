from marshmallow import Schema, fields, validate

from .services import RANGES


class InsightsQuerySchema(Schema):
    range = fields.String(
        load_default="3m",
        validate=validate.OneOf(list(RANGES)),
        metadata={"description": "The last 3, 6 or 12 months: 3m, 6m or 12m", "example": "3m"},
    )


class TopicInsightSchema(Schema):
    id = fields.Integer(required=True, metadata={"description": "The topic tag", "example": 4})
    topic = fields.String(required=True, metadata={"example": "Data engineering"})
    problems = fields.Integer(required=True, metadata={"description": "Problems submitted in the range"})
    mentors = fields.Integer(required=True, metadata={"description": "Mentors with this expertise available now"})
    unassigned = fields.Integer(required=True, metadata={"description": "Of those problems, still without a mentor"})


class OutcomesSchema(Schema):
    ended = fields.Integer(required=True, metadata={"description": "Mentorships that ended in the range"})
    goal_met = fields.Integer(required=True)
    some_progress = fields.Integer(required=True)
    no_progress = fields.Integer(required=True)
    no_feedback = fields.Integer(required=True, metadata={"description": "Ended without any progress feedback"})


class InsightsSchema(Schema):
    range = fields.String(required=True, metadata={"example": "3m"})
    start = fields.DateTime(required=True, metadata={"description": "Start of the range (UTC)"})
    as_of = fields.DateTime(required=True, metadata={"description": "End of the range: now (UTC)"})
    problems_submitted = fields.Integer(required=True, metadata={"example": 42})
    change_pct = fields.Integer(
        allow_none=True,
        metadata={"description": "Change on the previous period of the same length; null if it had none"},
    )
    median_days_to_assignment = fields.Float(
        allow_none=True,
        metadata={
            "description": "From submission to IIC's first assignment; null if none was assigned",
            "example": 2.4,
        },
    )
    active_mentorships = fields.Integer(required=True, metadata={"description": "As of now"})
    still_unassigned = fields.Integer(required=True, metadata={"description": "Problems submitted in the range"})
    topics = fields.List(fields.Nested(TopicInsightSchema), required=True)
    outcomes = fields.Nested(OutcomesSchema, required=True)
    ratio_threshold = fields.Integer(
        required=True,
        metadata={"description": "Problems per available mentor at which a topic's demand outstrips supply"},
    )
