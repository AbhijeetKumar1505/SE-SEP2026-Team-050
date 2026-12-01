"""US-17 monitoring view (SCRUM-142, tests for SCRUM-144): GET /api/monitoring for IIC."""

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import event

from app.auth.models import IIC, MENTOR, STUDENT
from app.cases.models import CaseRecord
from app.extensions import db
from app.feedback.models import Feedback
from app.mentorships.models import Mentorship
from app.monitoring.models import CheckRun, MonitoringFlag
from app.monitoring.runner import run_checks
from app.problems.models import Problem
from app.sessions.models import Session as MentoringSession
from app.settings.models import TimingWindow
from app.students.models import Student

URL = "/api/monitoring"
NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
DAY = timedelta(days=1)


@pytest.fixture
def make_mentorship(make_user, sample_mentor):
    """An active mentorship with sample_mentor for a new student, accepted `days_ago` days before NOW."""

    def make(name, days_ago=1, status="active"):
        user = make_user(STUDENT)
        student = Student(user_id=user.id, student_number=f"24F{user.id:07d}", name=name)
        problem = Problem(student=student, title=f"{name}'s problem", description="x" * 40, status="mentor_assigned")
        mentorship = Mentorship(
            problem=problem,
            mentor=sample_mentor,
            status=status,
            assigned_at=NOW - (days_ago + 1) * DAY,
            answered_at=NOW - days_ago * DAY,
        )
        db.session.add_all([student, problem, mentorship])
        db.session.commit()
        return mentorship

    return make


def session(mentorship, *, status="held", when, confirmed_by=None, note=None):
    s = MentoringSession(
        mentorship_id=mentorship.id,
        status=status,
        held_at=when if status == "held" else None,
        planned_at=when,
        duration_minutes=45,
        confirmed_by_user_id=confirmed_by.id if confirmed_by else None,
        private_note=note,
    )
    db.session.add(s)
    db.session.commit()
    return s


def flag(mentorship, flag_type, status="active"):
    db.session.add(MonitoringFlag(mentorship_id=mentorship.id, flag_type=flag_type, status=status, raised_at=NOW))
    db.session.commit()


def view(iic_client, **query):
    response = iic_client.get(URL, query_string=query)
    assert response.status_code == 200, response.get_json()
    return response.get_json()


# Who can see it


@pytest.mark.parametrize("role", [STUDENT, MENTOR])
def test_only_iic_can_see_the_monitoring_view(client, login_as, role):
    assert client.get(URL).status_code == 401
    assert client.get(URL, headers=login_as(role)).status_code == 403
    assert client.get(URL, headers=login_as(IIC)).status_code == 200


# The rows


def test_a_row_has_sessions_progress_and_no_private_content(iic_client, sample_mentorship, student_user, mentor_user):
    session(sample_mentorship, when=NOW - 9 * DAY, confirmed_by=student_user, note="SECRET private note")
    session(sample_mentorship, when=NOW - 2 * DAY)
    session(sample_mentorship, status="planned", when=NOW + 3 * DAY)
    session(sample_mentorship, status="cancelled", when=NOW - DAY)
    db.session.add_all(
        [
            Feedback(
                mentorship_id=sample_mentorship.id,
                author_user_id=mentor_user.id,
                progress_status="no_progress",
                comments="Older feedback",
                submitted_at=NOW - 5 * DAY,
            ),
            Feedback(
                mentorship_id=sample_mentorship.id,
                author_user_id=student_user.id,
                progress_status="some_progress",
                comments="Resume reviewed",
                submitted_at=NOW - DAY,
            ),
        ]
    )
    db.session.commit()

    response = iic_client.get(URL)
    [row] = response.get_json()["rows"]
    assert row == {
        "id": sample_mentorship.id,
        "student": "Sample Student",
        "mentor": "Sample Mentor",
        "started_at": row["started_at"],
        "logged": 2,
        "confirmed": 1,
        "last_session": (NOW - 2 * DAY).isoformat(),
        "progress": "some_progress",
        "comment": "Resume reviewed",
        "flags": [],
        "case_id": None,
    }
    assert "SECRET" not in response.get_data(as_text=True)


def test_a_new_mentorship_has_no_sessions_or_progress_yet(iic_client, sample_mentorship):
    [row] = view(iic_client)["rows"]
    assert (row["logged"], row["confirmed"], row["last_session"], row["progress"]) == (0, 0, None, None)


def test_only_active_mentorships_are_listed(iic_client, make_mentorship):
    active = make_mentorship("Active Student")
    for status in ("pending", "expired", "ended_by_mentor", "ended_by_iic"):
        make_mentorship(f"{status} student", status=status)
    assert [row["id"] for row in view(iic_client)["rows"]] == [active.id]


def test_flagged_rows_come_first_with_their_active_flags(iic_client, make_mentorship):
    oldest_unflagged = make_mentorship("Unflagged Old", days_ago=20)
    one_flag = make_mentorship("One Flag", days_ago=2)
    two_flags = make_mentorship("Two Flags", days_ago=1)
    flag(one_flag, "first_session_overdue", status="resolved")
    flag(one_flag, "inactive")
    flag(two_flags, "inactive")
    flag(two_flags, "reassignment_needed")

    rows = view(iic_client)["rows"]
    assert [row["id"] for row in rows] == [two_flags.id, one_flag.id, oldest_unflagged.id]
    assert [row["flags"] for row in rows] == [["reassignment_needed", "inactive"], ["inactive"], []]


def test_iic_can_filter_by_a_flag(iic_client, make_mentorship):
    inactive = make_mentorship("Inactive Student")
    make_mentorship("Fine Student")
    flag(inactive, "inactive")
    assert [row["id"] for row in view(iic_client, flag="inactive")["rows"]] == [inactive.id]
    assert view(iic_client, flag="feedback_overdue")["rows"] == []
    assert iic_client.get(URL, query_string={"flag": "nope"}).status_code == 422


def test_the_flags_raised_by_the_checks_appear(iic_client, make_mentorship):
    quiet = make_mentorship("Quiet Student", days_ago=0)
    run_checks(now=NOW + 14 * DAY)
    [row] = view(iic_client)["rows"]
    assert row["id"] == quiet.id
    assert row["flags"] == ["first_session_overdue", "inactive"]


# Cases


def test_open_cases_are_listed_and_linked_from_their_row(iic_client, sample_mentorship, student_user):
    case = CaseRecord(
        mentorship_id=sample_mentorship.id,
        reporter_user_id=student_user.id,
        case_type="change",
        details="I would like a mentor closer to data engineering, please.",
        opened_at=NOW,
    )
    decided = CaseRecord(
        mentorship_id=sample_mentorship.id,
        reporter_user_id=student_user.id,
        case_type="end",
        status="decided",
        details="An older case that IIC has already decided on.",
        opened_at=NOW - 30 * DAY,
    )
    db.session.add_all([case, decided])
    db.session.commit()

    data = view(iic_client)
    assert data["rows"][0]["case_id"] == case.id
    [listed] = data["cases"]
    assert listed == {
        "id": case.id,
        "case_type": "change",
        "status": "under_review",
        "opened_at": listed["opened_at"],
        "mentorship_id": sample_mentorship.id,
        "student": "Sample Student",
        "mentor": "Sample Mentor",
    }


# The windows and the checks


def test_the_settings_are_the_current_timing_windows(iic_client):
    assert view(iic_client)["settings"] == {
        "accept_hours": 72,
        "reminder_hours": 48,
        "first_session_days": 10,
        "inactive_days": 14,
        "reassign_days": 7,
        "feedback_days": 14,
        "feedback_overdue_days": 7,
    }
    db.session.query(TimingWindow).filter_by(rule_name="session_inactive").one().hours = 36
    db.session.commit()
    assert view(iic_client)["settings"]["inactive_days"] == 1.5


def test_before_the_checks_run_there_is_no_last_run(iic_client):
    assert view(iic_client)["daily_checks"] == {"last_run": None, "reminders": 0, "failed": []}


def test_the_last_full_run_and_its_reminders_are_shown(iic_client, sample_mentorship):
    sample_mentorship.answered_at = NOW - DAY  # recently accepted: no escalation is due
    session(sample_mentorship, status="planned", when=NOW + timedelta(hours=5))
    run_checks(now=NOW)  # reminds both participants of the session
    run_checks(now=NOW + DAY / 2, only=["session_reminders"])  # a partial run is not recorded
    assert view(iic_client)["daily_checks"] == {"last_run": NOW.isoformat(), "reminders": 2, "failed": []}

    run_checks(now=NOW + 2 * DAY)  # the reminders are more than a day old by now
    assert view(iic_client)["daily_checks"]["reminders"] == 0
    assert db.session.query(CheckRun).count() == 2


def test_a_failed_check_is_reported(iic_client, monkeypatch):
    from app.monitoring import checks

    def broken(now):
        raise RuntimeError("boom")

    monkeypatch.setattr(checks, "CHECKS", {"broken": broken, "fine": lambda now: 1})
    run_checks(now=NOW)
    [run] = db.session.query(CheckRun).all()
    assert (run.count, run.failed) == (1, "broken")
    assert view(iic_client)["daily_checks"]["failed"] == ["broken"]


# Speed


def test_the_view_takes_as_many_queries_for_many_mentorships_as_for_one(iic_client, make_mentorship, student_user):
    def busy(name):
        mentorship = make_mentorship(name)
        session(mentorship, when=NOW - DAY)
        flag(mentorship, "inactive")
        db.session.add_all(
            [
                Feedback(
                    mentorship_id=mentorship.id,
                    author_user_id=student_user.id,
                    progress_status="some_progress",
                    submitted_at=NOW,
                ),
                CaseRecord(
                    mentorship_id=mentorship.id,
                    reporter_user_id=student_user.id,
                    case_type="change",
                    details="I would like a mentor closer to data engineering, please.",
                    opened_at=NOW,
                ),
            ]
        )
        db.session.commit()

    def queries():
        statements = []

        def count(conn, cursor, statement, *args):
            statements.append(statement)

        db.session.expire_all()  # load everything afresh each time, as a new request would
        event.listen(db.engine, "before_cursor_execute", count)
        try:
            data = view(iic_client)
        finally:
            event.remove(db.engine, "before_cursor_execute", count)
        return len(data["rows"]), len(statements)

    busy("First Student")
    view(iic_client)  # warm up
    rows_for_one, queries_for_one = queries()
    for n in range(4):
        busy(f"Student {n}")
    assert queries() == (rows_for_one + 4, queries_for_one)


def test_cancelled_session_does_not_prevent_inactive_and_all_flag_filters_work(iic_client, make_mentorship):
    quiet = make_mentorship("Cancelled Only", days_ago=0)
    session(quiet, status="cancelled", when=NOW + 10 * DAY)
    run_checks(now=NOW + 14 * DAY)
    assert [row["id"] for row in view(iic_client, flag="inactive")["rows"]] == [quiet.id]
    assert [row["id"] for row in view(iic_client, flag="first_session_overdue")["rows"]] == [quiet.id]
    assert view(iic_client, flag="reassignment_needed")["rows"] == []
