from marshmallow import Schema, fields, validate

from ..audit.schemas import AuditEntrySchema
from ..mentorships.schemas import StepSchema
from ..settings.timing import WINDOWS
from .services import FLAG_TYPES

# The API uses the database's short names. The web app maps them to the labels it shows.
FLAGS_DESCRIPTION = "wellbeing, reassignment_needed, first_session_overdue, inactive or feedback_overdue"


class MonitoringQuerySchema(Schema):
    flag = fields.String(
        validate=validate.OneOf(FLAG_TYPES),
        metadata={"description": f"Only mentorships with this active flag: {FLAGS_DESCRIPTION}", "example": "inactive"},
    )


class MonitoringRowSchema(Schema):
    id = fields.Integer(required=True, metadata={"description": "The mentorship", "example": 7})
    student = fields.String(required=True, metadata={"example": "Asha Verma"})
    mentor = fields.String(required=True, metadata={"example": "Rahul Menon"})
    started_at = fields.DateTime(required=True, metadata={"description": "When the mentor accepted (UTC)"})
    logged = fields.Integer(required=True, metadata={"description": "Held sessions", "example": 3})
    confirmed = fields.Integer(
        required=True, metadata={"description": "Held sessions the other participant confirmed", "example": 2}
    )
    last_session = fields.DateTime(allow_none=True, metadata={"description": "The latest held session (UTC)"})
    progress = fields.String(
        allow_none=True,
        metadata={
            "description": "Latest progress feedback: no_progress, some_progress or goal_met",
            "example": "some_progress",
        },
    )
    comment = fields.String(allow_none=True, metadata={"description": "The comment given with that feedback"})
    flags = fields.List(
        fields.String(),
        required=True,
        metadata={"description": f"Active flags: {FLAGS_DESCRIPTION}", "example": ["inactive"]},
    )
    case_id = fields.Integer(allow_none=True, metadata={"description": "The case open about it, if any"})


class MonitoringCaseSchema(Schema):
    id = fields.Integer(required=True, metadata={"example": 2})
    case_type = fields.String(required=True, metadata={"description": "change, end or misconduct", "example": "change"})
    status = fields.String(required=True, metadata={"example": "under_review"})
    opened_at = fields.DateTime(required=True)
    mentorship_id = fields.Integer(required=True, metadata={"example": 7})
    student = fields.String(required=True, metadata={"example": "Asha Verma"})
    mentor = fields.String(required=True, metadata={"example": "Rahul Menon"})


MonitoringSettingsSchema = Schema.from_dict(
    {
        name: fields.Float(required=True, metadata={"description": f"The {rule} window, in {unit}"})
        for name, (rule, _default, unit) in WINDOWS.items()
    },
    name="MonitoringSettingsSchema",
)


class DailyChecksSchema(Schema):
    last_run = fields.DateTime(
        allow_none=True, metadata={"description": "The time the latest full run of the checks ran as of (UTC)"}
    )
    reminders = fields.Integer(
        required=True, metadata={"description": "Reminders sent in the 24 hours up to that run", "example": 3}
    )
    failed = fields.List(fields.String(), required=True, metadata={"description": "Checks that failed in that run"})


class MonitoringSchema(Schema):
    rows = fields.List(fields.Nested(MonitoringRowSchema), required=True)
    cases = fields.List(fields.Nested(MonitoringCaseSchema), required=True)
    settings = fields.Nested(MonitoringSettingsSchema, required=True)
    daily_checks = fields.Nested(DailyChecksSchema, required=True)


# US-24: one mentorship's feedback review (I8) and its wellbeing flag


class ReviewSessionSchema(Schema):
    id = fields.Integer(required=True, metadata={"example": 31})
    date = fields.Date(
        required=True, metadata={"description": "When it was held, or is planned", "example": "2026-11-28"}
    )
    duration = fields.Integer(allow_none=True, metadata={"description": "Minutes", "example": 45})
    status = fields.String(required=True, metadata={"description": "planned, held or cancelled", "example": "held"})
    confirmed = fields.Boolean(
        required=True, metadata={"description": "The other participant confirmed it was held", "example": True}
    )


class ReviewFeedbackSchema(Schema):
    id = fields.Integer(required=True, metadata={"example": 12})
    date = fields.DateTime(required=True, metadata={"description": "When it was submitted (UTC)"})
    from_ = fields.String(
        required=True,
        data_key="from",
        attribute="from",
        metadata={"description": "Who gave it: Student or Mentor", "example": "Student"},
    )
    progress = fields.String(
        required=True, metadata={"description": "no_progress, some_progress or goal_met", "example": "some_progress"}
    )
    comment = fields.String(allow_none=True, metadata={"example": "We set a plan for my portfolio."})


class WellbeingFlagSchema(Schema):
    feedback_id = fields.Integer(
        allow_none=True, metadata={"description": "The student's feedback the flag points to", "example": 12}
    )
    quote = fields.String(
        required=True,
        metadata={
            "description": "The words in the comment that raised it",
            "example": "I feel completely overwhelmed.",
        },
    )
    why = fields.String(
        required=True,
        metadata={
            "description": "Why it was flagged",
            "example": "It mentions feeling overwhelmed, stressed or burnt out.",
        },
    )
    source = fields.String(
        required=True,
        metadata={
            "description": "model when the AI check raised it; rules when the rule-based check did",
            "example": "model",
        },
    )
    status = fields.String(
        required=True,
        metadata={
            "description": "open; reviewed when IIC will follow up; dismissed when IIC found it not a concern",
            "example": "open",
        },
    )
    raised_at = fields.DateTime(required=True, metadata={"description": "When the latest flagged comment was checked"})
    resolved_at = fields.DateTime(allow_none=True, metadata={"description": "When IIC answered"})


class MentorshipReviewSchema(Schema):
    id = fields.Integer(required=True, metadata={"description": "The mentorship", "example": 7})
    status = fields.String(
        required=True, metadata={"description": "active, ended_by_mentor or ended_by_iic", "example": "active"}
    )
    student = fields.String(required=True, metadata={"example": "Asha Verma"})
    mentor = fields.String(required=True, metadata={"example": "Rahul Menon"})
    started_at = fields.DateTime(required=True, metadata={"description": "When the mentor accepted (UTC)"})
    case_id = fields.Integer(allow_none=True, metadata={"description": "The case open about it, if any"})
    goal = fields.String(allow_none=True, metadata={"example": "Land a data engineering internship."})
    steps = fields.Nested(StepSchema, many=True, required=True, metadata={"description": "The next steps (US-06)"})
    sessions = fields.Nested(
        ReviewSessionSchema,
        many=True,
        required=True,
        metadata={"description": "Newest first: dates and durations only, never what was discussed"},
    )
    feedback = fields.Nested(
        ReviewFeedbackSchema, many=True, required=True, metadata={"description": "Both sides' feedback, newest first"}
    )
    flag = fields.Nested(
        WellbeingFlagSchema,
        allow_none=True,
        required=True,
        metadata={"description": "The open wellbeing flag, or else the latest one IIC answered; null if none"},
    )
    history = fields.List(
        fields.Nested(AuditEntrySchema),
        required=True,
        metadata={"description": "The mentorship's and its feedback's audit entries, newest first"},
    )


class WellbeingResolveSchema(Schema):
    outcome = fields.String(
        required=True,
        validate=validate.OneOf(["reviewed", "dismissed"]),
        metadata={"description": "reviewed (I'll follow up) or dismissed (Not a concern)", "example": "reviewed"},
    )
