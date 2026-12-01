"""SCRUM-04/05: submitting, editing and withdrawing a problem (C5)."""

from datetime import UTC, datetime

from app.extensions import db
from app.problems.models import Problem
from app.settings.models import TopicTag

PROBLEMS = "/api/problems"
STATUS = "/api/problems/me/status"

NEW_PROBLEM = {
    "description": "I want advice on choosing between two Computer Vision electives and planning a portfolio project.",
    "tags": ["Computer vision", "Choosing electives"],
    "desired_outcome": "A shortlist of electives and an outline for a project.",
    "guidance_preferences": ["Written review before we speak"],
}


# ---------- Submit ----------


def test_student_can_submit_a_problem(student_client, sample_student):
    response = student_client.post(PROBLEMS, json=NEW_PROBLEM)
    assert response.status_code == 201
    body = response.get_json()
    assert body["status"] == "submitted"
    assert body["description"] == NEW_PROBLEM["description"]
    assert body["desired_outcome"] == NEW_PROBLEM["desired_outcome"]
    assert body["guidance_preferences"] == NEW_PROBLEM["guidance_preferences"]
    assert body["tags"] == NEW_PROBLEM["tags"]
    assert body["title"].startswith("I want advice on choosing")
    assert body["closed_at"] is None
    assert body["close_reason"] is None
    assert Problem.query.filter_by(student_id=sample_student.id).count() == 1


def test_a_long_description_becomes_a_short_title(student_client, sample_student):
    body = student_client.post(PROBLEMS, json={**NEW_PROBLEM, "description": "x" * 200}).get_json()
    assert body["title"] == "x" * 120 + "…"


def test_a_student_has_one_open_problem_at_a_time(student_client, sample_problem):
    response = student_client.post(PROBLEMS, json=NEW_PROBLEM)
    assert response.status_code == 409
    assert response.get_json()["message"] == "You already have an open problem."


def test_a_withdrawn_problem_frees_the_student_to_submit_again(student_client, sample_student, sample_problem):
    sample_problem.status = "withdrawn"
    db.session.commit()
    assert student_client.post(PROBLEMS, json=NEW_PROBLEM).status_code == 201


def test_an_incomplete_profile_cannot_submit(student_client, sample_student):
    sample_student.career_interest = None
    db.session.commit()
    response = student_client.post(PROBLEMS, json=NEW_PROBLEM)
    assert response.status_code == 409
    assert response.get_json()["message"] == "Complete your profile first."


def test_submit_rejects_unknown_and_retired_tags(student_client, sample_student):
    unknown = student_client.post(PROBLEMS, json={**NEW_PROBLEM, "tags": ["Not a real tag"]})
    assert unknown.status_code == 422
    assert "Unknown topic tag 'Not a real tag'." in unknown.get_json()["errors"]["json"]["tags"]

    retired = TopicTag(name="Old topic", category="Technical skills", retired=True)
    db.session.add(retired)
    db.session.commit()
    response = student_client.post(PROBLEMS, json={**NEW_PROBLEM, "tags": ["Old topic"]})
    assert response.status_code == 422
    assert "Topic tag 'Old topic' is retired." in response.get_json()["errors"]["json"]["tags"]


def test_submit_validates_the_fields_and_tag_count(student_client, sample_student):
    response = student_client.post(
        PROBLEMS,
        json={"description": "too short", "tags": [f"tag-{index}" for index in range(6)], "desired_outcome": ""},
    )
    assert response.status_code == 422
    assert set(response.get_json()["errors"]["json"]) >= {"description", "tags", "desired_outcome"}


def test_only_a_student_submits_a_problem(mentor_client, iic_client):
    assert mentor_client.post(PROBLEMS, json=NEW_PROBLEM).status_code == 403
    assert iic_client.post(PROBLEMS, json=NEW_PROBLEM).status_code == 403


def test_submit_status_tracks_the_open_problem(student_client, sample_student, sample_problem):
    assert student_client.get(STATUS).get_json() == {"has_open_problem": True}
    sample_problem.status = "closed"
    db.session.commit()
    assert student_client.get(STATUS).get_json() == {"has_open_problem": False}


# ---------- Edit ----------


def test_student_edits_their_problem_before_a_mentor_accepts(student_client, sample_problem):
    response = student_client.put(
        f"{PROBLEMS}/{sample_problem.id}",
        json={**NEW_PROBLEM, "tags": ["Python programming"]},
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["description"] == NEW_PROBLEM["description"]
    assert body["tags"] == ["Python programming"]


def test_a_problem_cannot_be_edited_once_a_mentor_accepts(student_client, sample_mentorship, sample_problem):
    sample_problem.status = "mentor_assigned"
    db.session.commit()
    response = student_client.put(f"{PROBLEMS}/{sample_problem.id}", json=NEW_PROBLEM)
    assert response.status_code == 409
    assert response.get_json()["message"] == "This request can no longer be edited."


def test_another_student_cannot_edit_the_problem(client, sample_problem, login_as):
    response = client.put(f"{PROBLEMS}/{sample_problem.id}", json=NEW_PROBLEM, headers=login_as("student"))
    assert response.status_code == 403


def test_editing_an_unknown_problem_gets_404(student_client, sample_student):
    assert student_client.put(f"{PROBLEMS}/9999", json=NEW_PROBLEM).status_code == 404


# ---------- Withdraw ----------


def test_student_withdraws_their_problem(student_client, sample_problem):
    response = student_client.post(f"{PROBLEMS}/{sample_problem.id}/withdraw")
    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "withdrawn"
    assert body["closed_at"] is not None
    assert body["close_reason"] == "Withdrawn by the student."


def test_a_problem_cannot_be_withdrawn_after_a_mentor_accepts(student_client, sample_mentorship, sample_problem):
    sample_problem.status = "mentor_assigned"
    db.session.commit()
    response = student_client.post(f"{PROBLEMS}/{sample_problem.id}/withdraw")
    assert response.status_code == 409
    assert response.get_json()["message"] == "This request can no longer be withdrawn."


def test_a_closed_problem_is_not_open(student_client, sample_problem):
    sample_problem.status = "closed"
    sample_problem.closed_at = datetime.now(UTC)
    db.session.commit()
    assert student_client.get(STATUS).get_json() == {"has_open_problem": False}


def test_withdraw_closes_pending_assignment_blocks_accept_and_frees_capacity(
    client, student_client, mentor_client, iic_client, sample_student, sample_mentor, sample_problem
):
    from app.audit.models import AuditLog
    from app.mentors.services import pool_loads
    from app.mentorships.models import Mentorship
    from app.notifications.models import Notification

    assign_res = iic_client.post(f"{PROBLEMS}/{sample_problem.id}/assign", json={"mentor_id": sample_mentor.id})
    assert assign_res.status_code == 200
    mentorship = Mentorship.query.filter_by(problem_id=sample_problem.id).one()
    assert mentorship.status == "pending"

    # Student withdraws while awaiting mentor
    withdraw_res = student_client.post(f"{PROBLEMS}/{sample_problem.id}/withdraw")
    assert withdraw_res.status_code == 200
    assert withdraw_res.get_json()["status"] == "withdrawn"

    db.session.refresh(mentorship)
    db.session.refresh(sample_problem)
    assert mentorship.status == "withdrawn"
    assert mentorship.ended_at is not None

    # Mentor cannot accept or decline the withdrawn assignment, and problem stays withdrawn
    assert mentor_client.post(f"/api/mentors/mentorships/{mentorship.id}/accept").status_code == 409
    assert (
        mentor_client.post(
            f"/api/mentors/mentorships/{mentorship.id}/decline",
            json={"reason": "No time right now"},
        ).status_code
        == 409
    )
    db.session.refresh(sample_problem)
    assert sample_problem.status == "withdrawn"

    # Mentor's load is 0 and they received a withdrawal notice + audit log
    loads, _ = pool_loads()
    assert loads.get(sample_mentor.id, 0) == 0
    assert (
        Notification.query.join(Notification.template)
        .filter(
            Notification.recipient_user_id == sample_mentor.user_id,
            Notification.template.has(template_key="assignment_withdrawn"),
        )
        .count()
        == 1
    )
    assert AuditLog.query.filter_by(action="withdraw_assignment", entity_id=mentorship.id).count() == 1

    # Student can submit a new problem and IIC can assign it to the mentor
    resubmit = student_client.post(PROBLEMS, json=NEW_PROBLEM)
    assert resubmit.status_code == 201
    new_problem_id = resubmit.get_json()["id"]
    reassign = iic_client.post(f"{PROBLEMS}/{new_problem_id}/assign", json={"mentor_id": sample_mentor.id})
    assert reassign.status_code == 200


# ---------- Guidance preferences (US-20, SCRUM-151) ----------


def test_guidance_options_requires_login_and_returns_fixed_list(client, student_client):
    assert client.get("/api/guidance-options").status_code == 401
    res = student_client.get("/api/guidance-options")
    assert res.status_code == 200
    options = res.get_json()["options"]
    assert isinstance(options, list) and len(options) >= 4
    assert "Written review before we speak" in options


def test_guidance_preferences_are_optional_validated_and_iic_only(
    client, student_client, iic_client, mentor_client, sample_student, sample_mentor, login_as
):
    sample_mentor.tags = [db.session.query(TopicTag).filter_by(name="Computer vision").one()]
    db.session.commit()

    # Empty preferences are accepted
    without_prefs = {k: v for k, v in NEW_PROBLEM.items() if k != "guidance_preferences"}
    res = student_client.post(PROBLEMS, json={**without_prefs, "guidance_preferences": []})
    assert res.status_code == 201
    assert res.get_json()["guidance_preferences"] == []
    problem_id = res.get_json()["id"]

    # Unknown option is rejected
    bad = student_client.put(f"{PROBLEMS}/{problem_id}", json={**without_prefs, "guidance_preferences": ["Telepathy"]})
    assert bad.status_code == 422
    assert "guidance_preferences" in bad.get_json()["errors"]["json"]

    # Selecting multiple valid options saves them
    chosen = ["Direction first, then detailed steps", "Practical code or portfolio critique"]
    edited = student_client.put(f"{PROBLEMS}/{problem_id}", json={**without_prefs, "guidance_preferences": chosen})
    assert edited.status_code == 200
    assert edited.get_json()["guidance_preferences"] == chosen

    # IIC sees guidance_preferences beside recommended mentors' mentoring_style
    review = iic_client.get(f"{PROBLEMS}/{problem_id}")
    assert review.status_code == 200
    assert review.get_json()["guidance_preferences"] == chosen
    recs = iic_client.get(f"/api/matching/problems/{problem_id}/recommendations")
    assert recs.status_code == 200
    assert recs.get_json()[0]["mentoring_style"] == sample_mentor.mentoring_style

    # Another student or unassigned mentor cannot see the problem or recommendations
    assert client.get(f"{PROBLEMS}/{problem_id}", headers=login_as("student")).status_code == 403
    assert mentor_client.get(f"{PROBLEMS}/{problem_id}").status_code == 403
    assert mentor_client.get(f"/api/matching/problems/{problem_id}/recommendations").status_code == 403

    # Even after assignment and acceptance, mentor views never include guidance_preferences
    iic_client.post(f"{PROBLEMS}/{problem_id}/assign", json={"mentor_id": sample_mentor.id})
    dash = mentor_client.get("/api/mentors/me/dashboard").get_json()
    assert "guidance_preferences" not in dash["assignments"][0]
    assert "guidance_preferences" not in dash["assignments"][0]["student"]
    mentorship_id = dash["assignments"][0]["id"]
    mentor_client.post(f"/api/mentors/mentorships/{mentorship_id}/accept")
    detail = mentor_client.get(f"/api/mentors/mentorships/{mentorship_id}").get_json()
    assert "guidance_preferences" not in detail
    assert "guidance_preferences" not in detail["student"]
