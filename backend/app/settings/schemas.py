from marshmallow import Schema, ValidationError, fields, pre_load, validate, validates_schema

from .timing import WINDOWS


class TagSchema(Schema):
    id = fields.Integer(required=True, metadata={"example": 3})
    name = fields.String(required=True, metadata={"example": "Data engineering"})
    group = fields.String(
        required=True,
        allow_none=True,
        metadata={"description": "The tag's group, as IIC lists it", "example": "Technical skills"},
    )
    problems = fields.Integer(required=True, metadata={"description": "Problems using this tag", "example": 12})
    active = fields.Boolean(required=True, metadata={"description": "False once IIC retires the tag"})


class TagCreateSchema(Schema):
    name = fields.String(
        required=True,
        validate=validate.Length(min=2, max=100),
        metadata={"example": "Data engineering"},
    )
    group = fields.String(
        required=True,
        validate=validate.Length(min=2, max=64),
        metadata={"example": "Technical skills"},
    )


class TagUpdateSchema(Schema):
    active = fields.Boolean(required=True, metadata={"description": "False retires the tag; true restores it"})


# ---- Timing windows and default capacity (C4, US-21) ----

# The limits match the settings page: up to 720 hours (30 days), 90 days, and 20 students.
UNIT_MAX = {"hours": 720, "days": 90}
CAPACITY_MAX = 20
LABELS = {
    "accept_hours": "How long a mentor has to accept or decline",
    "reminder_hours": "When the mentor is reminded of an unanswered assignment",
    "first_session_days": "When a missing first session is flagged",
    "inactive_days": "When a mentorship without a held session is flagged Inactive",
    "reassign_days": "How much longer after Inactive before Reassignment needed",
    "feedback_days": "How often progress feedback is due",
    "feedback_overdue_days": "When missing feedback is flagged Feedback overdue",
}
CAPACITY_DESCRIPTION = "Students a newly added mentor can take at once; current mentors keep theirs"

TimingSchema = Schema.from_dict(
    {
        **{
            name: fields.Float(required=True, metadata={"description": f"{LABELS[name]}, in {unit}"})
            for name, (_rule, _default, unit) in WINDOWS.items()
        },
        "default_capacity": fields.Integer(required=True, metadata={"description": CAPACITY_DESCRIPTION}),
    },
    name="TimingSchema",
)

_TimingValues = Schema.from_dict(
    {
        **{
            name: fields.Integer(
                required=True,
                strict=True,
                validate=validate.Range(min=1, max=UNIT_MAX[unit], error=f"Enter 1 to {UNIT_MAX[unit]} {unit}."),
                metadata={"description": f"{LABELS[name]}, in whole {unit}"},
            )
            for name, (_rule, _default, unit) in WINDOWS.items()
        },
        "default_capacity": fields.Integer(
            required=True,
            strict=True,
            validate=validate.Range(min=1, max=CAPACITY_MAX, error=f"Enter 1 to {CAPACITY_MAX} students."),
            metadata={"description": CAPACITY_DESCRIPTION},
        ),
    },
    name="_TimingValues",
)


class TimingUpdateSchema(_TimingValues):
    """Every value, as whole numbers. The reminder must come before the response window ends."""

    @validates_schema
    def reminder_before_deadline(self, data, **kwargs):
        if "reminder_hours" in data and "accept_hours" in data and data["reminder_hours"] >= data["accept_hours"]:
            raise ValidationError("Remind the mentor before the response window ends.", field_name="reminder_hours")


# ---- Approved email domains (US-01) ----


class DomainSchema(Schema):
    domain = fields.String(required=True, metadata={"example": "ds.study.iitm.ac.in"})
    users = fields.Integer(required=True, metadata={"description": "Accounts on this domain", "example": 120})


class DomainCreateSchema(Schema):
    domain = fields.String(
        required=True,
        validate=[
            validate.Length(max=253),
            validate.Regexp(r"^[a-z0-9-]+(\.[a-z0-9-]+)+$", error="Enter a domain like ds.study.iitm.ac.in."),
        ],
        metadata={"example": "es.study.iitm.ac.in"},
    )

    @pre_load
    def normalise(self, data, **kwargs):
        if isinstance(data, dict) and isinstance(data.get("domain"), str):
            data = {**data, "domain": data["domain"].strip().lower()}
        return data
