"""SCRUM-05/06: the student's mentorship, goal and next steps (C7)."""

import json
from datetime import UTC, datetime, timedelta

import pytest

from app.audit.models import AuditLog
from app.auth.models import IIC, LEADERSHIP, MENTOR, STUDENT
from app.extensions import db
from app.mentorships.models import Mentorship

MY_MENTORSHIP = "/api/mentorships/me"


# ---------- Read ----------


def test_a_student_without_a_mentor_gets_null(student_client, sample_student):
    response = student_client.get(MY_MENTORSHIP)
    assert response.status_code == 200
    assert response.get_json() == {"mentorship": None}


def test_the_student_sees_the_mentor_goal_and_legacy_steps(student_client, sample_mentorship):
    response = student_client.get(MY_MENTORSHIP)
    assert response.status_code == 200
    body = response.get_json()["mentorship"]
    assert body["id"] == sample_mentorship.id
    assert body["status"] == "active"
    assert body["goal"] == sample_mentorship.goal
    assert body["steps"] == [
        {"id": "step-1", "text": "Train baseline model,", "status": "open", "done": False, "completed_at": None},
        {"id": "step-2", "text": "Review code on Google Meet.", "status": "open", "done": False, "completed_at": None},
    ]
    assert body["reached_out_at"] is not None
    assert body["case_open"] is False
    assert body["topics"] == []
    assert len(body["checkpoint_due"]) == 10  # a date, YYYY-MM-DD
    assert body["mentor"] == {
        "name": "Sample Mentor",
        "headline": "AI Systems Ltd",
        "contact": sample_mentorship.mentor.user.email,
        "channel": "Google Meet",
        "availability": "Saturday 10:00–11:30",
        "time_zone": "Asia/Kolkata",
        "expertise": [],
        "experience": ["Industry engineer with 5+ years of production ML experience."],
    }
    assert body["sessions"] == []


def test_an_ended_mentorship_is_not_the_current_one(student_client, sample_mentorship):
    sample_mentorship.status = "ended_by_iic"
    db.session.commit()
    assert student_client.get(MY_MENTORSHIP).get_json() == {"mentorship": None}


def test_changing_a_step_stores_the_list_as_json(student_client, sample_mentorship):
    student_client.post(f"/api/mentorships/{sample_mentorship.id}/steps", json={"text": "Book a code review"})
    stored = json.loads(db.session.get(Mentorship, sample_mentorship.id).next_steps)
    assert [step["text"] for step in stored] == [
        "Train baseline model,",
        "Review code on Google Meet.",
        "Book a code review",
    ]


def test_only_a_student_has_a_mentorship_page(mentor_client):
    assert mentor_client.get(MY_MENTORSHIP).status_code == 403


# ---------- Goal ----------


def test_either_participant_can_rewrite_the_goal(student_client, sample_mentorship):
    response = student_client.put(f"/api/mentorships/{sample_mentorship.id}", json={"goal": "Land a data internship."})
    assert response.status_code == 200
    assert response.get_json()["goal"] == "Land a data internship."


def test_the_mentor_can_rewrite_the_goal(mentor_client, sample_mentorship):
    response = mentor_client.put(f"/api/mentorships/{sample_mentorship.id}", json={"goal": "Ship a benchmark report."})
    assert response.status_code == 200
    assert response.get_json()["goal"] == "Ship a benchmark report."


def test_a_short_goal_is_rejected(student_client, sample_mentorship):
    response = student_client.put(f"/api/mentorships/{sample_mentorship.id}", json={"goal": "short"})
    assert response.status_code == 422
    assert "goal" in response.get_json()["errors"]["json"]


def test_an_outsider_cannot_change_the_goal(client, sample_mentorship, login_as):
    response = client.put(
        f"/api/mentorships/{sample_mentorship.id}",
        json={"goal": "A goal the outsider should not set."},
        headers=login_as("student"),
    )
    assert response.status_code == 403


# ---------- Reaching out ----------


def test_reaching_out_records_the_first_contact_once(student_client, sample_mentorship):
    sample_mentorship.reached_out_at = None
    db.session.commit()
    assert student_client.post(f"/api/mentorships/{sample_mentorship.id}/reached-out").status_code == 204
    db.session.refresh(sample_mentorship)
    first = sample_mentorship.reached_out_at
    assert first is not None
    assert student_client.post(f"/api/mentorships/{sample_mentorship.id}/reached-out").status_code == 204
    db.session.refresh(sample_mentorship)
    assert sample_mentorship.reached_out_at == first


# ---------- Next steps ----------


def test_a_participant_adds_a_step(student_client, sample_mentorship):
    url = f"/api/mentorships/{sample_mentorship.id}/steps"
    response = student_client.post(url, json={"text": "Book a code review"})
    assert response.status_code == 201
    steps = response.get_json()
    assert steps[-1]["text"] == "Book a code review"
    assert steps[-1]["status"] == "open"
    assert steps[-1]["done"] is False
    assert steps[-1]["completed_at"] is None
    assert len(steps) == 3


def test_a_step_can_be_toggled_done_and_back(student_client, sample_mentorship):
    step_id = student_client.get(MY_MENTORSHIP).get_json()["mentorship"]["steps"][0]["id"]
    toggled = student_client.post(f"/api/mentorships/{sample_mentorship.id}/steps/{step_id}/toggle")
    assert toggled.status_code == 200
    assert toggled.get_json()[0]["status"] == "done"
    assert toggled.get_json()[0]["done"] is True
    assert toggled.get_json()[0]["completed_at"] is not None

    reloaded = student_client.get(MY_MENTORSHIP).get_json()["mentorship"]["steps"][0]
    assert reloaded["status"] == "done"
    assert reloaded["completed_at"] is not None

    again = student_client.post(f"/api/mentorships/{sample_mentorship.id}/steps/{step_id}/toggle")
    assert again.get_json()[0]["status"] == "open"
    assert again.get_json()[0]["done"] is False
    assert again.get_json()[0]["completed_at"] is None


def test_participants_and_iic_can_read_goal_and_steps_while_outsiders_are_refused(
    client, student_client, mentor_client, iic_client, leadership_client, sample_mentorship, login_as
):
    url = f"/api/mentorships/{sample_mentorship.id}"
    steps_url = f"{url}/steps"

    # Student, mentor and IIC can read goal and steps
    for authed in (student_client, mentor_client, iic_client):
        res = authed.get(url)
        assert res.status_code == 200
        assert res.get_json()["goal"] == sample_mentorship.goal
        steps_res = authed.get(steps_url)
        assert steps_res.status_code == 200
        assert len(steps_res.get_json()) == 2

    # Another student, another mentor, and leadership are refused
    assert client.get(url, headers=login_as("student")).status_code == 403
    assert client.get(steps_url, headers=login_as("student")).status_code == 403
    assert client.get(url, headers=login_as("mentor")).status_code == 403
    assert client.get(steps_url, headers=login_as("mentor")).status_code == 403
    assert leadership_client.get(url).status_code == 403
    assert leadership_client.get(steps_url).status_code == 403

    # IIC cannot write goals or steps
    assert iic_client.put(url, json={"goal": "IIC should not edit this goal."}).status_code == 403
    assert iic_client.post(steps_url, json={"text": "IIC step"}).status_code == 403


def test_a_step_can_be_deleted(student_client, mentor_client, sample_mentorship):
    step_id = student_client.get(MY_MENTORSHIP).get_json()["mentorship"]["steps"][1]["id"]
    response = mentor_client.delete(f"/api/mentorships/{sample_mentorship.id}/steps/{step_id}")
    assert response.status_code == 200
    assert [step["id"] for step in response.get_json()] == ["step-1"]


def test_an_unknown_step_gets_404(student_client, sample_mentorship):
    url = f"/api/mentorships/{sample_mentorship.id}/steps/not-a-step"
    assert student_client.post(f"{url}/toggle").status_code == 404
    assert student_client.delete(url).status_code == 404


def test_a_new_step_needs_text(student_client, sample_mentorship):
    response = student_client.post(f"/api/mentorships/{sample_mentorship.id}/steps", json={"text": ""})
    assert response.status_code == 422
    assert "text" in response.get_json()["errors"]["json"]


# ---------- SCRUM-126: goal and next steps (US-06) ----------


def mentorship_url(mentorship, tail=""):
    return f"/api/mentorships/{mentorship.id}{tail}"


def completed_at(step):
    moment = datetime.fromisoformat(step["completed_at"])
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


def test_a_goal_set_by_either_participant_is_seen_by_the_other_and_by_iic(
    student_client, mentor_client, iic_client, sample_mentorship
):
    url = mentorship_url(sample_mentorship)
    goal = "Land a data engineering internship."

    assert student_client.put(url, json={"goal": goal}).status_code == 200
    for viewer in (student_client, mentor_client, iic_client):
        assert viewer.get(url).get_json()["goal"] == goal
    assert mentor_client.get(f"/api/mentors/mentorships/{sample_mentorship.id}").get_json()["goal"] == goal

    assert mentor_client.put(url, json={"goal": "Ship a benchmark report."}).status_code == 200
    assert student_client.get(MY_MENTORSHIP).get_json()["mentorship"]["goal"] == "Ship a benchmark report."
    assert iic_client.get(url).get_json()["goal"] == "Ship a benchmark report."


def test_the_goal_is_saved_without_surrounding_spaces(student_client, sample_mentorship):
    response = student_client.put(mentorship_url(sample_mentorship), json={"goal": "   Land a data internship.   "})
    assert response.get_json()["goal"] == "Land a data internship."
    db.session.refresh(sample_mentorship)
    assert sample_mentorship.goal == "Land a data internship."


@pytest.mark.parametrize(
    ("goal", "accepted"),
    [("x" * 9, False), ("x" * 10, True), ("x" * 300, True), ("x" * 301, False)],
)
def test_the_goal_needs_10_to_300_characters(student_client, sample_mentorship, goal, accepted):
    original = sample_mentorship.goal
    response = student_client.put(mentorship_url(sample_mentorship), json={"goal": goal})
    db.session.refresh(sample_mentorship)
    if accepted:
        assert response.status_code == 200
        assert sample_mentorship.goal == goal
    else:
        assert response.status_code == 422
        assert "goal" in response.get_json()["errors"]["json"]
        assert sample_mentorship.goal == original


def test_the_goal_is_required(student_client, sample_mentorship):
    response = student_client.put(mentorship_url(sample_mentorship), json={})
    assert response.status_code == 422
    assert "goal" in response.get_json()["errors"]["json"]


@pytest.mark.parametrize(("text", "accepted"), [("x" * 200, True), ("x" * 201, False)])
def test_a_step_needs_1_to_200_characters(student_client, sample_mentorship, text, accepted):
    response = student_client.post(mentorship_url(sample_mentorship, "/steps"), json={"text": text})
    assert response.status_code == (201 if accepted else 422)
    if not accepted:
        assert "text" in response.get_json()["errors"]["json"]


def test_a_step_gets_a_completion_date_when_done_and_loses_it_when_reopened(student_client, sample_mentorship):
    steps_url = mentorship_url(sample_mentorship, "/steps")
    added = student_client.post(steps_url, json={"text": "Book a code review"}).get_json()[-1]
    assert (added["status"], added["done"], added["completed_at"]) == ("open", False, None)

    before = datetime.now(UTC)
    done = student_client.post(f"{steps_url}/{added['id']}/toggle").get_json()[-1]
    assert done["id"] == added["id"]
    assert (done["status"], done["done"]) == ("done", True)
    assert before - timedelta(seconds=5) <= completed_at(done) <= datetime.now(UTC) + timedelta(seconds=5)

    stored = {step["id"]: step for step in json.loads(db.session.get(Mentorship, sample_mentorship.id).next_steps)}
    assert stored[added["id"]]["status"] == "done"
    assert stored[added["id"]]["completed_at"] is not None

    reopened = student_client.post(f"{steps_url}/{added['id']}/toggle").get_json()[-1]
    assert (reopened["status"], reopened["done"], reopened["completed_at"]) == ("open", False, None)
    stored = {step["id"]: step for step in json.loads(db.session.get(Mentorship, sample_mentorship.id).next_steps)}
    assert stored[added["id"]]["status"] == "open"
    assert stored[added["id"]]["completed_at"] is None


def test_step_status_and_completion_date_are_seen_by_the_mentor_and_iic(
    student_client, mentor_client, iic_client, sample_mentorship
):
    steps_url = mentorship_url(sample_mentorship, "/steps")
    assert student_client.post(f"{steps_url}/step-1/toggle").status_code == 200

    for viewer in (student_client, mentor_client, iic_client):
        steps = viewer.get(steps_url).get_json()
        assert [step["status"] for step in steps] == ["done", "open"]
        assert steps[0]["completed_at"] is not None
        assert steps[1]["completed_at"] is None
        assert all(step["done"] == (step["status"] == "done") for step in steps)
        assert {step["status"] for step in steps} <= {"open", "done"}


def test_a_step_the_mentor_completes_is_seen_done_by_the_student(student_client, mentor_client, sample_mentorship):
    steps_url = mentorship_url(sample_mentorship, "/steps")
    assert mentor_client.post(f"{steps_url}/step-2/toggle").status_code == 200

    steps = student_client.get(MY_MENTORSHIP).get_json()["mentorship"]["steps"]
    assert [step["status"] for step in steps] == ["open", "done"]
    assert steps[1]["completed_at"] is not None


def test_the_mentor_can_add_a_step_the_student_then_sees(student_client, mentor_client, sample_mentorship):
    steps_url = mentorship_url(sample_mentorship, "/steps")
    response = mentor_client.post(steps_url, json={"text": "Read the YOLO paper"})
    assert response.status_code == 201
    seen = student_client.get(steps_url).get_json()
    assert seen[-1]["text"] == "Read the YOLO paper"
    assert (seen[-1]["status"], seen[-1]["completed_at"]) == ("open", None)


def test_next_steps_added_after_a_logged_meeting_have_a_status_and_a_date(
    student_client, mentor_client, sample_mentorship
):
    meeting_day = (datetime.now(UTC) - timedelta(days=1)).date().isoformat()
    logged = mentor_client.post(
        "/api/sessions",
        json={
            "mentorship_id": sample_mentorship.id,
            "status": "held",
            "date": meeting_day,
            "duration": 45,
            "topic": "Project code review",
        },
    )
    assert logged.status_code == 201

    steps_url = mentorship_url(sample_mentorship, "/steps")
    added = student_client.post(steps_url, json={"text": "Rework the baseline after the review"})
    assert added.status_code == 201
    new_step = added.get_json()[-1]
    assert (new_step["status"], new_step["completed_at"]) == ("open", None)

    done = mentor_client.post(f"{steps_url}/{new_step['id']}/toggle").get_json()[-1]
    assert done["status"] == "done"
    assert done["completed_at"] is not None

    mentorship = student_client.get(MY_MENTORSHIP).get_json()["mentorship"]
    assert mentorship["logged_sessions"] == 1
    assert mentorship["steps"][-1]["status"] == "done"


@pytest.mark.parametrize("role", [STUDENT, MENTOR, LEADERSHIP, IIC])
def test_non_participants_cannot_change_the_goal_or_the_steps(client, login_as, sample_mentorship, role):
    headers = login_as(role)
    base = mentorship_url(sample_mentorship)
    goal, next_steps = sample_mentorship.goal, sample_mentorship.next_steps

    assert client.put(base, json={"goal": "A goal the outsider should not set."}, headers=headers).status_code == 403
    assert client.post(f"{base}/steps", json={"text": "Outsider step"}, headers=headers).status_code == 403
    assert client.post(f"{base}/steps/step-1/toggle", headers=headers).status_code == 403
    assert client.delete(f"{base}/steps/step-1", headers=headers).status_code == 403

    db.session.refresh(sample_mentorship)
    assert (sample_mentorship.goal, sample_mentorship.next_steps) == (goal, next_steps)


def test_the_student_and_mentor_of_another_mentorship_are_refused(
    client, login_as, sample_mentorship, other_mentorship
):
    base = mentorship_url(sample_mentorship)
    goal, next_steps = sample_mentorship.goal, sample_mentorship.next_steps

    for outsider in (other_mentorship.problem.student.user, other_mentorship.mentor.user):
        headers = login_as(user=outsider)
        assert client.get(base, headers=headers).status_code == 403
        assert client.get(f"{base}/steps", headers=headers).status_code == 403
        outsider_goal = {"goal": "A goal the outsider should not set."}
        assert client.put(base, json=outsider_goal, headers=headers).status_code == 403
        assert client.post(f"{base}/steps", json={"text": "Outsider step"}, headers=headers).status_code == 403
        assert client.post(f"{base}/steps/step-1/toggle", headers=headers).status_code == 403
        assert client.delete(f"{base}/steps/step-1", headers=headers).status_code == 403

    db.session.refresh(sample_mentorship)
    assert (sample_mentorship.goal, sample_mentorship.next_steps) == (goal, next_steps)


def test_goal_and_steps_need_a_login(client, sample_mentorship):
    base = mentorship_url(sample_mentorship)
    assert client.get(base).status_code == 401
    assert client.get(f"{base}/steps").status_code == 401
    assert client.put(base, json={"goal": "A goal without a login."}).status_code == 401
    assert client.post(f"{base}/steps", json={"text": "No login"}).status_code == 401
    assert client.post(f"{base}/steps/step-1/toggle").status_code == 401
    assert client.delete(f"{base}/steps/step-1").status_code == 401


def test_an_unknown_mentorship_gets_404(student_client, mentor_client, iic_client, sample_mentorship):
    for viewer in (student_client, mentor_client, iic_client):
        assert viewer.get("/api/mentorships/9999").status_code == 404
        assert viewer.get("/api/mentorships/9999/steps").status_code == 404
    for writer in (student_client, mentor_client):
        assert writer.put("/api/mentorships/9999", json={"goal": "A goal for nothing."}).status_code == 404
        assert writer.post("/api/mentorships/9999/steps", json={"text": "A step"}).status_code == 404
        assert writer.post("/api/mentorships/9999/steps/step-1/toggle").status_code == 404
        assert writer.delete("/api/mentorships/9999/steps/step-1").status_code == 404


def test_goal_and_step_changes_are_logged(student_client, mentor_client, sample_mentorship):
    base = mentorship_url(sample_mentorship)
    student_client.put(base, json={"goal": "Land a data engineering internship."})
    step_id = student_client.post(f"{base}/steps", json={"text": "Book a code review"}).get_json()[-1]["id"]
    mentor_client.post(f"{base}/steps/{step_id}/toggle")
    mentor_client.delete(f"{base}/steps/{step_id}")

    entries = db.session.query(AuditLog).filter_by(entity_type="mentorship", entity_id=sample_mentorship.id).all()
    assert sorted(entry.action for entry in entries) == [
        "add_next_step",
        "delete_next_step",
        "toggle_next_step",
        "update_goal",
    ]
