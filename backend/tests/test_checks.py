"""C11's scheduled checks (SCRUM-170): the runner, send_once, the session reminder (US-11) and flask run-checks.

Every test passes the time to the checks, as the scheduler and demos do, so no test depends on the clock.
"""

from datetime import UTC, datetime, timedelta

import pytest

from app.extensions import db, mail
from app.monitoring import checks
from app.monitoring.models import SentReminder
from app.monitoring.reminders import send_once
from app.monitoring.runner import run_checks
from app.notifications.models import Notification
from app.sessions.models import Session as MentoringSession
from app.settings.models import TimingWindow

NOW = datetime(2026, 12, 1, 9, 0, tzinfo=UTC)


def plan(mentorship, starts, *, status="planned", link=None):
    session = MentoringSession(
        mentorship_id=mentorship.id, status=status, planned_at=starts, channel="Google Meet", meeting_link=link
    )
    db.session.add(session)
    db.session.commit()
    return session


def reminders_run(now):
    [outcome] = run_checks(now=now, only=["session_reminders"])
    assert outcome.ok, outcome.error
    return outcome.count


# The session reminder (US-11)


def test_both_participants_are_reminded_once(app, sample_mentorship):
    plan(sample_mentorship, NOW + timedelta(hours=20), link="https://meet.google.com/abc-defg-hij")
    student_user = sample_mentorship.problem.student.user
    mentor_user = sample_mentorship.mentor.user

    with mail.record_messages() as outbox:
        assert reminders_run(NOW) == 2
    assert sorted(message.recipients[0] for message in outbox) == sorted([student_user.email, mentor_user.email])
    to_student = next(message for message in outbox if message.recipients == [student_user.email])
    assert to_student.subject == "Mentoring session with Sample Mentor on 02 Dec 2026 at 05:00"
    assert "on Google Meet. Meeting link: https://meet.google.com/abc-defg-hij" in to_student.body
    links = {notice.recipient_user_id: notice.link for notice in db.session.query(Notification)}
    assert links == {
        student_user.id: "/student/mentorship",
        mentor_user.id: f"/mentor/mentorships/{sample_mentorship.id}",
    }

    with mail.record_messages() as outbox:
        assert reminders_run(NOW) == 0
        assert reminders_run(NOW + timedelta(hours=5)) == 0
    assert outbox == []
    assert db.session.query(SentReminder).count() == 2


@pytest.mark.parametrize(
    ("starts_in", "reminded"),
    [
        (timedelta(hours=-1), False),  # already started
        (timedelta(0), False),
        (timedelta(minutes=1), True),
        (timedelta(hours=24), True),  # exactly 24 hours ahead
        (timedelta(hours=24, minutes=1), False),  # not yet: a later run will remind it
        (timedelta(days=3), False),
    ],
    ids=["past", "starting-now", "in-a-minute", "in-24-hours", "just-over-24-hours", "in-3-days"],
)
def test_only_sessions_in_the_next_24_hours_are_reminded(app, sample_mentorship, starts_in, reminded):
    plan(sample_mentorship, NOW + starts_in)
    assert reminders_run(NOW) == (2 if reminded else 0)


def test_a_later_run_reminds_a_session_once_it_is_24_hours_away(app, sample_mentorship):
    plan(sample_mentorship, NOW + timedelta(hours=30))
    assert reminders_run(NOW) == 0
    assert reminders_run(NOW + timedelta(hours=6)) == 2


@pytest.mark.parametrize("status", ["cancelled", "held"])
def test_cancelled_and_held_sessions_are_not_reminded(app, sample_mentorship, status):
    plan(sample_mentorship, NOW + timedelta(hours=3), status=status)
    assert reminders_run(NOW) == 0


def test_sessions_of_an_ended_mentorship_are_not_reminded(app, sample_mentorship):
    plan(sample_mentorship, NOW + timedelta(hours=3))
    sample_mentorship.status = "ended_by_mentor"
    db.session.commit()
    assert reminders_run(NOW) == 0


def test_a_moved_session_is_reminded_again_for_its_new_time(app, sample_mentorship):
    session = plan(sample_mentorship, NOW + timedelta(hours=10))
    assert reminders_run(NOW) == 2
    session.planned_at = NOW + timedelta(hours=12)
    db.session.commit()
    assert reminders_run(NOW) == 2
    assert reminders_run(NOW) == 0


def test_iic_can_change_how_early_the_reminder_goes(app, sample_mentorship):
    plan(sample_mentorship, NOW + timedelta(hours=40))
    assert reminders_run(NOW) == 0

    window = db.session.query(TimingWindow).filter_by(rule_name="session_reminder").one()
    window.hours = 48
    db.session.commit()
    assert reminders_run(NOW) == 2


# send_once


def test_send_once_sends_each_reminder_once_per_occurrence(app, student_user):
    def send(occurrence):
        sent = send_once(
            "test_reminder",
            7,
            student_user,
            "session_reminder",
            now=NOW,
            occurrence=occurrence,
            name="Asha",
            other_name="Rahul",
            date="02 Dec 2026",
            time="18:00",
            channel="Phone",
            meeting_link="",
        )
        db.session.commit()
        return sent

    with mail.record_messages() as outbox:
        assert send(1) is True
        assert send(1) is False
        assert send(2) is True
    assert len(outbox) == 2
    [first, _] = db.session.query(SentReminder).order_by(SentReminder.id).all()
    assert (first.kind, first.subject_id, first.occurrence, first.recipient_user_id) == (
        "test_reminder",
        7,
        1,
        student_user.id,
    )
    assert first.notification.subject == "Mentoring session with Rahul on 02 Dec 2026 at 18:00"


# The runner


def test_each_check_gets_the_given_time_and_naive_times_are_utc(app, monkeypatch):
    seen = []
    monkeypatch.setattr(
        checks, "CHECKS", {"first": lambda now: seen.append(now) or 3, "second": lambda now: seen.append(now) or 0}
    )

    outcomes = run_checks(now=datetime(2026, 12, 5, 9, 30))
    assert [(o.check, o.count, o.ok) for o in outcomes] == [("first", 3, True), ("second", 0, True)]
    assert seen == [datetime(2026, 12, 5, 9, 30, tzinfo=UTC)] * 2


def test_a_failing_check_is_rolled_back_and_the_others_still_run(app, monkeypatch, student_user):
    def broken(now):
        send_once("broken", 1, student_user, "assignment_notice", now=now, mentor_name="Rahul")
        raise RuntimeError("the database went away")

    def fine(now):
        return int(send_once("fine", 1, student_user, "assignment_notice", now=now, mentor_name="Rahul"))

    monkeypatch.setattr(checks, "CHECKS", {"broken": broken, "fine": fine})
    with mail.record_messages() as outbox:
        outcomes = run_checks(now=NOW)

    assert [(o.check, o.count, o.error) for o in outcomes] == [
        ("broken", 0, "RuntimeError: the database went away"),
        ("fine", 1, None),
    ]
    assert [r.kind for r in db.session.query(SentReminder)] == ["fine"]
    assert len(outbox) == 1  # the broken check's email was never sent


def test_run_checks_refuses_an_unknown_check(app):
    with pytest.raises(ValueError, match="No check named nope"):
        run_checks(only=["nope"])


# flask run-checks


def test_the_command_runs_the_checks_as_of_the_given_time(app, sample_mentorship):
    sample_mentorship.answered_at = NOW - timedelta(days=1)  # accepted the day before: no escalation is due
    plan(sample_mentorship, datetime(2026, 12, 2, 8, 0, tzinfo=UTC))
    runner = app.test_cli_runner()

    result = runner.invoke(args=["run-checks", "--now", "2026-12-01 09:00"])
    assert result.exit_code == 0, result.output
    assert result.output.splitlines() == [
        f"{name}: {2 if name == 'session_reminders' else 0}" for name in checks.CHECKS
    ]

    again = runner.invoke(args=["run-checks", "--now", "2026-12-01T10:00", "--only", "session_reminders"])
    assert (again.exit_code, again.output) == (0, "session_reminders: 0\n")


def test_the_command_fails_when_a_check_fails(app, monkeypatch):
    def broken(now):
        raise RuntimeError("boom")

    monkeypatch.setattr(checks, "CHECKS", {"broken": broken, "fine": lambda now: 0})
    result = app.test_cli_runner().invoke(args=["run-checks"])
    assert result.exit_code == 1
    assert "broken: FAILED (RuntimeError: boom)" in result.output
    assert "fine: 0" in result.output
    assert "1 check(s) failed: broken" in result.output


@pytest.mark.parametrize("args", [["--only", "nope"], ["--now", "tomorrow"]])
def test_the_command_refuses_bad_options(app, args):
    result = app.test_cli_runner().invoke(args=["run-checks", *args])
    assert result.exit_code == 2


# Progress feedback checkpoint reminders and overdue flags (US-12, SCRUM-136)


def test_mentor_receives_one_checkpoint_reminder_after_two_weeks(app, sample_mentorship, mentor_user):
    from app.feedback.models import Feedback

    sample_mentorship.answered_at = NOW
    db.session.commit()

    def run_fb(at):
        [outcome] = run_checks(now=at, only=["feedback_reminders"])
        assert outcome.ok, outcome.error
        return outcome.count

    assert run_fb(NOW + timedelta(days=13)) == 0
    with mail.record_messages() as outbox:
        assert run_fb(NOW + timedelta(days=14)) == 1
        assert run_fb(NOW + timedelta(days=15)) == 0
    assert len(outbox) == 1
    assert outbox[0].recipients == [mentor_user.email]

    # Once mentor submits feedback, the next checkpoint is due 14 days after that submission.
    submitted = NOW + timedelta(days=15)
    db.session.add(
        Feedback(
            mentorship_id=sample_mentorship.id,
            author_user_id=mentor_user.id,
            progress_status="some_progress",
            submitted_at=submitted,
            checkpoint_number=1,
        )
    )
    db.session.commit()
    assert run_fb(submitted + timedelta(days=13)) == 0
    assert run_fb(submitted + timedelta(days=14)) == 1
    assert run_fb(submitted + timedelta(days=16)) == 0


def test_feedback_overdue_flag_raised_after_7_days_and_honours_windows(app, sample_mentorship):
    sample_mentorship.answered_at = NOW
    db.session.commit()

    def run_overdue(at):
        [outcome] = run_checks(now=at, only=["feedback_overdue"])
        assert outcome.ok, outcome.error
        return outcome.count

    assert run_overdue(NOW + timedelta(days=20)) == 0
    assert run_overdue(NOW + timedelta(days=21)) == 1
    assert run_overdue(NOW + timedelta(days=22)) == 0  # already raised

    # Raising the checkpoint window resolves it until overdue again
    db.session.query(TimingWindow).filter_by(rule_name="feedback_checkpoint").one().hours = 30 * 24
    db.session.commit()
    assert run_overdue(NOW + timedelta(days=23)) == 0
    from app.monitoring.flags import FEEDBACK_OVERDUE, active_flag

    db.session.refresh(sample_mentorship)
    assert active_flag(sample_mentorship, FEEDBACK_OVERDUE) is None
