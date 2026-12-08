"""SCRUM-10/14/18: mentor dashboard, assignments, capacity and profile (C3)."""

from datetime import UTC, datetime, timedelta

import pytest

from app.auth.models import IIC, LEADERSHIP, STUDENT
from app.extensions import db
from app.feedback.models import Feedback
from app.mentors.models import CapacityRequest
from app.mentorships.models import Mentorship
from app.models import as_utc
from app.monitoring import flags
from app.problems.models import Problem
from app.sessions.models import Session as MentoringSession
from app.students.models import Student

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
    assert body["availability"] == "Saturday 10:00–11:30"  # the mentor's time slot, not their mentoring style
    assert body["mentoring_style"] == sample_mentor.mentoring_style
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


# ---------- SCRUM-141: ending a mentorship (US-13) ----------


def end_url(mentorship):
    return f"/api/mentors/mentorships/{mentorship.id}/end"


def notices(user):
    from app.notifications.models import Notification

    return db.session.query(Notification).filter_by(recipient_user_id=user.id).order_by(Notification.id).all()


def test_the_response_describes_the_ended_mentorship(mentor_client, sample_mentorship, sample_problem):
    response = mentor_client.post(
        end_url(sample_mentorship), json={"reason": "Not a good fit", "note": "  We want different things.  "}
    )
    assert response.status_code == 200
    body = response.get_json()
    assert body == {
        "id": sample_mentorship.id,
        "status": "ended_by_mentor",
        "problem_id": sample_problem.id,
        "problem_status": "reassignment_needed",
        "end_reason": "Not a good fit: We want different things.",
        "ended_at": body["ended_at"],
    }
    assert body["ended_at"] is not None
    db.session.refresh(sample_mentorship)
    assert sample_mentorship.end_reason == "Not a good fit: We want different things."


@pytest.mark.parametrize(
    ("reason", "note", "listed"),
    [
        ("No longer available", None, True),
        ("Not a good fit", "Different goals.", True),
        ("Other", "Moving abroad.", True),
        ("Goal achieved", None, False),
    ],
)
def test_unless_the_goal_was_achieved_the_student_is_listed_for_reassignment(
    mentor_client, iic_client, student_client, sample_mentorship, sample_problem, reason, note, listed
):
    body = {"reason": reason, **({"note": note} if note else {})}
    assert mentor_client.post(end_url(sample_mentorship), json=body).status_code == 200

    db.session.refresh(sample_mentorship)
    db.session.refresh(sample_problem)
    assert sample_mentorship.status == "ended_by_mentor"
    assert sample_problem.status == ("reassignment_needed" if listed else "closed")
    assert reason in sample_problem.close_reason
    assert "Sample Mentor" in sample_problem.close_reason

    queue = iic_client.get("/api/problems/queue").get_json()["problems"]
    entry = next((item for item in queue if item["id"] == sample_problem.id), None)
    if listed:
        assert entry is not None
        assert entry["status"] == "reassignment_needed"
    else:
        assert entry is None

    assert student_client.get("/api/mentorships/me").get_json() == {"mentorship": None}
    assert student_client.get("/api/problems/me/status").get_json() == {"has_open_problem": listed}


def test_the_student_and_iic_are_told_why_and_what_happens_next(
    mentor_client, sample_mentorship, student_user, iic_user, mentor_user
):
    mentor_client.post(end_url(sample_mentorship), json={"reason": "No longer available", "note": "Relocating."})

    [to_student] = notices(student_user)
    assert to_student.subject == "Your mentorship with Sample Mentor has ended"
    assert "No longer available: Relocating." in to_student.body
    assert "returned to IIC" in to_student.body
    assert to_student.link == "/student"

    [to_iic] = notices(iic_user)
    assert to_iic.subject == "Mentor ended mentorship: Sample Student and Sample Mentor"
    assert "No longer available: Relocating." in to_iic.body
    assert "back at the top of the problem queue" in to_iic.body
    assert to_iic.link == f"/iic/problems/{sample_mentorship.problem_id}"

    assert notices(mentor_user) == []


def test_when_the_goal_was_achieved_nobody_is_told_to_reassign(
    mentor_client, sample_mentorship, student_user, iic_user
):
    mentor_client.post(end_url(sample_mentorship), json={"reason": "Goal achieved"})

    [to_student] = notices(student_user)
    assert "Your problem has been marked closed." in to_student.body
    [to_iic] = notices(iic_user)
    assert "No reassignment is needed because the goal was achieved." in to_iic.body


def test_only_the_coordinator_who_assigned_the_mentor_is_told(mentor_client, sample_mentorship, make_user, iic_user):
    coordinator = make_user(IIC)
    sample_mentorship.assigned_by_user_id = coordinator.id
    db.session.commit()

    mentor_client.post(end_url(sample_mentorship), json={"reason": "Not a good fit"})
    assert len(notices(coordinator)) == 1
    assert notices(iic_user) == []


def test_without_a_known_coordinator_every_iic_user_is_told(mentor_client, sample_mentorship, make_user, iic_user):
    second = make_user(IIC)
    mentor_client.post(end_url(sample_mentorship), json={"reason": "Not a good fit"})
    assert len(notices(iic_user)) == 1
    assert len(notices(second)) == 1


def test_ending_frees_the_mentors_capacity(mentor_client, iic_client, sample_mentorship, sample_mentor):
    before = mentor_client.get(DASHBOARD).get_json()
    assert (before["load"], len(before["mentorships"])) == (1, 1)

    mentor_client.post(end_url(sample_mentorship), json={"reason": "No longer available"})

    after = mentor_client.get(DASHBOARD).get_json()
    assert (after["load"], after["mentorships"], after["capacity"]) == (0, [], sample_mentor.capacity)
    pool = {mentor["id"]: mentor for mentor in iic_client.get("/api/mentors").get_json()}
    assert pool[sample_mentor.id]["load"] == 0


def test_ending_resolves_the_mentorships_flags_but_not_a_wellbeing_flag(mentor_client, sample_mentorship):
    now = datetime.now(UTC)
    flags.raise_flag(sample_mentorship, flags.INACTIVE, now=now, rule="session_inactive")
    flags.raise_flag(sample_mentorship, flags.WELLBEING, now=now, rule="wellbeing")
    db.session.commit()

    mentor_client.post(end_url(sample_mentorship), json={"reason": "Not a good fit"})

    db.session.expire_all()
    assert flags.active_flag(sample_mentorship, flags.INACTIVE) is None
    assert flags.active_flag(sample_mentorship, flags.WELLBEING) is not None


def test_the_end_is_logged_with_the_mentor_and_the_reason(mentor_client, sample_mentorship, mentor_user):
    from app.audit.models import AuditLog

    mentor_client.post(end_url(sample_mentorship), json={"reason": "Not a good fit", "note": "Different goals."})

    entry = db.session.query(AuditLog).filter_by(action="end_mentorship", entity_id=sample_mentorship.id).one()
    assert entry.actor_user_id == mentor_user.id
    assert "Not a good fit: Different goals." in entry.details


@pytest.mark.parametrize("status", ["pending", "expired", "ended_by_iic", "ended_by_mentor"])
def test_only_an_active_mentorship_can_be_ended(mentor_client, sample_mentorship, sample_problem, status):
    sample_mentorship.status = status
    db.session.commit()

    response = mentor_client.post(end_url(sample_mentorship), json={"reason": "Not a good fit"})
    assert response.status_code == 409
    assert response.get_json()["message"] == "Only an active mentorship can be ended."
    db.session.refresh(sample_mentorship)
    db.session.refresh(sample_problem)
    assert sample_mentorship.status == status
    assert sample_problem.status == "mentor_assigned"


@pytest.mark.parametrize("role", [STUDENT, IIC, LEADERSHIP])
def test_only_the_mentorships_mentor_can_end_it(client, login_as, sample_mentorship, role):
    url = end_url(sample_mentorship)
    body = {"reason": "Not a good fit"}
    assert client.post(url, json=body).status_code == 401
    assert client.post(url, json=body, headers=login_as(role)).status_code == 403
    db.session.refresh(sample_mentorship)
    assert sample_mentorship.status == "active"


def test_another_mentor_cannot_end_it_and_an_unknown_mentorship_gets_404(
    client, login_as, mentor_client, sample_mentorship, other_mentorship
):
    body = {"reason": "Not a good fit"}
    response = client.post(end_url(sample_mentorship), json=body, headers=login_as(user=other_mentorship.mentor.user))
    assert response.status_code == 403
    db.session.refresh(sample_mentorship)
    assert sample_mentorship.status == "active"

    assert mentor_client.post("/api/mentors/mentorships/9999/end", json=body).status_code == 404


@pytest.mark.parametrize(
    ("body", "field"),
    [
        ({}, "reason"),
        ({"reason": "Bored"}, "reason"),
        ({"reason": "goal achieved"}, "reason"),
        ({"reason": "Other"}, "note"),
        ({"reason": "Other", "note": ""}, "note"),
        ({"reason": "No longer available", "note": "x" * 501}, "note"),
    ],
)
def test_the_reason_must_be_known_and_other_needs_a_note(mentor_client, sample_mentorship, body, field):
    response = mentor_client.post(end_url(sample_mentorship), json=body)
    assert response.status_code == 422
    assert field in response.get_json()["errors"]["json"]
    db.session.refresh(sample_mentorship)
    assert sample_mentorship.status == "active"


def test_a_note_of_500_characters_is_accepted(mentor_client, sample_mentorship):
    response = mentor_client.post(end_url(sample_mentorship), json={"reason": "Not a good fit", "note": "x" * 500})
    assert response.status_code == 200


def test_an_ended_mentorship_takes_no_new_sessions(mentor_client, student_client, sample_mentorship):
    mentor_client.post(end_url(sample_mentorship), json={"reason": "No longer available"})

    planned_day = (datetime.now(UTC) + timedelta(days=2)).date().isoformat()
    response = student_client.post(
        "/api/sessions",
        json={"mentorship_id": sample_mentorship.id, "status": "planned", "date": planned_day, "time": "18:00"},
    )
    assert response.status_code == 409


# ---------- Found testing the mentor's pages in the browser (8 Dec) ----------


def detail(mentor_client, mentorship):
    response = mentor_client.get(f"/api/mentors/mentorships/{mentorship.id}")
    assert response.status_code == 200
    return response.get_json()


def give_feedback(mentorship, author, when):
    db.session.add(
        Feedback(
            mentorship_id=mentorship.id, author_user_id=author.id, progress_status="some_progress", submitted_at=when
        )
    )
    db.session.commit()


def two_weeks_after(moment):
    return (as_utc(moment) + timedelta(days=14)).date().isoformat()


def test_the_checkpoint_follows_the_mentors_own_feedback(mentor_client, sample_mentorship, mentor_user, student_user):
    first = two_weeks_after(sample_mentorship.answered_at)  # no feedback yet: two weeks after acceptance
    assert mentor_client.get(DASHBOARD).get_json()["next_checkpoint"]["date"] == first
    assert detail(mentor_client, sample_mentorship)["checkpoint_due"] == first

    give_feedback(sample_mentorship, student_user, datetime.now(UTC))  # the student's is their own checkpoint
    assert detail(mentor_client, sample_mentorship)["checkpoint_due"] == first

    now = datetime.now(UTC)
    give_feedback(sample_mentorship, mentor_user, now)
    assert mentor_client.get(DASHBOARD).get_json()["next_checkpoint"]["date"] == two_weeks_after(now)
    assert detail(mentor_client, sample_mentorship)["checkpoint_due"] == two_weeks_after(now)


def test_with_two_mentees_the_dashboard_shows_the_soonest_checkpoint(
    mentor_client, make_user, sample_mentorship, sample_mentor
):
    student = Student(user_id=make_user(STUDENT).id, student_number="23F9000001", name="Second Mentee")
    db.session.add(student)
    db.session.flush()
    problem = Problem(student_id=student.id, title="Second", description="A second problem.", status="mentor_assigned")
    db.session.add(problem)
    db.session.flush()
    accepted = datetime.now(UTC) - timedelta(days=10)  # due in 4 days, before the sample's 13
    db.session.add(
        Mentorship(
            problem_id=problem.id,
            mentor_id=sample_mentor.id,
            status="active",
            assigned_at=accepted,
            answered_at=accepted,
        )
    )
    db.session.commit()

    response = mentor_client.get(DASHBOARD)  # was a 500: min() compared two mentorships
    assert response.status_code == 200
    assert response.get_json()["next_checkpoint"]["student"] == {"name": "Second Mentee"}


def test_the_next_session_is_the_soonest_still_to_come(mentor_client, sample_mentorship):
    now = datetime.now(UTC)
    for days in (-3, 5, 2):  # a planned session whose time has passed is not "next"
        db.session.add(
            MentoringSession(
                mentorship_id=sample_mentorship.id, status="planned", planned_at=now + timedelta(days=days)
            )
        )
    db.session.commit()

    [row] = mentor_client.get(DASHBOARD).get_json()["mentorships"]
    assert row["next_session"]["date"] == (now + timedelta(days=2)).date().isoformat()
    assert row["next_session"]["planned_at"]  # the page shows it in the mentor's own time zone


def test_the_mentors_session_list_has_iso_dates(mentor_client, sample_mentorship):
    for days_ago in (20, 3):
        db.session.add(
            MentoringSession(
                mentorship_id=sample_mentorship.id,
                status="held",
                held_at=datetime.now(UTC) - timedelta(days=days_ago),
                duration_minutes=30,
            )
        )
    db.session.commit()

    sessions = detail(mentor_client, sample_mentorship)["sessions"]
    # Was "Mon, 09 Nov 2026 00:00:00 GMT", which the page sorted alphabetically by weekday.
    assert all(len(s["date"]) == 10 and s["date"][4] == "-" for s in sessions)


def test_availability_and_mentoring_style_are_saved_separately(mentor_client, student_client, sample_mentorship):
    body = mentor_client.put(
        PROFILE, json={"availability": "Weekday evenings after 7 pm", "mentoring_style": "Hands-on code reviews."}
    ).get_json()
    assert (body["availability"], body["mentoring_style"]) == ("Weekday evenings after 7 pm", "Hands-on code reviews.")

    body = mentor_client.put(PROFILE, json={"availability": "Saturday mornings"}).get_json()
    assert (body["availability"], body["mentoring_style"]) == ("Saturday mornings", "Hands-on code reviews.")
    assert detail(mentor_client, sample_mentorship)["mentor"]["availability"] == "Saturday mornings"
    mentor = student_client.get("/api/mentorships/me").get_json()["mentorship"]["mentor"]
    assert mentor["availability"] == "Saturday mornings"  # what the student is shown
