"""SCRUM-11: planning, logging, editing, confirming and cancelling a session (C9)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.auth.models import IIC, LEADERSHIP, MENTOR, STUDENT
from app.extensions import db
from app.monitoring.runner import run_checks
from app.notifications.models import Notification
from app.sessions.models import Session as MentoringSession

SESSIONS = "/api/sessions"


def _future_date() -> str:
    return (datetime.now(UTC) + timedelta(days=2)).date().isoformat()


def _past_date() -> str:
    return (datetime.now(UTC) - timedelta(days=1)).date().isoformat()


def planned(mentorship_id, **overrides):
    return {
        "mentorship_id": mentorship_id,
        "status": "planned",
        "date": _future_date(),
        "time": "18:00",
        "channel": "Google Meet",
        "link": "https://meet.google.com/abc-defg-hij",
        **overrides,
    }


def held(mentorship_id, **overrides):
    return {
        "mentorship_id": mentorship_id,
        "status": "held",
        "date": _past_date(),
        "duration": 45,
        "topic": "Project code review",
        **overrides,
    }


def test_a_student_plans_a_session(student_client, sample_mentorship):
    response = student_client.post(SESSIONS, json=planned(sample_mentorship.id))
    assert response.status_code == 201
    body = response.get_json()
    assert body["date"] == _future_date()
    assert body["time"] == "18:00"
    assert body["status"] == "planned"
    assert body["link"] == "https://meet.google.com/abc-defg-hij"
    assert body["duration"] is None
    assert body["topic"] is None
    assert body["confirmed"] is False
    assert body["logged_by"] == "student"


def test_a_mentor_logs_a_held_session_without_a_time(mentor_client, sample_mentorship):
    response = mentor_client.post(SESSIONS, json=held(sample_mentorship.id))
    assert response.status_code == 201
    body = response.get_json()
    assert body["status"] == "held"
    assert body["duration"] == 45
    assert body["topic"] == "Project code review"
    assert body["time"] is None
    assert body["link"] is None
    assert body["logged_by"] == "mentor"


def test_a_session_needs_a_mentorship(student_client):
    response = student_client.post(SESSIONS, json={"status": "planned", "date": "2026-12-01"})
    assert response.status_code == 422
    assert response.get_json()["message"] == "mentorship_id is required."


def test_a_session_for_an_unknown_mentorship_gets_404(student_client):
    assert student_client.post(SESSIONS, json=planned(9999)).status_code == 404


def test_an_outsider_cannot_add_a_session(client, sample_mentorship, login_as):
    response = client.post(SESSIONS, json=planned(sample_mentorship.id), headers=login_as("mentor"))
    assert response.status_code == 403


def test_a_session_validates_its_fields(student_client, sample_mentorship):
    response = student_client.post(SESSIONS, json={"mentorship_id": sample_mentorship.id, "status": "done", "date": ""})
    assert response.status_code == 422
    assert set(response.get_json()["errors"]["json"]) >= {"status", "date"}


def test_editing_a_session_clears_the_confirmation(student_client, mentor_client, sample_mentorship):
    session = mentor_client.post(SESSIONS, json=held(sample_mentorship.id)).get_json()
    student_client.post(f"{SESSIONS}/{session['id']}/confirm")
    response = student_client.put(
        f"{SESSIONS}/{session['id']}",
        json=held(sample_mentorship.id, duration=60, topic="Longer review"),
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["duration"] == 60
    assert body["topic"] == "Longer review"
    assert body["confirmed"] is False
    assert body["logged_by"] == "student"


def test_the_other_participant_confirms_a_held_session(student_client, mentor_client, sample_mentorship):
    session = student_client.post(SESSIONS, json=held(sample_mentorship.id)).get_json()
    response = mentor_client.post(f"{SESSIONS}/{session['id']}/confirm")
    assert response.status_code == 200
    assert response.get_json()["confirmed"] is True


def test_confirming_your_own_log_or_twice_gets_409(student_client, mentor_client, sample_mentorship):
    session = student_client.post(SESSIONS, json=held(sample_mentorship.id)).get_json()
    own = student_client.post(f"{SESSIONS}/{session['id']}/confirm")
    assert own.status_code == 409
    assert own.get_json()["message"] == "The other participant confirms a session you logged."
    assert mentor_client.post(f"{SESSIONS}/{session['id']}/confirm").status_code == 200
    twice = mentor_client.post(f"{SESSIONS}/{session['id']}/confirm")
    assert twice.status_code == 409
    assert twice.get_json()["message"] == "This session is already confirmed."


def test_a_planned_session_can_be_cancelled(student_client, sample_mentorship):
    session = student_client.post(SESSIONS, json=planned(sample_mentorship.id)).get_json()
    response = student_client.post(f"{SESSIONS}/{session['id']}/cancel")
    assert response.status_code == 200
    assert response.get_json()["status"] == "cancelled"


def test_a_held_session_cannot_be_cancelled(student_client, sample_mentorship):
    session = student_client.post(SESSIONS, json=held(sample_mentorship.id)).get_json()
    response = student_client.post(f"{SESSIONS}/{session['id']}/cancel")
    assert response.status_code == 409
    assert response.get_json()["message"] == "Only a planned session can be cancelled."


def test_an_unknown_session_gets_404(student_client):
    assert student_client.post(f"{SESSIONS}/9999/confirm").status_code == 404
    assert student_client.post(f"{SESSIONS}/9999/cancel").status_code == 404


def test_a_planned_session_must_be_in_the_future(student_client, sample_mentorship):
    response = student_client.post(SESSIONS, json=planned(sample_mentorship.id, date=_past_date(), time="18:00"))
    assert response.status_code == 422
    assert "date" in response.get_json()["errors"]["json"]


def test_a_held_session_cannot_be_in_the_future(student_client, sample_mentorship):
    response = student_client.post(SESSIONS, json=held(sample_mentorship.id, date=_future_date()))
    assert response.status_code == 422
    assert "date" in response.get_json()["errors"]["json"]


def test_held_session_duration_must_be_5_to_240_minutes(student_client, sample_mentorship):
    too_short = student_client.post(SESSIONS, json=held(sample_mentorship.id, duration=4))
    assert too_short.status_code == 422
    assert "duration" in too_short.get_json()["errors"]["json"]

    too_long = student_client.post(SESSIONS, json=held(sample_mentorship.id, duration=241))
    assert too_long.status_code == 422
    assert "duration" in too_long.get_json()["errors"]["json"]

    assert student_client.post(SESSIONS, json=held(sample_mentorship.id, duration=5)).status_code == 201
    assert student_client.post(SESSIONS, json=held(sample_mentorship.id, duration=240)).status_code == 201


def test_timezone_offset_is_converted_to_utc(student_client, sample_mentorship):
    target_day = _future_date()
    via_scheduled = student_client.post(
        SESSIONS,
        json={
            "mentorship_id": sample_mentorship.id,
            "status": "planned",
            "scheduled_at": f"{target_day}T18:00:00+05:30",
            "channel": "Google Meet",
        },
    )
    assert via_scheduled.status_code == 201
    assert via_scheduled.get_json()["time"] == "12:30"

    via_time = student_client.post(
        SESSIONS,
        json=planned(sample_mentorship.id, date=target_day, time="18:00:00+05:30"),
    )
    assert via_time.status_code == 201
    assert via_time.get_json()["time"] == "12:30"


def test_the_web_apps_utc_timestamp_is_accepted(student_client, sample_mentorship):
    # SCRUM-134: the web app sends a planned session as new Date("<date>T18:00").toISOString(), which in
    # India is 12:30 UTC, written with a Z and milliseconds.
    target_day = _future_date()
    sent = f"{target_day}T12:30:00.000Z"
    response = student_client.post(
        SESSIONS, json={"mentorship_id": sample_mentorship.id, "status": "planned", "scheduled_at": sent}
    )
    assert response.status_code == 201
    body = response.get_json()
    assert (body["date"], body["time"]) == (target_day, "12:30")
    assert body["planned_at"].startswith(f"{target_day}T12:30:00")


def test_a_held_session_logged_as_today_in_india_before_0530_is_accepted(
    student_client, sample_mentorship, monkeypatch
):
    # At 20:30 UTC on 10 Dec it is 02:00 IST on 11 Dec; local midnight 11 Dec IST is 18:30 UTC on 10 Dec.
    fake_now = datetime(2026, 12, 10, 20, 30, tzinfo=UTC)
    monkeypatch.setattr("app.sessions.services.utcnow", lambda: fake_now)

    response = student_client.post(
        SESSIONS,
        json={
            "mentorship_id": sample_mentorship.id,
            "status": "held",
            "scheduled_at": "2026-12-11T00:00:00+05:30",
            "duration": 30,
        },
    )
    assert response.status_code == 201
    assert response.get_json()["held_at"].startswith("2026-12-10T18:30:00")

    future = student_client.post(
        SESSIONS,
        json={"mentorship_id": sample_mentorship.id, "status": "held", "date": "2026-12-11", "duration": 30},
    )
    assert future.status_code == 422


def test_logging_a_recent_held_session_clears_inactive_and_overdue_flags_immediately(
    student_client, mentor_client, iic_client, sample_mentorship
):
    from app.monitoring import flags

    now = datetime.now(UTC)
    flags.raise_flag(sample_mentorship, flags.FIRST_SESSION_OVERDUE, now=now, rule="first_session_overdue")
    flags.raise_flag(sample_mentorship, flags.INACTIVE, now=now, rule="session_inactive")
    db.session.commit()
    assert set(iic_client.get("/api/monitoring").get_json()["rows"][0]["flags"]) == {
        "first_session_overdue",
        "inactive",
    }

    # Backdating beyond the 14-day window resolves first_session_overdue but leaves inactive open.
    old_day = (now - timedelta(days=20)).date().isoformat()
    assert student_client.post(SESSIONS, json=held(sample_mentorship.id, date=old_day)).status_code == 201
    assert iic_client.get("/api/monitoring").get_json()["rows"][0]["flags"] == ["inactive"]

    # Logging a recent held session clears the Inactive flag immediately without waiting for run_checks.
    assert mentor_client.post(SESSIONS, json=held(sample_mentorship.id)).status_code == 201
    assert iic_client.get("/api/monitoring").get_json()["rows"][0]["flags"] == []


def test_marking_a_planned_session_held_clears_inactive_flag_immediately(student_client, iic_client, sample_mentorship):
    from app.monitoring import flags

    planned_session = student_client.post(SESSIONS, json=planned(sample_mentorship.id)).get_json()
    flags.raise_flag(sample_mentorship, flags.INACTIVE, now=datetime.now(UTC), rule="session_inactive")
    db.session.commit()
    assert iic_client.get("/api/monitoring").get_json()["rows"][0]["flags"] == ["inactive"]

    marked = student_client.put(f"{SESSIONS}/{planned_session['id']}", json=held(sample_mentorship.id))
    assert marked.status_code == 200
    assert iic_client.get("/api/monitoring").get_json()["rows"][0]["flags"] == []


def test_iic_sees_logged_and_confirmed_counts_excluding_cancelled(
    student_client, mentor_client, iic_client, sample_mentorship
):
    held_one = student_client.post(SESSIONS, json=held(sample_mentorship.id)).get_json()
    mentor_client.post(f"{SESSIONS}/{held_one['id']}/confirm")
    student_client.post(SESSIONS, json=held(sample_mentorship.id))
    planned_one = student_client.post(SESSIONS, json=planned(sample_mentorship.id)).get_json()
    student_client.post(f"{SESSIONS}/{planned_one['id']}/cancel")

    detail = iic_client.get(f"/api/mentorships/{sample_mentorship.id}").get_json()
    assert detail["logged_sessions"] == 2
    assert detail["confirmed_sessions"] == 1

    [row] = iic_client.get("/api/monitoring").get_json()["rows"]
    assert row["logged"] == 2
    assert row["confirmed"] == 1


# ---------- SCRUM-135: date rules, counts, confirmation, reminder, no content (US-11) ----------

DASHBOARD = "/api/mentors/me/dashboard"
CONTENT_FIELDS = ["content", "notes", "summary", "transcript", "conversation", "minutes"]


def _today() -> str:
    return datetime.now(UTC).date().isoformat()


def _reminders(user):
    return (
        db.session.query(Notification)
        .filter(Notification.recipient_user_id == user.id, Notification.template.has(template_key="session_reminder"))
        .count()
    )


# Scheduling


def test_both_participants_and_iic_see_a_scheduled_session(
    student_client, mentor_client, iic_client, sample_mentorship
):
    created = student_client.post(SESSIONS, json=planned(sample_mentorship.id)).get_json()

    for viewer in (student_client, mentor_client, iic_client):
        [seen] = viewer.get(f"/api/mentorships/{sample_mentorship.id}").get_json()["sessions"]
        assert (seen["id"], seen["status"], seen["date"], seen["time"]) == (
            created["id"],
            "planned",
            _future_date(),
            "18:00",
        )
    [mine] = student_client.get("/api/mentorships/me").get_json()["mentorship"]["sessions"]
    assert mine["id"] == created["id"]
    next_session = mentor_client.get(DASHBOARD).get_json()["mentorships"][0]["next_session"]
    assert (next_session["id"], next_session["date"], next_session["time"]) == (created["id"], _future_date(), "18:00")
    assert next_session["planned_at"].startswith(f"{_future_date()}T18:00")  # UTC, for the page's local time


@pytest.mark.parametrize("channel", ["Google Meet", "Phone", "Email", "Other"])
def test_a_session_can_use_each_channel_and_the_link_is_optional(student_client, sample_mentorship, channel):
    response = student_client.post(SESSIONS, json=planned(sample_mentorship.id, channel=channel, link=None))
    assert response.status_code == 201
    body = response.get_json()
    assert body["channel"] == channel
    assert body["link"] is None


def test_the_channel_defaults_to_google_meet(student_client, sample_mentorship):
    payload = planned(sample_mentorship.id)
    del payload["channel"]
    assert student_client.post(SESSIONS, json=payload).get_json()["channel"] == "Google Meet"


@pytest.mark.parametrize("missing", ["time", "date"])
def test_a_planned_session_needs_a_date_and_a_start_time(student_client, sample_mentorship, missing):
    payload = planned(sample_mentorship.id)
    del payload[missing]
    response = student_client.post(SESSIONS, json=payload)
    assert response.status_code == 422
    assert missing in response.get_json()["errors"]["json"]


def test_a_planned_session_stores_no_duration_or_topic(student_client, sample_mentorship):
    body = student_client.post(SESSIONS, json=planned(sample_mentorship.id, duration=30, topic="Ignored")).get_json()
    assert (body["duration"], body["topic"]) == (None, None)


def test_a_held_session_needs_a_duration(student_client, sample_mentorship):
    payload = held(sample_mentorship.id)
    del payload["duration"]
    response = student_client.post(SESSIONS, json=payload)
    assert response.status_code == 422
    assert "duration" in response.get_json()["errors"]["json"]


def test_today_is_in_the_past_for_a_held_session_and_a_planned_one_at_midnight_is_refused(
    student_client, sample_mentorship
):
    assert student_client.post(SESSIONS, json=held(sample_mentorship.id, date=_today())).status_code == 201
    response = student_client.post(SESSIONS, json=planned(sample_mentorship.id, date=_today(), time="00:00"))
    assert response.status_code == 422
    assert "date" in response.get_json()["errors"]["json"]


# Held and cancelled counts


def test_only_held_sessions_count_and_a_past_session_logged_directly_counts_the_same(
    student_client, mentor_client, iic_client, sample_mentorship
):
    mid = sample_mentorship.id

    def logged():
        return iic_client.get(f"/api/mentorships/{mid}").get_json()["logged_sessions"]

    scheduled = student_client.post(SESSIONS, json=planned(mid)).get_json()
    assert logged() == 0  # planned does not count

    # The session has passed: either of us marks it held with a duration and a topic.
    marked = mentor_client.put(f"{SESSIONS}/{scheduled['id']}", json=held(mid, date=_today(), duration=30))
    assert marked.status_code == 200
    assert (marked.get_json()["status"], marked.get_json()["duration"]) == ("held", 30)
    assert logged() == 1

    # Cancelling a planned session does not count.
    cancelled = student_client.post(SESSIONS, json=planned(mid)).get_json()
    assert student_client.post(f"{SESSIONS}/{cancelled['id']}/cancel").status_code == 200
    assert logged() == 1

    # Met without scheduling first: logging a past session directly counts in the same way.
    assert student_client.post(SESSIONS, json=held(mid)).status_code == 201
    assert logged() == 2
    [row] = iic_client.get("/api/monitoring").get_json()["rows"]
    assert row["logged"] == 2


def test_the_mentor_dashboard_counts_held_sessions_this_month(student_client, mentor_client, sample_mentorship):
    mid = sample_mentorship.id
    confirmed = student_client.post(SESSIONS, json=held(mid, date=_today())).get_json()
    student_client.post(SESSIONS, json=held(mid, date=_today()))
    mentor_client.post(f"{SESSIONS}/{confirmed['id']}/confirm")
    student_client.post(SESSIONS, json=planned(mid))
    gone = student_client.post(SESSIONS, json=planned(mid)).get_json()
    student_client.post(f"{SESSIONS}/{gone['id']}/cancel")

    body = mentor_client.get(DASHBOARD).get_json()
    assert body["sessions_this_month"] == 2
    assert body["confirmed"] == 1


def test_a_cancelled_session_stays_in_the_list_but_a_cancelled_one_cannot_be_cancelled_again(
    student_client, sample_mentorship
):
    session = student_client.post(SESSIONS, json=planned(sample_mentorship.id)).get_json()
    assert student_client.post(f"{SESSIONS}/{session['id']}/cancel").status_code == 200
    sessions = student_client.get("/api/mentorships/me").get_json()["mentorship"]["sessions"]
    assert [(item["id"], item["status"]) for item in sessions] == [(session["id"], "cancelled")]

    again = student_client.post(f"{SESSIONS}/{session['id']}/cancel")
    assert again.status_code == 409
    assert again.get_json()["message"] == "Only a planned session can be cancelled."


# Confirmation


def test_the_other_participant_sees_the_session_unconfirmed_and_can_confirm_it(
    student_client, mentor_client, sample_mentorship
):
    logged = student_client.post(SESSIONS, json=held(sample_mentorship.id)).get_json()

    [seen] = mentor_client.get(f"/api/mentorships/{sample_mentorship.id}").get_json()["sessions"]
    assert (seen["id"], seen["status"], seen["confirmed"], seen["logged_by"]) == (
        logged["id"],
        "held",
        False,
        "student",
    )

    assert mentor_client.post(f"{SESSIONS}/{logged['id']}/confirm").status_code == 200
    [after] = student_client.get("/api/mentorships/me").get_json()["mentorship"]["sessions"]
    assert after["confirmed"] is True


@pytest.mark.parametrize("role", [STUDENT, MENTOR, IIC, LEADERSHIP])
def test_only_the_two_participants_can_confirm_edit_or_cancel_a_session(
    client, login_as, student_client, sample_mentorship, role
):
    mid = sample_mentorship.id
    headers = login_as(role)
    logged = student_client.post(SESSIONS, json=held(mid)).get_json()
    upcoming = student_client.post(SESSIONS, json=planned(mid)).get_json()

    assert client.post(f"{SESSIONS}/{logged['id']}/confirm", headers=headers).status_code == 403
    assert client.put(f"{SESSIONS}/{logged['id']}", json=held(mid, duration=90), headers=headers).status_code == 403
    assert client.post(f"{SESSIONS}/{upcoming['id']}/cancel", headers=headers).status_code == 403

    sessions = {s["id"]: s for s in student_client.get("/api/mentorships/me").get_json()["mentorship"]["sessions"]}
    assert (sessions[logged["id"]]["confirmed"], sessions[logged["id"]]["duration"]) == (False, 45)
    assert sessions[upcoming["id"]]["status"] == "planned"


# No conversation content


@pytest.mark.parametrize("field", CONTENT_FIELDS)
def test_the_session_form_has_no_field_for_conversation_content(student_client, sample_mentorship, field):
    mid = sample_mentorship.id
    created = student_client.post(SESSIONS, json=held(mid)).get_json()
    for response in (
        student_client.post(SESSIONS, json=held(mid, **{field: "We talked about my project."})),
        student_client.put(f"{SESSIONS}/{created['id']}", json=held(mid, **{field: "We talked about my project."})),
    ):
        assert response.status_code == 422
        assert field in response.get_json()["errors"]["json"]


def test_a_session_stores_and_returns_no_conversation_content(student_client, sample_mentorship):
    columns = set(MentoringSession.__table__.columns.keys())
    assert columns.isdisjoint(CONTENT_FIELDS)

    body = student_client.post(SESSIONS, json=held(sample_mentorship.id)).get_json()
    assert set(body).isdisjoint(CONTENT_FIELDS)
    assert "private_note" not in body


def test_the_topic_is_a_short_category_not_free_text(student_client, sample_mentorship):
    assert student_client.post(SESSIONS, json=held(sample_mentorship.id, topic="x" * 100)).status_code == 201
    response = student_client.post(SESSIONS, json=held(sample_mentorship.id, topic="x" * 101))
    assert response.status_code == 422
    assert "topic" in response.get_json()["errors"]["json"]


def test_a_private_note_is_never_shown_to_the_other_participant_or_to_iic(
    student_client, mentor_client, iic_client, sample_mentorship, student_user
):
    db.session.add(
        MentoringSession(
            mentorship_id=sample_mentorship.id,
            status="held",
            held_at=datetime.now(UTC) - timedelta(days=1),
            duration_minutes=30,
            logged_by_user_id=student_user.id,
            private_note="SECRET private note",
        )
    )
    db.session.commit()

    mid = sample_mentorship.id
    surfaces = [
        (mentor_client, f"/api/mentorships/{mid}"),
        (mentor_client, f"/api/mentors/mentorships/{mid}"),
        (mentor_client, DASHBOARD),
        (iic_client, f"/api/mentorships/{mid}"),
        (iic_client, "/api/monitoring"),
    ]
    for viewer, path in surfaces:
        response = viewer.get(path)
        assert response.status_code == 200
        text = response.get_data(as_text=True)
        assert "SECRET" not in text
        assert "private_note" not in text


# The reminder, end to end


def test_both_participants_get_one_reminder_for_a_session_scheduled_through_the_api(
    student_client, sample_mentorship, student_user, mentor_user
):
    starts = (datetime.now(UTC) + timedelta(days=3)).replace(microsecond=0)
    created = student_client.post(
        SESSIONS,
        json={
            "mentorship_id": sample_mentorship.id,
            "status": "planned",
            "scheduled_at": starts.isoformat(),
            "channel": "Phone",
        },
    )
    assert created.status_code == 201

    run_checks(now=starts - timedelta(hours=25), only=["session_reminders"])
    assert (_reminders(student_user), _reminders(mentor_user)) == (0, 0)  # more than 24 hours ahead

    run_checks(now=starts - timedelta(hours=23), only=["session_reminders"])
    assert (_reminders(student_user), _reminders(mentor_user)) == (1, 1)

    run_checks(now=starts - timedelta(hours=22), only=["session_reminders"])
    assert (_reminders(student_user), _reminders(mentor_user)) == (1, 1)  # never twice
