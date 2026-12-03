"""US-19 (SCRUM-148, tests for SCRUM-150): programme insights for leadership, aggregates only (C12)."""

import csv
import io
from datetime import timedelta

import pytest

from app.auth.models import IIC, LEADERSHIP, MENTOR, STUDENT
from app.extensions import db
from app.feedback.models import Feedback
from app.mentors.models import Mentor
from app.mentorships.models import Mentorship
from app.models import utcnow
from app.problems.models import Problem
from app.settings.models import TopicTag
from app.students.models import Student

URL = "/api/insights"
DAY = timedelta(days=1)


@pytest.fixture
def now():
    return utcnow()


@pytest.fixture
def tags():
    data, python, abroad = (
        db.session.query(TopicTag).filter_by(name=name).one()
        for name in ("Data engineering", "Python programming", "Master's or PhD abroad")
    )
    return {"data": data, "python": python, "abroad": abroad}


@pytest.fixture
def make_problem(make_user, now):
    """A problem submitted `days_ago` days before now, with topic tags."""

    def make(days_ago, *tags, status="submitted", name="Private Student"):
        user = make_user(STUDENT)
        student = Student(user_id=user.id, student_number=f"25F{user.id:07d}", name=name)
        problem = Problem(
            student=student,
            title=f"{name}'s secret problem title",
            description="x" * 40,
            status=status,
            submitted_at=now - days_ago * DAY,
            tags=list(tags),
        )
        db.session.add_all([student, problem])
        db.session.commit()
        return problem

    return make


@pytest.fixture
def make_mentor(make_user):
    def make(*tags, status="active", available=True):
        mentor = Mentor(
            user=make_user(MENTOR),
            name="Private Mentor",
            verification_status=status,
            available=available,
            tags=list(tags),
        )
        db.session.add(mentor)
        db.session.commit()
        return mentor

    return make


def mentorship(problem, mentor, *, assigned_days_after, status="active", ended=None):
    m = Mentorship(
        problem=problem,
        mentor=mentor,
        status=status,
        assigned_at=problem.submitted_at + assigned_days_after * DAY,
        ended_at=ended,
    )
    db.session.add(m)
    db.session.commit()
    return m


def feedback(m, status, when):
    db.session.add(
        Feedback(mentorship_id=m.id, author_user_id=m.mentor.user_id, progress_status=status, submitted_at=when)
    )
    db.session.commit()


def report(client, range_="3m"):
    response = client.get(URL, query_string={"range": range_})
    assert response.status_code == 200, response.get_json()
    return response.get_json()


# Who can see it


@pytest.mark.parametrize("path", [URL, f"{URL}/export"])
def test_leadership_and_iic_see_the_insights(client, login_as, path):
    assert client.get(path).status_code == 401
    for role in (STUDENT, MENTOR):
        assert client.get(path, headers=login_as(role)).status_code == 403
    for role in (LEADERSHIP, IIC):
        assert client.get(path, headers=login_as(role)).status_code == 200


def test_the_range_is_3_6_or_12_months(leadership_client):
    assert report(leadership_client, "3m")["range"] == "3m"
    assert leadership_client.get(URL).get_json()["range"] == "3m"  # the default
    response = leadership_client.get(URL, query_string={"range": "2y"})
    assert response.status_code == 422
    assert set(response.get_json()["errors"]["query"]) == {"range"}


def test_with_no_data_everything_is_zero_or_empty(leadership_client):
    data = report(leadership_client)
    assert (data["problems_submitted"], data["change_pct"], data["median_days_to_assignment"]) == (0, None, None)
    assert (data["active_mentorships"], data["still_unassigned"], data["topics"]) == (0, 0, [])
    assert data["outcomes"] == {"ended": 0, "goal_met": 0, "some_progress": 0, "no_progress": 0, "no_feedback": 0}
    assert data["ratio_threshold"] == 3


# Demand


def test_problems_submitted_in_the_range_and_the_change_on_the_previous_one(leadership_client, make_problem):
    for days_ago in (1, 30, 80):
        make_problem(days_ago)
    for days_ago in (100, 150):  # the previous 3 months
        make_problem(days_ago)
    make_problem(300)  # older than both
    data = report(leadership_client)
    assert (data["problems_submitted"], data["change_pct"]) == (3, 50)
    assert report(leadership_client, "6m")["problems_submitted"] == 5
    assert report(leadership_client, "12m")["problems_submitted"] == 6


def test_still_unassigned_counts_problems_without_a_mentor(leadership_client, make_problem):
    for status in ("submitted", "under_review", "reassignment_needed"):
        make_problem(5, status=status)
    for status in ("awaiting_mentor", "mentor_assigned", "closed", "withdrawn"):
        make_problem(5, status=status)
    make_problem(200)  # unassigned, but outside the range
    assert report(leadership_client)["still_unassigned"] == 3


# Time to assignment


def test_the_median_time_from_submission_to_first_assignment(leadership_client, make_problem, sample_mentor):
    for wait in (1, 2, 5):
        mentorship(make_problem(30), sample_mentor, assigned_days_after=wait)
    twice = make_problem(30)
    mentorship(twice, sample_mentor, assigned_days_after=4, status="expired")  # the first assignment counts
    mentorship(twice, sample_mentor, assigned_days_after=10)
    make_problem(30)  # not assigned yet: not in the median
    assert report(leadership_client)["median_days_to_assignment"] == 3.0  # median of 1, 2, 4, 5


# Topics: demand against supply


def test_each_topic_shows_demand_supply_and_unassigned(leadership_client, make_problem, make_mentor, tags):
    make_problem(10, tags["data"], tags["python"])
    make_problem(20, tags["data"], status="mentor_assigned")
    make_problem(30, tags["data"])
    make_problem(200, tags["abroad"])  # outside the range: no demand shown
    make_mentor(tags["python"])
    make_mentor(tags["python"], tags["abroad"])
    make_mentor(tags["data"], available=False)  # not available: not supply
    make_mentor(tags["data"], status="pending_verification")  # not verified: not supply

    topics = report(leadership_client)["topics"]
    assert [(t["topic"], t["problems"], t["mentors"], t["unassigned"]) for t in topics] == [
        ("Data engineering", 3, 0, 2),
        ("Python programming", 1, 2, 1),
        ("Master's or PhD abroad", 0, 1, 0),
    ]
    assert topics[0]["id"] == tags["data"].id


# Active mentorships and outcomes


def test_active_mentorships_are_counted_now(leadership_client, make_problem, sample_mentor):
    mentorship(make_problem(300), sample_mentor, assigned_days_after=1)  # started long ago, still active
    mentorship(make_problem(10), sample_mentor, assigned_days_after=1, status="pending")
    assert report(leadership_client)["active_mentorships"] == 1


def test_outcomes_count_mentorships_ended_in_the_range_by_latest_feedback(
    leadership_client, make_problem, sample_mentor, now
):
    def ended(*statuses, status="ended_by_mentor", days_ago=10):
        m = mentorship(
            make_problem(150), sample_mentor, assigned_days_after=1, status=status, ended=now - days_ago * DAY
        )
        for i, progress in enumerate(statuses):
            feedback(m, progress, now - (60 - i) * DAY)
        return m

    ended("no_progress", "goal_met")  # the latest counts
    ended("goal_met", "some_progress", status="ended_by_iic")
    ended("no_progress")
    ended()  # no feedback
    ended("goal_met", days_ago=120)  # ended before the range
    ended("goal_met", status="expired")  # an assignment that was never accepted
    assert report(leadership_client)["outcomes"] == {
        "ended": 4,
        "goal_met": 1,
        "some_progress": 1,
        "no_progress": 1,
        "no_feedback": 1,
    }
    assert report(leadership_client, "6m")["outcomes"]["ended"] == 5


# Aggregates only, and the CSV export


def test_no_names_emails_or_problem_text_are_returned(leadership_client, make_problem, make_mentor, tags):
    problem = make_problem(5, tags["data"])
    make_mentor(tags["data"])
    responses = [leadership_client.get(URL), leadership_client.get(f"{URL}/export")]
    for response in responses:
        text = response.get_data(as_text=True)
        for private in ("Private Student", "Private Mentor", "secret problem title", problem.student.user.email, "@"):
            assert private not in text


def test_the_csv_export_has_a_row_per_topic_and_the_totals(leadership_client, make_problem, make_mentor, tags):
    make_problem(5, tags["data"])
    make_problem(6, tags["data"], status="mentor_assigned")
    make_mentor(tags["data"])
    response = leadership_client.get(f"{URL}/export", query_string={"range": "6m"})
    assert response.status_code == 200
    assert response.mimetype == "text/csv"
    assert response.headers["Content-Disposition"] == 'attachment; filename="programme-insights-6m.csv"'
    rows = list(csv.reader(io.StringIO(response.get_data(as_text=True))))
    assert rows[0] == ["Topic", "Problems submitted", "Mentors available", "Still unassigned"]
    assert rows[1] == ["Data engineering", "2", "1", "1"]
    totals = {row[0]: row[1] for row in rows[3:] if row}
    assert totals["Problems submitted"] == "2"
    assert totals["Still unassigned"] == "1"
    assert totals["Mentorships ended"] == "0"
    assert totals["Median days to assignment"] == ""


def test_the_export_checks_the_range_too(leadership_client):
    assert leadership_client.get(f"{URL}/export", query_string={"range": "1w"}).status_code == 422


def test_null_change_pct_and_median_when_empty_and_12m_includes_older(leadership_client, make_problem):
    make_problem(200)  # older than 6m, inside 12m
    make_problem(5)
    body_3m = report(leadership_client, "3m")
    assert body_3m["problems_submitted"] == 1
    assert body_3m["change_pct"] is None
    assert body_3m["median_days_to_assignment"] is None

    body_12m = report(leadership_client, "12m")
    assert body_12m["problems_submitted"] == 2
