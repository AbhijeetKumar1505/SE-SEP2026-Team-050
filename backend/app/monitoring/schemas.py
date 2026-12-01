from marshmallow import Schema, fields, validate

from ..settings.timing import WINDOWS
from .services import FLAG_TYPES

# The API uses the database's short names. The web app maps them to the labels it shows.
FLAGS_DESCRIPTION = "reassignment_needed, first_session_overdue, inactive or feedback_overdue"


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
