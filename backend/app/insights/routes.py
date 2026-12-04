from flask import Response

from ..auth.models import IIC, LEADERSHIP
from ..openapi import ApiBlueprint
from . import services
from .schemas import InsightsQuerySchema, InsightsSchema

CSV_EXAMPLE = (
    "Topic,Problems submitted,Mentors available,Still unassigned\n"
    "Data engineering,4,1,2\n"
    "\n"
    "Range,2026-09-04 to 2026-12-04\n"
    "Problems submitted,12\n"
)

blp = ApiBlueprint(
    "insights",
    __name__,
    url_prefix="/api/insights",
    description=("C12 Programme insights: Aggregate demand, supply and outcome figures for leadership (US-19)."),
)


@blp.route("")
@blp.stories("US-19")
@blp.auth(LEADERSHIP, IIC)
@blp.arguments(InsightsQuerySchema, location="query")
@blp.response(200, InsightsSchema)
def get_insights(args):
    """Programme insights

    For the last 3, 6 or 12 months (`range`):
    - **Demand:** problems submitted, with the change on the previous period of the same length.
    - **Supply:** mentors available now for each topic.
    - **Time to assignment:** the median from submission to IIC's first assignment.
    - **Still unassigned:** problems from the range without a mentor.
    - **Active mentorships:** as of now.
    - **Outcomes:** mentorships that ended in the range, counted by their latest progress feedback.

    Aggregates only: no names, contact details or problem text.
    """
    return services.insights(args["range"])


@blp.route("/export")
@blp.stories("US-19")
@blp.auth(LEADERSHIP, IIC)
@blp.arguments(InsightsQuerySchema, location="query")
@blp.response(200, content_type="text/csv", description="The report as CSV: a row per topic, then the totals")
@blp.doc(
    responses={
        200: {
            "headers": {
                "Content-Disposition": {
                    "description": "Saves it as programme-insights-<range>.csv",
                    "schema": {"type": "string", "example": 'attachment; filename="programme-insights-3m.csv"'},
                }
            },
            "content": {"text/csv": {"schema": {"type": "string"}, "example": CSV_EXAMPLE}},
        }
    }
)
def export_insights(args):
    """Download the insights as CSV

    The same figures as the report, as a CSV file: one row per topic (problems submitted, mentors
    available, still unassigned), then the totals and outcomes. Aggregates only.
    """
    body = services.insights_csv(args["range"])
    filename = f"programme-insights-{args['range']}.csv"
    return Response(body, mimetype="text/csv", headers={"Content-Disposition": f'attachment; filename="{filename}"'})
