"""SCRUM-08: progress feedback from the student and the mentor (C10)."""

import pytest

FEEDBACK = "/api/feedback"


def feedback(mentorship_id, **overrides):
    return {"mentorship_id": mentorship_id, "progress_status": "some_progress", **overrides}


def test_a_student_reports_progress(student_client, sample_mentorship):
    response = student_client.post(FEEDBACK, json=feedback(sample_mentorship.id, comment="  Two sessions done.  "))
    assert response.status_code == 201
    body = response.get_json()
    assert body["mentorship_id"] == sample_mentorship.id
    assert body["progress_status"] == "some_progress"
    assert body["comment"] == "Two sessions done."
    assert body["checkpoint_number"] == 1
    assert body["author_side"] == "student"
    assert body["submitted_at"] is not None


def test_the_comment_is_optional(student_client, sample_mentorship):
    body = student_client.post(FEEDBACK, json=feedback(sample_mentorship.id)).get_json()
    assert body["comment"] is None


def test_the_mentor_reports_progress_separately(mentor_client, sample_mentorship):
    first = mentor_client.post(FEEDBACK, json=feedback(sample_mentorship.id, progress_status="no_progress"))
    assert first.status_code == 201
    body = mentor_client.post(
        FEEDBACK,
        json=feedback(sample_mentorship.id, progress_status="goal_met"),
    ).get_json()
    assert body["author_side"] == "mentor"
    assert body["checkpoint_number"] == 2


def test_each_report_increments_that_participants_checkpoint(student_client, sample_mentorship):
    student_client.post(FEEDBACK, json=feedback(sample_mentorship.id))
    second = student_client.post(FEEDBACK, json=feedback(sample_mentorship.id)).get_json()
    assert second["checkpoint_number"] == 2


def test_feedback_validates_its_fields(student_client, sample_mentorship):
    response = student_client.post(
        FEEDBACK,
        json={"mentorship_id": sample_mentorship.id, "progress_status": "great", "comment": "x" * 501},
    )
    assert response.status_code == 422
    assert set(response.get_json()["errors"]["json"]) >= {"progress_status", "comment"}


def test_feedback_for_an_unknown_mentorship_gets_404(student_client):
    assert student_client.post(FEEDBACK, json=feedback(9999)).status_code == 404


def test_an_outsider_cannot_report_progress(client, sample_mentorship, login_as):
    response = client.post(FEEDBACK, json=feedback(sample_mentorship.id), headers=login_as("mentor"))
    assert response.status_code == 403


def test_only_iic_can_read_feedback(student_client, mentor_client, iic_client, leadership_client, sample_mentorship):
    student_client.post(FEEDBACK, json=feedback(sample_mentorship.id, comment="Student note"))
    mentor_client.post(FEEDBACK, json=feedback(sample_mentorship.id, progress_status="goal_met", comment="Mentor note"))

    for other in (student_client, mentor_client, leadership_client):
        assert other.get(FEEDBACK).status_code == 403
        assert other.get(f"{FEEDBACK}/mentorships/{sample_mentorship.id}").status_code == 403

    all_res = iic_client.get(FEEDBACK)
    assert all_res.status_code == 200
    assert len(all_res.get_json()) == 2
    by_id = iic_client.get(f"{FEEDBACK}/mentorships/{sample_mentorship.id}")
    assert by_id.status_code == 200
    comments = {item["comment"] for item in by_id.get_json()}
    assert comments == {"Student note", "Mentor note"}
    assert iic_client.get(f"{FEEDBACK}/mentorships/9999").status_code == 404


def test_feedback_has_no_rating_field(student_client, sample_mentorship):
    bad = student_client.post(FEEDBACK, json={**feedback(sample_mentorship.id), "rating": 5})
    assert bad.status_code == 422
    assert "rating" in bad.get_json()["errors"]["json"]

    good = student_client.post(FEEDBACK, json=feedback(sample_mentorship.id))
    assert good.status_code == 201
    assert "rating" not in good.get_json()


def test_ended_mentorship_allows_feedback_while_pending_does_not(student_client, sample_mentorship):
    from app.extensions import db

    sample_mentorship.status = "ended_by_mentor"
    db.session.commit()
    assert student_client.post(FEEDBACK, json=feedback(sample_mentorship.id)).status_code == 201

    sample_mentorship.status = "pending"
    db.session.commit()
    assert student_client.post(FEEDBACK, json=feedback(sample_mentorship.id)).status_code == 409


def test_mentor_feedback_resolves_overdue_flag(mentor_client, iic_client, sample_mentorship):
    from datetime import UTC, datetime

    from app.monitoring import flags

    flags.raise_flag(sample_mentorship, flags.FEEDBACK_OVERDUE, now=datetime.now(UTC), rule="feedback_overdue")
    assert len(iic_client.get("/api/monitoring?flag=feedback_overdue").get_json()["rows"]) == 1

    assert mentor_client.post(FEEDBACK, json=feedback(sample_mentorship.id)).status_code == 201
    assert iic_client.get("/api/monitoring?flag=feedback_overdue").get_json()["rows"] == []


# ---------- SCRUM-132 (US-08) and SCRUM-138 (US-12): allowed values and visibility ----------


@pytest.mark.parametrize("status", ["no_progress", "some_progress", "goal_met"])
@pytest.mark.parametrize("role", ["student", "mentor"])
def test_each_allowed_progress_status_is_stored_for_either_participant(
    student_client, mentor_client, sample_mentorship, role, status
):
    from app.extensions import db
    from app.feedback.models import Feedback

    who = {"student": student_client, "mentor": mentor_client}[role]
    response = who.post(FEEDBACK, json=feedback(sample_mentorship.id, progress_status=status))
    assert response.status_code == 201
    assert response.get_json()["progress_status"] == status
    assert response.get_json()["author_side"] == role
    assert db.session.query(Feedback).one().progress_status == status


@pytest.mark.parametrize("value", ["", "great", "goal-met", "NO_PROGRESS", "goal_achieved", "5", 5])
def test_any_other_progress_status_is_refused(student_client, sample_mentorship, value):
    from app.extensions import db
    from app.feedback.models import Feedback

    response = student_client.post(FEEDBACK, json=feedback(sample_mentorship.id, progress_status=value))
    assert response.status_code == 422
    assert "progress_status" in response.get_json()["errors"]["json"]
    assert db.session.query(Feedback).count() == 0


def test_a_progress_status_is_required(student_client, sample_mentorship):
    response = student_client.post(FEEDBACK, json={"mentorship_id": sample_mentorship.id})
    assert response.status_code == 422
    assert "progress_status" in response.get_json()["errors"]["json"]


def test_feedback_has_no_numeric_or_star_rating_anywhere(student_client, mentor_client, iic_client, sample_mentorship):
    from app.feedback.models import Feedback

    assert set(Feedback.__table__.columns.keys()).isdisjoint({"rating", "stars", "score"})
    for field in ("rating", "stars", "score"):
        response = mentor_client.post(FEEDBACK, json={**feedback(sample_mentorship.id), field: 5})
        assert response.status_code == 422
        assert field in response.get_json()["errors"]["json"]

    student_client.post(FEEDBACK, json=feedback(sample_mentorship.id))
    for item in iic_client.get(FEEDBACK).get_json():
        assert {"rating", "stars", "score"}.isdisjoint(item)


def test_feedback_is_time_stamped_and_iic_reads_it_newest_first(
    student_client, mentor_client, iic_client, sample_mentorship
):
    from datetime import UTC, datetime, timedelta

    before = datetime.now(UTC)
    student_client.post(FEEDBACK, json=feedback(sample_mentorship.id, comment="Student view"))
    mentor_client.post(FEEDBACK, json=feedback(sample_mentorship.id, progress_status="goal_met", comment="Mentor view"))

    items = iic_client.get(FEEDBACK).get_json()
    assert [item["author_side"] for item in items] == ["mentor", "student"]
    for item in items:
        stamped = datetime.fromisoformat(item["submitted_at"])
        stamped = stamped if stamped.tzinfo else stamped.replace(tzinfo=UTC)
        assert before - timedelta(seconds=5) <= stamped <= datetime.now(UTC) + timedelta(seconds=5)


def test_comments_and_statuses_are_not_shown_to_anyone_but_iic(
    student_client, mentor_client, iic_client, sample_mentorship
):
    mid = sample_mentorship.id
    student_client.post(FEEDBACK, json=feedback(mid, comment="STUDENT-ONLY-COMMENT"))
    mentor_client.post(FEEDBACK, json=feedback(mid, progress_status="goal_met", comment="MENTOR-ONLY-COMMENT"))

    surfaces = [
        (student_client, "/api/mentorships/me"),
        (student_client, f"/api/mentorships/{mid}"),
        (student_client, f"/api/mentorships/{mid}/steps"),
        (mentor_client, f"/api/mentorships/{mid}"),
        (mentor_client, f"/api/mentors/mentorships/{mid}"),
        (mentor_client, "/api/mentors/me/dashboard"),
    ]
    for viewer, path in surfaces:
        response = viewer.get(path)
        assert response.status_code == 200
        text = response.get_data(as_text=True)
        assert "ONLY-COMMENT" not in text
        assert "progress_status" not in text

    comments = {item["comment"] for item in iic_client.get(FEEDBACK).get_json()}
    assert comments == {"STUDENT-ONLY-COMMENT", "MENTOR-ONLY-COMMENT"}


def test_feedback_needs_a_login(client, sample_mentorship):
    assert client.post(FEEDBACK, json=feedback(sample_mentorship.id)).status_code == 401
    assert client.get(FEEDBACK).status_code == 401
    assert client.get(f"{FEEDBACK}/mentorships/{sample_mentorship.id}").status_code == 401


def test_iic_can_filter_feedback_by_mentorship(
    client, login_as, student_client, iic_client, sample_mentorship, other_mentorship
):
    student_client.post(FEEDBACK, json=feedback(sample_mentorship.id, comment="First mentorship"))
    other_student = other_mentorship.problem.student.user
    response = client.post(
        FEEDBACK,
        json=feedback(other_mentorship.id, comment="Second mentorship"),
        headers=login_as(user=other_student),
    )
    assert response.status_code == 201

    assert len(iic_client.get(FEEDBACK).get_json()) == 2
    only_first = iic_client.get(FEEDBACK, query_string={"mentorship_id": sample_mentorship.id}).get_json()
    assert [item["comment"] for item in only_first] == ["First mentorship"]
    only_second = iic_client.get(f"{FEEDBACK}/mentorships/{other_mentorship.id}").get_json()
    assert [item["comment"] for item in only_second] == ["Second mentorship"]
    assert iic_client.get(FEEDBACK, query_string={"mentorship_id": 9999}).status_code == 404


def test_the_student_and_mentor_of_another_mentorship_cannot_report_progress(
    client, login_as, sample_mentorship, other_mentorship
):
    for outsider in (other_mentorship.problem.student.user, other_mentorship.mentor.user):
        response = client.post(FEEDBACK, json=feedback(sample_mentorship.id), headers=login_as(user=outsider))
        assert response.status_code == 403


@pytest.mark.parametrize(("status", "allowed"), [("ended_by_iic", True), ("expired", False), ("withdrawn", False)])
def test_feedback_is_allowed_only_while_active_or_just_ended(student_client, sample_mentorship, status, allowed):
    from app.extensions import db

    sample_mentorship.status = status
    db.session.commit()
    response = student_client.post(FEEDBACK, json=feedback(sample_mentorship.id))
    assert response.status_code == (201 if allowed else 409)


def test_both_participants_can_still_report_after_the_mentor_ends_the_mentorship(
    student_client, mentor_client, iic_client, sample_mentorship
):
    ended = mentor_client.post(
        f"/api/mentors/mentorships/{sample_mentorship.id}/end", json={"reason": "Goal achieved"}
    )
    assert ended.status_code == 200

    met = feedback(sample_mentorship.id, progress_status="goal_met")
    assert student_client.post(FEEDBACK, json=met).status_code == 201
    assert mentor_client.post(FEEDBACK, json=met).status_code == 201
    assert len(iic_client.get(f"{FEEDBACK}/mentorships/{sample_mentorship.id}").get_json()) == 2


def test_student_feedback_does_not_resolve_the_overdue_flag(student_client, iic_client, sample_mentorship):
    from datetime import UTC, datetime

    from app.extensions import db
    from app.monitoring import flags

    flags.raise_flag(sample_mentorship, flags.FEEDBACK_OVERDUE, now=datetime.now(UTC), rule="feedback_overdue")
    db.session.commit()

    assert student_client.post(FEEDBACK, json=feedback(sample_mentorship.id)).status_code == 201
    assert len(iic_client.get("/api/monitoring?flag=feedback_overdue").get_json()["rows"]) == 1
