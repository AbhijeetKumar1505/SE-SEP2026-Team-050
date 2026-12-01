"""The timing windows and default capacity IIC sees and changes on the settings page (C4, US-21).

Each window is a TIMING_WINDOW row in hours; the page shows some in hours and some in days. The
checks read the windows through services.timing_hours, so a change applies from their next run.
"""

from ..audit import services as audit
from ..auth.models import User
from ..extensions import db
from ..monitoring import escalations
from .models import TimingWindow
from .services import default_capacity, set_default_capacity, timing_hours

# Name on the page -> (C4 rule, default hours, unit shown). The feedback defaults are the design's,
# until the checkpoint reminders (SCRUM-136) use them.
WINDOWS = {
    "accept_hours": ("assignment_response", escalations.ASSIGNMENT_RESPONSE_HOURS, "hours"),
    "reminder_hours": ("assignment_reminder", escalations.ASSIGNMENT_REMINDER_HOURS, "hours"),
    "first_session_days": ("first_session_overdue", escalations.FIRST_SESSION_OVERDUE_HOURS, "days"),
    "inactive_days": ("session_inactive", escalations.INACTIVE_HOURS, "days"),
    "reassign_days": ("reassignment_needed", escalations.REASSIGN_AFTER_INACTIVE_HOURS, "days"),
    "feedback_days": ("feedback_checkpoint", 14 * 24, "days"),
    "feedback_overdue_days": ("feedback_overdue", 7 * 24, "days"),
}
HOURS_PER = {"hours": 1, "days": 24}


def _in_unit(hours: int, unit: str) -> float:
    value = hours / HOURS_PER[unit]
    return int(value) if value.is_integer() else round(value, 1)


def window_settings() -> dict:
    """The current timing windows, in the units the pages show them in."""
    return {name: _in_unit(timing_hours(rule, default), unit) for name, (rule, default, unit) in WINDOWS.items()}


def timing_settings() -> dict:
    return {**window_settings(), "default_capacity": default_capacity()}


def update_timing(values: dict, *, actor: User) -> dict:
    """Save the windows and the default capacity IIC entered. Only what changed is logged."""
    before = timing_settings()
    changes = []
    for name, (rule, _default, unit) in WINDOWS.items():
        if values[name] == before[name]:
            continue
        window = db.session.query(TimingWindow).filter_by(rule_name=rule).one_or_none()
        if window is None:
            window = TimingWindow(rule_name=rule)
            db.session.add(window)
        window.hours = values[name] * HOURS_PER[unit]
        window.enabled = True
        changes.append(f"{name} {before[name]} → {values[name]}")
    if values["default_capacity"] != before["default_capacity"]:
        set_default_capacity(values["default_capacity"])
        changes.append(f"default_capacity {before['default_capacity']} → {values['default_capacity']}")
    if not changes:  # saving the same values again is not an error, and logs nothing
        return before
    audit.record("update_timing_windows", "setting", None, actor=actor, details="; ".join(changes) + ".")
    db.session.commit()
    return timing_settings()
