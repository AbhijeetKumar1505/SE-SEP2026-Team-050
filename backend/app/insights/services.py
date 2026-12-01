"""C12 business rules: programme insights for leadership and IIC (US-19).

Aggregates only. Nothing here returns a name, an email or a problem's text: counts per topic, a
median, and counts of outcomes (Milestone 2 design, C12).

A range is the last 3, 6 or 12 months up to now. Demand (problems submitted, still unassigned) and
time to assignment count what happened in the range; mentors available and active mentorships are
as of now. Outcomes count the mentorships that ended in the range, by their latest progress feedback.
"""

import csv
import io
from datetime import datetime, timedelta
from statistics import median

from sqlalchemy import func

from ..extensions import db
from ..mentors.services import assignable_mentors
from ..mentorships.models import Mentorship
from ..models import as_utc, utcnow
from ..problems.models import Problem
from ..settings.models import TopicTag

RANGES = {"3m": 91, "6m": 182, "12m": 365}  # days
RATIO_THRESHOLD = 3  # "demand outstrips supply" at this many problems per available mentor
UNASSIGNED = ("submitted", "under_review", "reassignment_needed")  # no mentor assigned or accepted
ENDED = ("ended_by_mentor", "ended_by_iic")  # a mentorship that ran, then ended (not an expired assignment)
PROGRESS = ("goal_met", "some_progress", "no_progress")  # the progress statuses feedback can give (C10)


def _window(range_: str, now: datetime) -> tuple[datetime, datetime]:
    start = now - timedelta(days=RANGES[range_])
    return start, start - (now - start)


def _problems_between(start: datetime, end: datetime) -> list[Problem]:
    return db.session.query(Problem).filter(Problem.submitted_at >= start, Problem.submitted_at < end).all()


def _change_pct(current: int, previous: int) -> int | None:
    """Percentage change on the previous period of the same length; None when there was nothing to compare."""
    if previous == 0:
        return None
    return round((current - previous) * 100 / previous)


def _median_days_to_assignment(problems: list[Problem]) -> float | None:
    """From submission to IIC's first assignment, for problems submitted in the range that have one."""
    waits = []
    for problem in problems:
        assigned = [as_utc(m.assigned_at) for m in problem.mentorships if m.assigned_at is not None]
        if assigned:
            waits.append((min(assigned) - as_utc(problem.submitted_at)).total_seconds() / 86400)
    return round(median(waits), 1) if waits else None


def _topics(problems: list[Problem]) -> list[dict]:
    """Per topic: problems submitted in the range, mentors available now, and those problems still unassigned."""
    counts: dict[int, dict] = {}

    def entry(tag: TopicTag) -> dict:
        return counts.setdefault(
            tag.id, {"id": tag.id, "topic": tag.name, "problems": 0, "mentors": 0, "unassigned": 0}
        )

    for problem in problems:
        for tag in problem.tags:
            row = entry(tag)
            row["problems"] += 1
            row["unassigned"] += problem.status in UNASSIGNED
    for mentor in assignable_mentors().all():
        for tag in mentor.tags:
            if not tag.retired or tag.id in counts:
                entry(tag)["mentors"] += 1
    return sorted(counts.values(), key=lambda row: (-row["problems"], -row["mentors"], row["topic"]))


def _outcomes(start: datetime, end: datetime) -> dict:
    """Mentorships that ended in the range, by their latest progress feedback."""
    ended = (
        db.session.query(Mentorship)
        .filter(Mentorship.status.in_(ENDED), Mentorship.ended_at >= start, Mentorship.ended_at < end)
        .all()
    )
    result = {"ended": len(ended), "goal_met": 0, "some_progress": 0, "no_progress": 0, "no_feedback": 0}
    for mentorship in ended:
        latest = max(mentorship.feedbacks, key=lambda f: (as_utc(f.submitted_at), f.id), default=None)
        result[latest.progress_status if latest and latest.progress_status in PROGRESS else "no_feedback"] += 1
    return result


def insights(range_: str, now: datetime | None = None) -> dict:
    now = as_utc(now or utcnow())
    start, previous_start = _window(range_, now)
    problems = _problems_between(start, now)
    previous = (
        db.session.query(func.count(Problem.id))
        .filter(Problem.submitted_at >= previous_start, Problem.submitted_at < start)
        .scalar()
    )
    return {
        "range": range_,
        "start": start,
        "as_of": now,
        "problems_submitted": len(problems),
        "change_pct": _change_pct(len(problems), previous),
        "median_days_to_assignment": _median_days_to_assignment(problems),
        "active_mentorships": db.session.query(func.count(Mentorship.id)).filter_by(status="active").scalar(),
        "still_unassigned": sum(1 for p in problems if p.status in UNASSIGNED),
        "topics": _topics(problems),
        "outcomes": _outcomes(start, now),
        "ratio_threshold": RATIO_THRESHOLD,
    }


CSV_COLUMNS = ["Topic", "Problems submitted", "Mentors available", "Still unassigned"]


def insights_csv(range_: str, now: datetime | None = None) -> str:
    """The report as CSV: one row per topic, then the totals. Aggregates only, like the report itself."""
    data = insights(range_, now)
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(CSV_COLUMNS)
    for row in data["topics"]:
        writer.writerow([row["topic"], row["problems"], row["mentors"], row["unassigned"]])
    writer.writerow([])
    writer.writerow(["Range", f"{data['start']:%Y-%m-%d} to {data['as_of']:%Y-%m-%d}"])
    writer.writerow(["Problems submitted", data["problems_submitted"]])
    writer.writerow(["Still unassigned", data["still_unassigned"]])
    median_days = data["median_days_to_assignment"]
    writer.writerow(["Median days to assignment", "" if median_days is None else median_days])
    writer.writerow(["Active mentorships", data["active_mentorships"]])
    for key, label in (
        ("ended", "Mentorships ended"),
        ("goal_met", "Ended: goal met"),
        ("some_progress", "Ended: some progress"),
        ("no_progress", "Ended: no progress"),
        ("no_feedback", "Ended: no feedback"),
    ):
        writer.writerow([label, data["outcomes"][key]])
    return out.getvalue()
