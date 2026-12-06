"""US-12 (SCRUM-138): the two-week checkpoint reminder, the Feedback overdue flag and IIC-only visibility.

Every test passes the time to the checks, as the scheduler does, so no test depends on the clock. The
mentorship is accepted at ACCEPTED; a checkpoint falls due 14 days after the mentor's last feedback (or
after acceptance), and the mentorship is flagged Feedback overdue 7 days after that.
"""

from datetime import UTC, datetime, timedelta

import pytest

from app.extensions import db
from app.feedback.models import Feedback
from app.monitoring.models import MonitoringFlag
from app.monitoring.runner import run_checks
from app.notifications.models import Notification

MONITORING = "/api/monitoring"
TIMING = "/api/settings/timing"
ACCEPTED = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
DAY = timedelta(days=1)
MINUTE = timedelta(minutes=1)
TIMING_DEFAULTS = {
    "accept_hours": 72,
    "reminder_hours": 48,
    "first_session_days": 10,
    "inactive_days": 14,
    "reassign_days": 7,
    "feedback_days": 14,
    "feedback_overdue_days": 7,
    "default_capacity": 1,
}


@pytest.fixture
def accepted(sample_mentorship):
    """sample_mentorship, accepted at ACCEPTED, with no feedback yet."""
    sample_mentorship.assigned_at = ACCEPTED
    sample_mentorship.answered_at = ACCEPTED
    sample_mentorship.reached_out_at = ACCEPTED
    db.session.commit()
    return sample_mentorship


def check(name, when):
    run_checks(now=when, only=[name])


def reminders(user):
    """How many checkpoint reminders this user has been sent."""
    return (
        db.session.query(Notification)
        .filter(
            Notification.recipient_user_id == user.id,
            Notification.template.has(template_key="feedback_checkpoint_reminder"),
        )
        .count()
    )


def give_feedback(mentorship, author, when, status="some_progress"):
    entry = Feedback(
        mentorship_id=mentorship.id,
        author_user_id=author.id,
        progress_status=status,
        submitted_at=when,
    )
    db.session.add(entry)
    db.session.commit()
    return entry


def overdue(iic_client):
    """The IDs of the mentorships IIC sees flagged Feedback overdue."""
    response = iic_client.get(MONITORING, query_string={"flag": "feedback_overdue"})
    assert response.status_code == 200
    return [row["id"] for row in response.get_json()["rows"]]


# The checkpoint reminder: one, two weeks after acceptance


@pytest.mark.parametrize(
    ("waited", "reminded"),
    [(14 * DAY - MINUTE, False), (14 * DAY, True), (20 * DAY, True)],
    ids=["just-under-14-days", "14-days", "20-days"],
)
def test_the_mentor_is_reminded_once_the_two_weeks_are_up(accepted, mentor_user, student_user, waited, reminded):
    check("feedback_reminders", ACCEPTED + waited)
    assert reminders(mentor_user) == (1 if reminded else 0)
    assert reminders(student_user) == 0  # the checkpoint reminder is for the mentor


def test_the_reminder_names_the_student_and_links_to_the_mentorship(
    accepted, mentor_user, sample_mentorship
):
    check("feedback_reminders", ACCEPTED + 14 * DAY)
    notice = (
        db.session.query(Notification)
        .filter(
            Notification.recipient_user_id == mentor_user.id,
            Notification.template.has(template_key="feedback_checkpoint_reminder"),
        )
        .one()
    )
    assert notice.subject == "Progress feedback due for Sample Student"
    assert notice.link == f"/mentor/mentorships/{sample_mentorship.id}"


def test_running_the_checks_again_does_not_send_a_second_reminder(accepted, mentor_user):
    for waited in (14 * DAY, 14 * DAY + timedelta(hours=1), 15 * DAY, 20 * DAY):
        check("feedback_reminders", ACCEPTED + waited)
    assert reminders(mentor_user) == 1


def test_the_next_checkpoint_gets_its_own_single_reminder(accepted, mentor_user):
    check("feedback_reminders", ACCEPTED + 14 * DAY)
    assert reminders(mentor_user) == 1

    give_feedback(accepted, mentor_user, ACCEPTED + 15 * DAY)
    check("feedback_reminders", ACCEPTED + 28 * DAY)  # 13 days after the feedback: not due yet
    assert reminders(mentor_user) == 1

    for waited in (29 * DAY, 30 * DAY, 40 * DAY):  # 14 days after it: one more, however often it runs
        check("feedback_reminders", ACCEPTED + waited)
    assert reminders(mentor_user) == 2


def test_feedback_given_in_time_means_no_reminder(accepted, mentor_user):
    give_feedback(accepted, mentor_user, ACCEPTED + 10 * DAY)
    check("feedback_reminders", ACCEPTED + 14 * DAY)
    check("feedback_reminders", ACCEPTED + 23 * DAY)
    assert reminders(mentor_user) == 0


def test_the_students_feedback_does_not_move_the_mentors_checkpoint(accepted, mentor_user, student_user):
    give_feedback(accepted, student_user, ACCEPTED + 13 * DAY)
    check("feedback_reminders", ACCEPTED + 14 * DAY)
    assert reminders(mentor_user) == 1


@pytest.mark.parametrize("status", ["pending", "ended_by_mentor", "ended_by_iic", "expired"])
def test_only_an_active_mentorship_is_reminded(accepted, mentor_user, status):
    accepted.status = status
    db.session.commit()
    check("feedback_reminders", ACCEPTED + 20 * DAY)
    assert reminders(mentor_user) == 0


@pytest.mark.parametrize("days", [7, 21])
def test_iic_can_change_the_checkpoint_interval(iic_client, accepted, mentor_user, days):
    assert iic_client.put(TIMING, json={**TIMING_DEFAULTS, "feedback_days": days}).status_code == 200

    check("feedback_reminders", ACCEPTED + days * DAY - MINUTE)
    assert reminders(mentor_user) == 0
    check("feedback_reminders", ACCEPTED + days * DAY)
    assert reminders(mentor_user) == 1


# Feedback overdue: 7 days after the checkpoint was due


@pytest.mark.parametrize(
    ("waited", "flagged"),
    [(21 * DAY - MINUTE, False), (21 * DAY, True), (30 * DAY, True)],
    ids=["just-under-21-days", "21-days", "30-days"],
)
def test_the_mentorship_is_flagged_7_days_after_the_checkpoint_was_due(iic_client, accepted, waited, flagged):
    check("feedback_overdue", ACCEPTED + waited)
    assert overdue(iic_client) == ([accepted.id] if flagged else [])


def test_the_flag_shows_in_the_monitoring_row_for_iic(iic_client, accepted):
    check("feedback_overdue", ACCEPTED + 21 * DAY)
    [row] = iic_client.get(MONITORING).get_json()["rows"]
    assert row["id"] == accepted.id
    assert "feedback_overdue" in row["flags"]


def test_the_overdue_count_starts_from_the_mentors_latest_feedback(iic_client, accepted, mentor_user):
    give_feedback(accepted, mentor_user, ACCEPTED + 10 * DAY)  # next checkpoint due at day 24, overdue at day 31
    check("feedback_overdue", ACCEPTED + 30 * DAY)
    assert overdue(iic_client) == []
    check("feedback_overdue", ACCEPTED + 31 * DAY)
    assert overdue(iic_client) == [accepted.id]


def test_running_the_check_again_keeps_a_single_flag(iic_client, accepted):
    for waited in (21 * DAY, 22 * DAY, 25 * DAY):
        check("feedback_overdue", ACCEPTED + waited)
    active = db.session.query(MonitoringFlag).filter_by(
        mentorship_id=accepted.id, flag_type="feedback_overdue", status="active"
    )
    assert active.count() == 1
    assert overdue(iic_client) == [accepted.id]


def test_new_feedback_from_the_mentor_clears_the_flag(iic_client, accepted, mentor_user):
    check("feedback_overdue", ACCEPTED + 21 * DAY)
    assert overdue(iic_client) == [accepted.id]

    give_feedback(accepted, mentor_user, ACCEPTED + 22 * DAY)
    check("feedback_overdue", ACCEPTED + 22 * DAY)
    assert overdue(iic_client) == []
    assert db.session.query(MonitoringFlag).filter_by(flag_type="feedback_overdue").one().status == "resolved"


def test_the_students_feedback_does_not_clear_the_flag(iic_client, accepted, student_user):
    check("feedback_overdue", ACCEPTED + 21 * DAY)
    give_feedback(accepted, student_user, ACCEPTED + 22 * DAY)
    check("feedback_overdue", ACCEPTED + 22 * DAY)
    assert overdue(iic_client) == [accepted.id]


def test_an_ended_mentorship_is_not_flagged(iic_client, accepted):
    accepted.status = "ended_by_mentor"
    db.session.commit()
    check("feedback_overdue", ACCEPTED + 30 * DAY)
    assert db.session.query(MonitoringFlag).filter_by(flag_type="feedback_overdue").count() == 0


# IIC-only


def test_the_overdue_flag_is_not_shown_to_the_student_or_the_mentor(
    student_client, mentor_client, iic_client, accepted
):
    check("feedback_overdue", ACCEPTED + 21 * DAY)
    assert overdue(iic_client) == [accepted.id]

    for viewer, path in (
        (student_client, "/api/mentorships/me"),
        (student_client, f"/api/mentorships/{accepted.id}"),
        (mentor_client, f"/api/mentorships/{accepted.id}"),
        (mentor_client, f"/api/mentors/mentorships/{accepted.id}"),
        (mentor_client, "/api/mentors/me/dashboard"),
    ):
        response = viewer.get(path)
        assert response.status_code == 200
        text = response.get_data(as_text=True)
        assert "feedback_overdue" not in text
        assert "overdue" not in text.lower()
