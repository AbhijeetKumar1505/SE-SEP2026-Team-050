from ..auth.models import IIC
from ..openapi import ApiBlueprint
from . import services
from .schemas import MonitoringQuerySchema, MonitoringSchema

blp = ApiBlueprint(
    "monitoring",
    __name__,
    url_prefix="/api/monitoring",
    description=("C11 Monitoring and alerts: IIC's monitoring view and the daily escalation checks (US-17, US-21)."),
)


@blp.route("")
@blp.stories("US-17", "US-21")
@blp.auth(IIC)
@blp.arguments(MonitoringQuerySchema, location="query")
@blp.response(200, MonitoringSchema)
def get_monitoring(args):
    """IIC's monitoring view

    Every active mentorship with its student, mentor, start date, held and confirmed sessions, last
    session date, latest progress feedback and active flags. Flagged mentorships come first. The flags
    are raised by the scheduled checks: *Inactive* after a time without a held session (US-17), and
    *First session overdue* and *Reassignment needed* from the escalation rules (US-21).

    Also: the cases waiting for IIC's decision, the timing windows the flags use, and when the checks
    last ran. Sessions' private notes and conversation content never appear.
    """
    return services.monitoring_view(args.get("flag"))
