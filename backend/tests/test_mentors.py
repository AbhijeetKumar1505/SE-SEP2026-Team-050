"""SCRUM-10/14/18: mentor dashboard, assignments, capacity and profile (C3)."""

from datetime import UTC, datetime

from app.extensions import db
from app.mentors.models import CapacityRequest

DASHBOARD = "/api/mentors/me/dashboard"
PROFILE = "/api/mentors/me"


# ---------- Dashboard ----------


def test_mentor_dashboard_shows_capacity_and_load(mentor_client, sample_mentor):
    response = mentor_client.get(DASHBOARD)
    assert response.status_code == 200
    body = response.get_json()
    assert body["capacity"] == sample_mentor.capacity
    assert body["load"] == 0
    assert body["assignments"] == []
    assert body["mentorships"] == []
    assert body["sessions_this_month"] == 0
    assert body["confirmed"] == 0
    assert body["next_checkpoint"] is None
    assert body["capacity_request"] is None


def test_dashboard_shows_pending_assignment(mentor_client, sample_mentor, sample_student, sample_problem):
    from app.mentorships.models import Mentorship

    # Make the problem "awaiting mentor" so IIC can assign it
    sample_problem.status = "awaiting_mentor"
    m = Mentorship(
        problem_id=sample_problem.id,
        mentor_id=sample_mentor.id,
        status="pending",
        assigned_at=datetime.now(UTC),
    )
    db.session.add(m)
    db.session.commit()
    body = mentor_client.get(DASHBOARD).get_json()
    assert len(body["assignments"]) == 1
    assert body["assignments"][0]["id"] == m.id
    assert body["assignments"][0]["student"]["name"] == sample_student.name
    assert body["assignments"][0]["deadline"] is not None


def test_dashboard_shows_active_mentorships(mentor_client, sample_mentor, sample_mentorship):
    body = mentor_client.get(DASHBOARD).get_json()
    assert len(body["mentorships"]) == 1
    assert body["mentorships"][0]["id"] == sample_mentorship.id
    assert body["mentorships"][0]["student"]["name"] == "Sample Student"


def test_dashboard_needs_mentor_role(student_client):
    assert student_client.get(DASHBOARD).status_code == 403


# ---------- Profile ----------


def test_mentor_reads_own_profile(mentor_client, sample_mentor):
    response = mentor_client.get(PROFILE)
    assert response.status_code == 200
    body = response.get_json()
    assert body["id"] == sample_mentor.id
    assert body["name"] == sample_mentor.name
    assert body["available"] == sample_mentor.available
    assert body["channel"] == sample_mentor.preferred_channel
    assert body["contact"] == (sample_mentor.contact or "")
    assert body["availability"] == (sample_mentor.mentoring_style or "")
    assert body["timezone"] == sample_mentor.time_zone
    assert body["capacity"] == sample_mentor.capacity
    assert body["expertise"] == []
    assert body["experience"] == ["AI Systems Ltd"]


def test_mentor_updates_availability_and_contact(mentor_client, sample_mentor):
    response = mentor_client.put(
        PROFILE,
        json={
            "available": False,
            "channel": "Email",
            "contact": "arun@example.com",
            "availability": "Weekends only",
            "timezone": "UTC-4",
        },
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["available"] is False
    assert body["channel"] == "Email"
    assert body["contact"] == "arun@example.com"
    assert body["availability"] == "Weekends only"
    assert body["timezone"] == "UTC-4"


def test_profile_update_validates_fields(mentor_client, sample_mentor):
    response = mentor_client.put(PROFILE, json={"channel": "Telepathy"})
    assert response.status_code == 422
    assert "channel" in response.get_json()["errors"]["json"]


def test_profile_needs_mentor_role(student_client):
    assert student_client.get(PROFILE).status_code == 403


# ---------- Capacity request ----------


def test_mentor_answers_capacity_request(mentor_client, sample_mentor, iic_user):

    req = CapacityRequest(
        mentor_id=sample_mentor.id,
        by_user_id=iic_user.id,
        status="pending",
    )
    db.session.add(req)
    db.session.commit()

    response = mentor_client.post(f"/api/mentors/capacity-requests/{req.id}/answer", json={"accept": True})
    assert response.status_code == 200
    body = response.get_json()
    assert body["id"] == req.id
    assert body["status"] == "accepted"
    assert body["capacity"] == 3

    db.session.refresh(sample_mentor)
    assert sample_mentor.capacity == 3


def test_mentor_declines_capacity_request(mentor_client, sample_mentor, iic_user):
    req = CapacityRequest(
        mentor_id=sample_mentor.id,
        by_user_id=iic_user.id,
        status="pending",
    )
    db.session.add(req)
    db.session.commit()

    response = mentor_client.post(f"/api/mentors/capacity-requests/{req.id}/answer", json={"accept": False})
    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "declined"
    assert body["capacity"] == sample_mentor.capacity


def test_cannot_answer_already_answered_request(mentor_client, sample_mentor, iic_user):
    req = CapacityRequest(
        mentor_id=sample_mentor.id,
        by_user_id=iic_user.id,
        status="accepted",
    )
    db.session.add(req)
    db.session.commit()
    assert (
        mentor_client.post(f"/api/mentors/capacity-requests/{req.id}/answer", json={"accept": True}).status_code == 409
    )


# ---------- Accept / decline assignment ----------


def test_mentor_accepts_assignment(mentor_client, sample_mentor, sample_student, sample_problem):
    from app.mentorships.models import Mentorship

    sample_problem.status = "awaiting_mentor"
    m = Mentorship(
        problem_id=sample_problem.id,
        mentor_id=sample_mentor.id,
        status="pending",
        assigned_at=datetime.now(UTC),
    )
    db.session.add(m)
    db.session.commit()

    response = mentor_client.post(f"/api/mentors/mentorships/{m.id}/accept")
    assert response.status_code == 200
    body = response.get_json()
    assert body["id"] == m.id

    db.session.refresh(sample_problem)
    assert sample_problem.status == "mentor_assigned"

    db.session.refresh(m)
    assert m.status == "active"
    assert m.answered_at is not None


def test_mentor_declines_assignment(mentor_client, sample_mentor, sample_student, sample_problem):
    from app.mentorships.models import Mentorship

    sample_problem.status = "awaiting_mentor"
    m = Mentorship(
        problem_id=sample_problem.id,
        mentor_id=sample_mentor.id,
        status="pending",
        assigned_at=datetime.now(UTC),
    )
    db.session.add(m)
    db.session.commit()

    response = mentor_client.post(
        f"/api/mentors/mentorships/{m.id}/decline",
        json={"reason": "No time right now", "note": "I am travelling next month."},
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "reassignment_needed"

    db.session.refresh(sample_problem)
    assert sample_problem.status == "reassignment_needed"
    assert sample_problem.close_reason is not None
    assert "No time right now" in sample_problem.close_reason


def test_another_mentor_cannot_accept_assignment(client, sample_mentor, sample_problem, login_as, make_user):
    from app.auth.models import MENTOR
    from app.mentorships.models import Mentorship

    other_user = make_user(MENTOR, email="other.mentor@ds.study.iitm.ac.in")
    other_mentor = __import__("app.mentors.models", fromlist=["Mentor"]).Mentor(
        user_id=other_user.id,
        name="Other Mentor",
        capacity=1,
        available=True,
    )
    db.session.add(other_mentor)
    db.session.flush()

    sample_problem.status = "awaiting_mentor"
    m = Mentorship(
        problem_id=sample_problem.id,
        mentor_id=sample_mentor.id,
        status="pending",
        assigned_at=datetime.now(UTC),
    )
    db.session.add(m)
    db.session.commit()

    response = client.post(
        f"/api/mentors/mentorships/{m.id}/accept",
        headers=login_as("mentor", user=other_user),
    )
    assert response.status_code == 403


def test_mentor_cannot_accept_or_decline_non_awaiting_problem(mentor_client, sample_mentor, sample_problem):
    from app.mentorships.models import Mentorship

    sample_problem.status = "withdrawn"
    m = Mentorship(
        problem_id=sample_problem.id,
        mentor_id=sample_mentor.id,
        status="pending",
        assigned_at=datetime.now(UTC),
    )
    db.session.add(m)
    db.session.commit()

    assert mentor_client.post(f"/api/mentors/mentorships/{m.id}/accept").status_code == 409
    assert (
        mentor_client.post(
            f"/api/mentors/mentorships/{m.id}/decline",
            json={"reason": "No time right now"},
        ).status_code
        == 409
    )


# ---------- End mentorship (US-13) ----------


def test_mentor_ends_mentorship_no_longer_available_returns_to_queue_and_frees_capacity(
    mentor_client, iic_client, sample_mentorship, sample_mentor, sample_problem, student_user, iic_user
):
    from app.audit.models import AuditLog
    from app.mentors.services import pool_loads
    from app.notifications.models import Notification

    sample_problem.status = "mentor_assigned"
    db.session.commit()

    response = mentor_client.post(
        f"/api/mentors/mentorships/{sample_mentorship.id}/end",
        json={"reason": "No longer available", "note": "Relocating for a new project."},
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body["status"] == "ended_by_mentor"
    assert body["problem_status"] == "reassignment_needed"
    assert "No longer available" in body["end_reason"]

    db.session.refresh(sample_mentorship)
    db.session.refresh(sample_problem)
    assert sample_mentorship.status == "ended_by_mentor"
    assert sample_mentorship.ended_at is not None
    assert sample_problem.status == "reassignment_needed"

    # Capacity freed
    loads, _ = pool_loads()
    assert loads.get(sample_mentor.id, 0) == 0

    # Student and IIC notified, audit logged
    assert (
        Notification.query.join(Notification.template)
        .filter(
            Notification.recipient_user_id == student_user.id,
            Notification.template.has(template_key="mentorship_ended_student"),
        )
        .count()
        == 1
    )
    assert (
        Notification.query.join(Notification.template)
        .filter(
            Notification.recipient_user_id == iic_user.id,
            Notification.template.has(template_key="mentorship_ended_iic"),
        )
        .count()
        == 1
    )
    assert AuditLog.query.filter_by(action="end_mentorship", entity_id=sample_mentorship.id).count() == 1

    # Listed in IIC's queue for reassignment
    queue = iic_client.get("/api/problems/queue").get_json()["problems"]
    assert any(p["id"] == sample_problem.id and p["status"] == "reassignment_needed" for p in queue)


def test_mentor_ends_mentorship_goal_achieved_closes_problem(mentor_client, sample_mentorship, sample_problem):
    sample_problem.status = "mentor_assigned"
    db.session.commit()

    response = mentor_client.post(
        f"/api/mentors/mentorships/{sample_mentorship.id}/end",
        json={"reason": "Goal achieved"},
    )
    assert response.status_code == 200
    assert response.get_json()["problem_status"] == "closed"
    db.session.refresh(sample_problem)
    assert sample_problem.status == "closed"
    assert sample_problem.closed_at is not None


def test_end_mentorship_validates_other_note_ownership_and_status(
    client, mentor_client, student_client, sample_mentorship, login_as
):
    url = f"/api/mentors/mentorships/{sample_mentorship.id}/end"

    # Non-mentor or another mentor refused
    assert student_client.post(url, json={"reason": "No longer available"}).status_code == 403
    assert client.post(url, json={"reason": "No longer available"}, headers=login_as("mentor")).status_code == 403

    # Choosing Other without text fails 422
    other_missing = mentor_client.post(url, json={"reason": "Other", "note": "   "})
    assert other_missing.status_code == 422
    assert "note" in other_missing.get_json()["errors"]["json"]

    # Already ended mentorship gets 409
    assert mentor_client.post(url, json={"reason": "Not a good fit"}).status_code == 200
    assert mentor_client.post(url, json={"reason": "Goal achieved"}).status_code == 409


# ---------- Mentorship detail ----------


def test_mentor_sees_the_detail_of_their_mentorship(mentor_client, sample_mentorship, sample_student):
    response = mentor_client.get(f"/api/mentors/mentorships/{sample_mentorship.id}")
    assert response.status_code == 200
    body = response.get_json()
    assert body["id"] == sample_mentorship.id
    assert body["status"] == "active"
    assert body["goal"] == sample_mentorship.goal
    assert body["student"]["name"] == sample_student.name
    assert body["mentor"]["name"] == "Sample Mentor"
    assert body["sessions"] == []


def test_mentor_cannot_open_another_mentors_mentorship(client, login_as, make_user, sample_mentorship):
    from app.mentors.models import Mentor

    other = make_user("mentor", email="other.mentor@example.com")
    db.session.add(Mentor(user_id=other.id, name="Other Mentor", verification_status="active", capacity=1))
    db.session.commit()

    response = client.get(f"/api/mentors/mentorships/{sample_mentorship.id}", headers=login_as(user=other))
    assert response.status_code == 403


def test_mentorship_detail_of_a_missing_mentorship_is_404(mentor_client, sample_mentor):
    assert mentor_client.get("/api/mentors/mentorships/999").status_code == 404
