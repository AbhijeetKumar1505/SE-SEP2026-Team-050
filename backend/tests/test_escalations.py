"""US-21 escalation rules (SCRUM-160, tests for SCRUM-162), and the Inactive flag of US-17 they build on.

Every test passes the time to the checks, as the scheduler does, so moving the clock is just a later `now`.
"""

from datetime import UTC, datetime, timedelta

import pytest

from app.audit.models import AuditLog
from app.auth.models import IIC, MENTOR
from app.extensions import db, mail
from app.mentors.models import Mentor
from app.mentors.services import pool_loads
from app.monitoring.models import MonitoringFlag
from app.monitoring.runner import run_checks
from app.notifications.models import Notification
from app.sessions.models import Session as MentoringSession
from app.settings.models import TimingWindow

NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)
HOUR, DAY = timedelta(hours=1), timedelta(days=1)


def run(check, now):
    [outcome] = run_checks(now=now, only=[check])
    assert outcome.ok, outcome.error
    return outcome.count


def subjects(user):
    return [
        n.subject for n in db.session.query(Notification).filter_by(recipient_user_id=user.id).order_by(Notification.id)
    ]


def flags_of(mentorship):
    db.session.refresh(mentorship)
    return {(flag.flag_type, flag.status) for flag in mentorship.monitoring_flags}


def set_window(rule, hours):
    db.session.query(TimingWindow).filter_by(rule_name=rule).one().hours = hours
    db.session.commit()


def hold(mentorship, when):
    db.session.add(MentoringSession(mentorship_id=mentorship.id, status="held", held_at=when, planned_at=when))
    db.session.commit()


@pytest.fixture
def pending(sample_mentorship, iic_user):
    """sample_mentorship as an assignment the mentor has not answered, made by iic_user at NOW."""
    sample_mentorship.status = "pending"
    sample_mentorship.assigned_at = NOW
    sample_mentorship.assigned_by_user_id = iic_user.id
    sample_mentorship.answered_at = sample_mentorship.reached_out_at = None
    sample_mentorship.problem.status = "awaiting_mentor"
    db.session.commit()
    return sample_mentorship


@pytest.fixture
def accepted(sample_mentorship):
    """sample_mentorship accepted at NOW, with no session yet."""
    sample_mentorship.assigned_at = NOW - DAY
    sample_mentorship.answered_at = NOW
    db.session.commit()
    return sample_mentorship


# 48 hours: one reminder to the mentor


@pytest.mark.parametrize(
    ("waited", "reminded"),
    [(47 * HOUR, False), (48 * HOUR, True), (71 * HOUR, True), (72 * HOUR, False)],
    ids=["47h", "48h", "71h", "72h-expires-instead"],
)
def test_the_mentor_is_reminded_between_48_and_72_hours(app, pending, waited, reminded):
    assert run("assignment_reminders", NOW + waited) == int(reminded)


def test_the_assignment_reminder_goes_once(app, pending, mentor_user):
    with mail.record_messages() as outbox:
        assert run("assignment_reminders", NOW + 50 * HOUR) == 1
        assert run("assignment_reminders", NOW + 60 * HOUR) == 0
    [email] = outbox
    assert email.recipients == [mentor_user.email]
    assert email.subject == "A student is waiting for your answer"
    assert "assigned to you 50 hours ago" in email.body
    assert "within 22 hours" in email.body


# 72 hours: the assignment expires and the problem needs a new mentor


def test_an_unanswered_assignment_expires_after_72_hours(app, pending, student_user, mentor_user, iic_user):
    problem = pending.problem
    assert run("expire_assignments", NOW + 72 * HOUR - timedelta(minutes=1)) == 0

    with mail.record_messages() as outbox:
        assert run("expire_assignments", NOW + 72 * HOUR) == 1
    assert pending.status == "expired"
    assert problem.status == "reassignment_needed"
    assert problem.close_reason == "Sample Mentor did not answer within 72 hours."
    assert sorted(m.recipients[0] for m in outbox) == sorted([student_user.email, mentor_user.email, iic_user.email])
    assert subjects(student_user) == ["IIC is finding you another mentor"]
    assert subjects(iic_user) == [f'Reassignment needed: "{problem.title}"']
    assert subjects(mentor_user) == ["An assignment has gone back to IIC"]
    entry = db.session.query(AuditLog).filter_by(action="expire_assignment").one()
    assert (entry.actor_user_id, entry.entity_id) == (None, pending.id)

    assert run("expire_assignments", NOW + 80 * HOUR) == 0


def test_after_expiry_the_mentor_cannot_accept_and_iic_sees_it_first(app, pending, mentor_client, iic_client):
    run("expire_assignments", NOW + 72 * HOUR)

    assert mentor_client.post(f"/api/mentors/mentorships/{pending.id}/accept").status_code == 409
    assert pool_loads()[0].get(pending.mentor_id, 0) == 0  # the mentor's capacity is freed
    [first, *_] = iic_client.get("/api/problems/queue").get_json()["problems"]
    assert (first["id"], first["status"]) == (pending.problem_id, "reassignment_needed")
    assert first["reassign_reason"] == "Sample Mentor did not answer within 72 hours."
    assert first["mentor"] is None


def test_without_a_known_coordinator_every_iic_user_is_alerted(app, pending, iic_user, make_user):
    other_iic = make_user(IIC)
    pending.assigned_by_user_id = None
    db.session.commit()
    run("expire_assignments", NOW + 72 * HOUR)
    assert len(subjects(iic_user)) == len(subjects(other_iic)) == 1


def test_a_withdrawn_problem_is_not_reminded_and_expires_quietly(app, pending):
    pending.problem.status = "withdrawn"
    db.session.commit()
    with mail.record_messages() as outbox:
        assert run("assignment_reminders", NOW + 50 * HOUR) == 0
        assert run("expire_assignments", NOW + 72 * HOUR) == 1
    assert outbox == []
    assert (pending.status, pending.problem.status) == ("expired", "withdrawn")


def test_iic_can_lengthen_the_response_window(app, pending):
    set_window("assignment_response", 96)
    assert run("expire_assignments", NOW + 80 * HOUR) == 0
    assert run("assignment_reminders", NOW + 80 * HOUR) == 1
    assert run("expire_assignments", NOW + 96 * HOUR) == 1


def test_hourly_runs_send_one_reminder_then_expire_once(app, pending, mentor_user):
    """The scheduler runs every check each hour; over four days the mentor hears twice, and IIC once."""
    with mail.record_messages() as outbox:
        for hour in range(0, 97):
            assert all(outcome.ok for outcome in run_checks(now=NOW + hour * HOUR))
    to_mentor = [m.subject for m in outbox if m.recipients == [mentor_user.email]]
    assert to_mentor == ["A student is waiting for your answer", "An assignment has gone back to IIC"]
    assert pending.status == "expired"


# After acceptance: first-session reminders at 7 days, First session overdue at 10 days


def test_both_sides_are_reminded_7_days_after_acceptance_with_no_session(app, accepted, student_user, mentor_user):
    assert run("first_session_reminders", NOW + 7 * DAY - HOUR) == 0
    with mail.record_messages() as outbox:
        assert run("first_session_reminders", NOW + 7 * DAY) == 2
        assert run("first_session_reminders", NOW + 8 * DAY) == 0
    assert subjects(student_user) == ["Have you reached out to Sample Mentor?"]
    assert subjects(mentor_user) == ["No session yet with Sample Student"]
    assert "accepted your request 7 days ago" in next(m.body for m in outbox if m.recipients == [student_user.email])


def test_a_planned_session_does_not_count_but_a_held_one_does(app, accepted):
    db.session.add(MentoringSession(mentorship_id=accepted.id, status="planned", planned_at=NOW + 9 * DAY))
    db.session.commit()
    assert run("first_session_reminders", NOW + 7 * DAY) == 2

    hold(accepted, NOW + 2 * DAY)
    assert run("first_session_overdue", NOW + 10 * DAY) == 0


def test_first_session_overdue_is_flagged_at_10_days_and_resolved_by_a_session(app, accepted):
    assert run("first_session_overdue", NOW + 10 * DAY - HOUR) == 0
    assert run("first_session_overdue", NOW + 10 * DAY) == 1
    assert run("first_session_overdue", NOW + 11 * DAY) == 0  # one flag, however often the check runs
    [flag] = accepted.monitoring_flags
    assert (flag.flag_type, flag.status, flag.timing_window.rule_name) == (
        "first_session_overdue",
        "active",
        "first_session_overdue",
    )

    hold(accepted, NOW + 11 * DAY)
    assert run("first_session_overdue", NOW + 12 * DAY) == 0
    assert flags_of(accepted) == {("first_session_overdue", "resolved")}


def test_iic_can_change_the_first_session_window(app, accepted):
    set_window("first_session_overdue", 5 * 24)
    assert run("first_session_overdue", NOW + 5 * DAY) == 1


# Inactive (US-17) at 14 days, Reassignment needed 7 days after that


def test_inactive_is_flagged_14_days_after_the_last_session(app, accepted):
    hold(accepted, NOW + DAY)
    assert run("inactive_flags", NOW + 15 * DAY - HOUR) == 0
    assert run("inactive_flags", NOW + 15 * DAY) == 1
    assert flags_of(accepted) == {("inactive", "active")}


def test_a_mentorship_with_no_session_counts_from_acceptance(app, accepted):
    assert run("inactive_flags", NOW + 14 * DAY) == 1


def test_a_new_session_resolves_inactive_and_stops_the_reassignment(app, accepted):
    run("inactive_flags", NOW + 14 * DAY)
    hold(accepted, NOW + 16 * DAY)
    assert run("inactive_flags", NOW + 17 * DAY) == 0
    assert flags_of(accepted) == {("inactive", "resolved")}
    assert run("reassign_inactive", NOW + 21 * DAY) == 0
    assert accepted.problem.status == "mentor_assigned"


def test_7_days_after_inactive_the_problem_needs_a_new_mentor(app, accepted, student_user, mentor_user, iic_user):
    problem = accepted.problem
    accepted.assigned_by_user_id = iic_user.id
    db.session.commit()
    run("inactive_flags", NOW + 14 * DAY)
    assert run("reassign_inactive", NOW + 21 * DAY - HOUR) == 0

    assert run("reassign_inactive", NOW + 21 * DAY) == 1
    assert problem.status == "reassignment_needed"
    assert problem.close_reason == "No session with Sample Mentor for 21 days."
    assert accepted.status == "active"  # the student keeps their mentor until IIC assigns a new one
    assert flags_of(accepted) == {("inactive", "active"), ("reassignment_needed", "active")}
    assert subjects(student_user)[-1] == "IIC is finding you another mentor"
    assert subjects(iic_user)[-1] == f'Reassignment needed: "{problem.title}"'
    assert subjects(mentor_user)[-1] == "IIC will find Sample Student another mentor"

    assert run("reassign_inactive", NOW + 22 * DAY) == 0


def test_iic_can_change_the_days_before_reassignment(app, accepted):
    set_window("reassignment_needed", 2 * 24)
    run("inactive_flags", NOW + 14 * DAY)
    assert run("reassign_inactive", NOW + 16 * DAY) == 1


def test_assigning_a_new_mentor_ends_the_inactive_mentorship(app, accepted, iic_client, make_user, mentor_user):
    run("inactive_flags", NOW + 14 * DAY)
    run("reassign_inactive", NOW + 21 * DAY)
    new_user = make_user(MENTOR)
    new_mentor = Mentor(
        user_id=new_user.id, name="New Mentor", verification_status="active", available=True, capacity=1
    )
    db.session.add(new_mentor)
    db.session.commit()

    response = iic_client.post(f"/api/problems/{accepted.problem_id}/assign", json={"mentor_id": new_mentor.id})
    assert response.status_code == 200, response.get_json()
    assert response.get_json()["status"] == "awaiting_mentor"
    assert (accepted.status, accepted.end_reason) == ("ended_by_iic", "IIC assigned a new mentor.")
    assert flags_of(accepted) == {("inactive", "resolved"), ("reassignment_needed", "resolved")}
    assert subjects(mentor_user)[-1] == "Your mentorship with Sample Student has ended"
    assert [m.mentor.name for m in accepted.problem.mentorships if m.status == "pending"] == ["New Mentor"]


# Only live records are checked


def test_ended_mentorships_are_left_alone(app, accepted):
    accepted.status = "ended_by_mentor"
    db.session.commit()
    for check in ("first_session_reminders", "first_session_overdue", "inactive_flags", "reassign_inactive"):
        assert run(check, NOW + 30 * DAY) == 0
    assert db.session.query(MonitoringFlag).count() == 0


def test_expired_assignment_frees_mentor_capacity(app, pending, sample_mentor):
    from app.mentors.services import pool_loads

    assert run("expire_assignments", NOW + 72 * HOUR) == 1
    loads, _ = pool_loads()
    assert loads.get(sample_mentor.id, 0) == 0


def test_changed_first_session_windows_apply_immediately(app, accepted):
    set_window("first_session_reminder", 48)
    set_window("first_session_overdue", 72)
    assert run("first_session_reminders", NOW + 48 * HOUR) == 2
    assert run("first_session_overdue", NOW + 72 * HOUR) == 1
