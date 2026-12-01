"""US-07 (SCRUM-127, tests for SCRUM-129): asking IIC to change or end a mentorship, or raising a concern (C8)."""

import pytest

from app.audit.models import AuditLog
from app.cases.models import CaseRecord
from app.extensions import db
from app.notifications.models import Notification

CASES = "/api/cases"
DETAILS = "The sessions are not covering the technical depth I asked for."


def case(mentorship_id, **overrides):
    return {"mentorship_id": mentorship_id, "case_type": "change", "details": DETAILS, **overrides}


def notices(user):
    return db.session.query(Notification).filter_by(recipient_user_id=user.id).order_by(Notification.id).all()


# Opening a case


def test_a_student_opens_a_case_for_iic(student_client, sample_mentorship):
    response = student_client.post(CASES, json=case(sample_mentorship.id))
    assert response.status_code == 201
    body = response.get_json()
    assert body == {
        "id": body["id"],
        "mentorship_id": sample_mentorship.id,
        "case_type": "change",
        "status": "under_review",
        "details": DETAILS,
        "decision": None,
        "decision_reason": None,
        "opened_at": body["opened_at"],
        "resolved_at": None,
    }
    entry = db.session.query(AuditLog).filter_by(action="open_case").one()
    assert (entry.entity_type, entry.entity_id) == ("case", body["id"])


@pytest.mark.parametrize("case_type", ["change", "end", "misconduct"])
def test_a_student_can_open_each_type_of_case(student_client, sample_mentorship, case_type):
    response = student_client.post(CASES, json=case(sample_mentorship.id, case_type=case_type))
    assert response.status_code == 201
    assert response.get_json()["case_type"] == case_type


def test_the_mentor_can_raise_a_concern(mentor_client, sample_mentorship, mentor_user):
    response = mentor_client.post(CASES, json=case(sample_mentorship.id, case_type="misconduct"))
    assert response.status_code == 201
    assert db.session.get(CaseRecord, response.get_json()["id"]).reporter_user_id == mentor_user.id


@pytest.mark.parametrize("case_type", ["change", "end"])
def test_only_the_student_asks_to_change_or_end(mentor_client, sample_mentorship, case_type):
    response = mentor_client.post(CASES, json=case(sample_mentorship.id, case_type=case_type))
    assert response.status_code == 403
    assert "end the mentorship with a reason" in response.get_json()["message"]
    assert db.session.query(CaseRecord).count() == 0


# What it needs


@pytest.mark.parametrize(
    ("details", "accepted"),
    [
        ("x" * 29, False),
        ("x" * 30, True),
        ("   " + "x" * 29 + "   ", False),  # spaces around the text don't count
        ("x" * 500, True),
        ("x" * 501, False),
    ],
)
def test_the_details_need_30_to_500_characters(student_client, sample_mentorship, details, accepted):
    response = student_client.post(CASES, json=case(sample_mentorship.id, details=details))
    if accepted:
        assert response.status_code == 201
    else:
        assert response.status_code == 422
        assert response.get_json()["errors"]["json"]["details"] == ["Tell IIC what happened in 30 to 500 characters."]


def test_the_details_are_saved_without_surrounding_spaces(student_client, sample_mentorship):
    response = student_client.post(CASES, json=case(sample_mentorship.id, details=f"  {DETAILS}\n"))
    assert response.get_json()["details"] == DETAILS


def test_a_case_validates_its_type(student_client, sample_mentorship):
    response = student_client.post(CASES, json=case(sample_mentorship.id, case_type="complaint"))
    assert response.status_code == 422
    assert set(response.get_json()["errors"]["json"]) == {"case_type"}


@pytest.mark.parametrize("status", ["pending", "expired", "ended_by_mentor", "ended_by_iic"])
def test_only_an_active_mentorship_can_have_a_case(student_client, sample_mentorship, status):
    sample_mentorship.status = status
    db.session.commit()
    response = student_client.post(CASES, json=case(sample_mentorship.id))
    assert response.status_code == 409
    assert response.get_json()["message"] == "This mentorship is not active, so IIC cannot review a case about it."


def test_only_one_case_per_mentorship_is_open(student_client, mentor_client, sample_mentorship):
    assert student_client.post(CASES, json=case(sample_mentorship.id)).status_code == 201
    for client, case_type in ((student_client, "end"), (mentor_client, "misconduct")):
        response = client.post(CASES, json=case(sample_mentorship.id, case_type=case_type))
        assert response.status_code == 409
        assert response.get_json()["message"] == "A case about this mentorship is already with IIC."


def test_a_decided_case_no_longer_blocks_a_new_one(student_client, sample_mentorship):
    first = student_client.post(CASES, json=case(sample_mentorship.id)).get_json()
    db.session.get(CaseRecord, first["id"]).status = "decided"
    db.session.commit()
    assert student_client.post(CASES, json=case(sample_mentorship.id)).status_code == 201


def test_a_case_for_an_unknown_mentorship_gets_404(student_client):
    assert student_client.post(CASES, json=case(9999)).status_code == 404


def test_an_outsider_cannot_open_a_case(client, sample_mentorship, login_as):
    response = client.post(CASES, json=case(sample_mentorship.id), headers=login_as("student"))
    assert response.status_code == 403


def test_iic_cannot_open_a_case(iic_client, sample_mentorship):
    assert iic_client.post(CASES, json=case(sample_mentorship.id)).status_code == 403


# While IIC decides


def test_the_mentorship_stays_active_until_iic_decides(student_client, sample_mentorship):
    student_client.post(CASES, json=case(sample_mentorship.id, case_type="end"))
    db.session.refresh(sample_mentorship)
    assert sample_mentorship.status == "active"
    assert sample_mentorship.ended_at is None
    assert sample_mentorship.problem.status == "mentor_assigned"


def test_iic_is_told_and_the_mentor_is_not(student_client, sample_mentorship, iic_user, mentor_user):
    opened = student_client.post(CASES, json=case(sample_mentorship.id)).get_json()
    [notice] = notices(iic_user)
    assert notice.subject == "New case: Sample Student and Sample Mentor"
    assert notice.body.startswith(
        "Sample Student has asked for a different mentor in the mentorship between Sample Student and Sample Mentor."
    )
    assert DETAILS not in notice.body  # what was written stays on the case page
    assert notice.link == f"/iic/cases/{opened['id']}"
    assert notices(mentor_user) == []


def test_the_coordinator_who_assigned_the_mentor_is_told(student_client, sample_mentorship, make_user, iic_user):
    from app.auth.models import IIC

    coordinator = make_user(IIC)
    sample_mentorship.assigned_by_user_id = coordinator.id
    db.session.commit()
    student_client.post(CASES, json=case(sample_mentorship.id))
    assert len(notices(coordinator)) == 1
    assert notices(iic_user) == []


def test_a_concern_from_the_mentor_names_them(mentor_client, sample_mentorship, iic_user):
    mentor_client.post(CASES, json=case(sample_mentorship.id, case_type="misconduct"))
    [notice] = notices(iic_user)
    assert notice.body.startswith("Sample Mentor has raised a concern in the mentorship")


def test_the_student_sees_their_case_is_open(student_client, sample_mentorship):
    student_client.post(CASES, json=case(sample_mentorship.id))
    assert student_client.get("/api/mentorships/me").get_json()["mentorship"]["case_open"] is True


def test_the_student_is_not_shown_a_concern_the_mentor_raised(student_client, mentor_client, sample_mentorship):
    mentor_client.post(CASES, json=case(sample_mentorship.id, case_type="misconduct"))
    assert student_client.get("/api/mentorships/me").get_json()["mentorship"]["case_open"] is False


def test_case_details_boundary_lengths_and_duplicate_open_case(student_client, sample_mentorship):
    too_short = student_client.post(CASES, json=case(sample_mentorship.id, details="  " + "x" * 29 + "  "))
    assert too_short.status_code == 422
    assert student_client.post(CASES, json=case(sample_mentorship.id, details="x" * 501)).status_code == 422

    opened = student_client.post(CASES, json=case(sample_mentorship.id, details="  " + "x" * 30 + "  "))
    assert opened.status_code == 201
    assert opened.get_json()["status"] == "under_review"
    assert student_client.post(CASES, json=case(sample_mentorship.id, details="y" * 500)).status_code == 409
