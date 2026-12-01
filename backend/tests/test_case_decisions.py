"""US-18 (SCRUM-145, tests for SCRUM-147): IIC reads a case, records the other side, and decides (C8)."""

import pytest

from app.audit.models import AuditLog
from app.auth.models import IIC, MENTOR, STUDENT
from app.cases.models import CaseRecord
from app.extensions import db
from app.mentors.models import REMOVED
from app.mentors.services import assignable_mentors
from app.mentorships.models import Mentorship
from app.monitoring.models import MonitoringFlag
from app.notifications.models import Notification
from app.problems.models import Problem
from app.students.models import Student

DETAILS = "The sessions are not covering the technical depth I asked for."
REASON = "Their schedules no longer overlap, so a new mentor suits the student better."


def url(case_id, action=""):
    return f"/api/cases/{case_id}{action}"


@pytest.fixture
def open_case(sample_mentorship, student_user, mentor_user):
    """A case about sample_mentorship, raised by the student (or the mentor) as if through POST /api/cases."""

    def make(case_type="change", by="student"):
        case = CaseRecord(
            mentorship_id=sample_mentorship.id,
            reporter_user_id=(student_user if by == "student" else mentor_user).id,
            case_type=case_type,
            details=DETAILS,
        )
        db.session.add(case)
        db.session.commit()
        return case

    return make


@pytest.fixture
def other_mentorship(make_user, sample_mentor):
    """Another student of sample_mentor: active, or still waiting for the mentor's answer."""

    def make(name, status="active"):
        user = make_user(STUDENT)
        student = Student(user_id=user.id, student_number=f"23F{user.id:07d}", name=name)
        problem = Problem(
            student=student,
            title=f"{name}'s problem",
            description="x" * 40,
            status="mentor_assigned" if status == "active" else "awaiting_mentor",
        )
        mentorship = Mentorship(problem=problem, mentor=sample_mentor, status=status)
        db.session.add_all([student, problem, mentorship])
        db.session.commit()
        return mentorship

    return make


def notices(user):
    return db.session.query(Notification).filter_by(recipient_user_id=user.id).order_by(Notification.id).all()


def decide(iic_client, case, decision, reason=REASON):
    return iic_client.post(url(case.id, "/decide"), json={"decision": decision, "reason": reason})


def respond(iic_client, case, text="The mentor says they were travelling and can move to weekends."):
    return iic_client.put(url(case.id, "/response"), json={"text": text})


# Reading a case


def test_only_iic_can_read_or_decide_a_case(client, login_as, open_case):
    case = open_case()
    assert client.get(url(case.id)).status_code == 401
    for role in (STUDENT, MENTOR):
        headers = login_as(role)
        assert client.get(url(case.id), headers=headers).status_code == 403
        assert client.put(url(case.id, "/response"), json={"text": "x"}, headers=headers).status_code == 403
        decision = {"decision": "no_change", "reason": REASON}
        assert client.post(url(case.id, "/decide"), json=decision, headers=headers).status_code == 403
    assert client.get(url(case.id), headers=login_as(IIC)).status_code == 200


def test_an_unknown_case_gets_404(iic_client):
    assert iic_client.get(url(9999)).status_code == 404
    assert respond(iic_client, CaseRecord(id=9999)).status_code == 404
    assert iic_client.post(url(9999, "/decide"), json={"decision": "no_change", "reason": REASON}).status_code == 404


def test_iic_sees_the_submission_the_mentorship_and_the_history(iic_client, student_client, sample_mentorship):
    opened = student_client.post(
        "/api/cases", json={"mentorship_id": sample_mentorship.id, "case_type": "change", "details": DETAILS}
    )
    case_id = opened.get_json()["id"]
    db.session.add(MonitoringFlag(mentorship_id=sample_mentorship.id, flag_type="inactive"))
    db.session.commit()

    body = iic_client.get(url(case_id)).get_json()
    assert {key: body[key] for key in ("case_type", "status", "details", "reporter", "student", "mentor")} == {
        "case_type": "change",
        "status": "under_review",
        "details": DETAILS,
        "reporter": "student",
        "student": "Sample Student",
        "mentor": "Sample Mentor",
    }
    assert (body["other_party_response"], body["decision"], body["decided_by"]) == (None, None, None)
    assert body["mentorship"]["id"] == sample_mentorship.id
    assert body["mentorship"]["flags"] == ["inactive"]
    assert body["mentorship"]["case_id"] == case_id
    [opened_entry] = [e for e in body["history"] if e["action"] == "open_case"]
    assert (opened_entry["entity_type"], opened_entry["entity_id"]) == ("case", case_id)


def test_the_history_has_the_case_and_the_mentorship_newest_first(iic_client, open_case, sample_mentorship, iic_user):
    from app.audit import services as audit

    case = open_case()
    audit.record("raise_flag", "mentorship", sample_mentorship.id, actor=None, details="Inactive raised.")
    audit.record("open_case", "case", case.id, actor=iic_user, details="Opened a change case.")
    audit.record("verify_mentor", "mentor", sample_mentorship.mentor_id, actor=iic_user)  # not about this case
    db.session.commit()
    history = iic_client.get(url(case.id)).get_json()["history"]
    assert [entry["action"] for entry in history] == ["open_case", "raise_flag"]


def test_a_concern_from_the_mentor_says_so(iic_client, open_case):
    case = open_case("misconduct", by="mentor")
    assert iic_client.get(url(case.id)).get_json()["reporter"] == "mentor"


# Recording the other side


def test_iic_records_the_other_side(iic_client, open_case):
    case = open_case()
    response = respond(iic_client, case, "  The mentor says they were travelling.  ")
    assert response.status_code == 200
    assert response.get_json()["other_party_response"] == "The mentor says they were travelling."
    assert respond(iic_client, case, "Spoke again: they can meet on weekends.").get_json()["other_party_response"] == (
        "Spoke again: they can meet on weekends."
    )
    entries = db.session.query(AuditLog).filter_by(action="record_case_response").all()
    assert [entry.details for entry in entries] == ["Recorded the mentor's side."] * 2  # not what was said


def test_for_a_mentors_concern_the_students_side_is_recorded(iic_client, open_case):
    respond(iic_client, open_case("misconduct", by="mentor"))
    assert db.session.query(AuditLog).filter_by(action="record_case_response").one().details == (
        "Recorded the student's side."
    )


@pytest.mark.parametrize("text", ["", "   ", "x" * 1001])
def test_the_other_side_needs_1_to_1000_characters(iic_client, open_case, text):
    response = respond(iic_client, open_case(), text)
    assert response.status_code == 422
    assert response.get_json()["errors"]["json"]["text"] == ["Write the other side in 1 to 1000 characters."]


# Deciding: what every decision needs


@pytest.mark.parametrize(
    ("values", "field"),
    [
        ({"decision": "no_change"}, "reason"),
        ({"decision": "no_change", "reason": "Too short"}, "reason"),
        ({"decision": "no_change", "reason": "   Too short   "}, "reason"),
        ({"decision": "no_change", "reason": "x" * 501}, "reason"),
        ({"decision": "close", "reason": REASON}, "decision"),
    ],
)
def test_a_decision_needs_a_known_decision_and_a_reason(iic_client, open_case, values, field):
    case = open_case()
    response = iic_client.post(url(case.id, "/decide"), json=values)
    assert response.status_code == 422
    assert set(response.get_json()["errors"]["json"]) == {field}
    assert db.session.get(CaseRecord, case.id).status == "under_review"


def test_the_decision_coordinator_and_time_are_logged(iic_client, open_case, iic_user):
    case = open_case()
    body = decide(iic_client, case, "no_change").get_json()
    assert (body["status"], body["decision"], body["decision_reason"]) == ("decided", "no_change", REASON)
    assert body["decided_by"] == iic_user.email.split("@")[0]
    assert body["resolved_at"] is not None
    entry = db.session.query(AuditLog).filter_by(action="decide_case").one()
    assert (entry.entity_type, entry.entity_id, entry.actor_user_id) == ("case", case.id, iic_user.id)
    assert entry.details == f"No change: {REASON}"
    assert entry.created_at is not None


def test_a_case_is_decided_once(iic_client, open_case):
    case = open_case()
    assert decide(iic_client, case, "no_change").status_code == 200
    for response in (decide(iic_client, case, "reassign"), respond(iic_client, case)):
        assert response.status_code == 409
        assert response.get_json()["message"] == "IIC has already decided this case."


def test_both_participants_are_told_the_outcome(iic_client, open_case, student_user, mentor_user, iic_user):
    decide(iic_client, open_case(), "no_change")
    for user, link in ((student_user, "/student"), (mentor_user, "/mentor")):
        [notice] = notices(user)
        assert notice.subject == "IIC's decision about your mentorship"
        assert "The mentorship continues as it is." in notice.body
        assert notice.body.endswith(f"IIC's reason: {REASON}")
        assert DETAILS not in notice.body
        assert notice.link == link
    assert notices(iic_user) == []


# Deciding: each decision


def test_no_change_keeps_the_mentorship(iic_client, student_client, open_case, sample_mentorship):
    decide(iic_client, open_case(), "no_change")
    db.session.refresh(sample_mentorship)
    assert (sample_mentorship.status, sample_mentorship.problem.status) == ("active", "mentor_assigned")
    assert student_client.get("/api/mentorships/me").get_json()["mentorship"]["case_open"] is False


def test_reassign_returns_the_problem_to_the_queue(iic_client, student_client, open_case, sample_mentorship):
    db.session.add(MonitoringFlag(mentorship_id=sample_mentorship.id, flag_type="inactive"))
    db.session.commit()
    decide(iic_client, open_case(), "reassign")
    db.session.refresh(sample_mentorship)
    assert sample_mentorship.status == "ended_by_iic"
    assert sample_mentorship.ended_at is not None
    assert sample_mentorship.end_reason == "IIC granted a change of mentor."
    assert [flag.status for flag in sample_mentorship.monitoring_flags] == ["resolved"]
    problem = sample_mentorship.problem
    assert (problem.status, problem.close_reason) == ("reassignment_needed", REASON)
    assert student_client.get("/api/mentorships/me").get_json()["mentorship"] is None
    [queued] = [p for p in iic_client.get("/api/problems/queue").get_json()["problems"] if p["id"] == problem.id]
    assert queued["reassign_reason"] == REASON


def test_end_mentorship_ends_it_and_closes_the_problem(iic_client, open_case, sample_mentorship, student_user):
    decide(iic_client, open_case("end"), "end_mentorship")
    db.session.refresh(sample_mentorship)
    assert sample_mentorship.status == "ended_by_iic"
    problem = sample_mentorship.problem
    assert (problem.status, problem.close_reason) == ("closed", REASON)
    assert problem.closed_at is not None
    assert "The mentorship has ended." in notices(student_user)[0].body


@pytest.mark.parametrize("decision", ["reassign", "end_mentorship"])
def test_an_ended_mentorship_can_only_be_left_as_it_is(iic_client, open_case, sample_mentorship, decision):
    case = open_case()
    sample_mentorship.status = "ended_by_iic"
    db.session.commit()
    response = decide(iic_client, case, decision)
    assert response.status_code == 409
    assert response.get_json()["message"].startswith("This mentorship has already ended.")
    assert decide(iic_client, case, "no_change").status_code == 200


# Removing a mentor


def test_a_concern_never_removes_the_mentor_by_itself(student_client, sample_mentorship, sample_mentor):
    payload = {"mentorship_id": sample_mentorship.id, "case_type": "misconduct", "details": DETAILS}
    assert student_client.post("/api/cases", json=payload).status_code == 201
    db.session.refresh(sample_mentor)
    assert sample_mentor.verification_status == "active"
    assert sample_mentorship.status == "active"


def test_removal_is_only_for_a_concern(iic_client, open_case):
    response = decide(iic_client, open_case("change"), "remove_mentor")
    assert response.status_code == 409
    assert response.get_json()["message"] == (
        "A mentor can be removed only over a concern, not over a change or end request."
    )


def test_removal_needs_the_mentors_side_first(iic_client, open_case, sample_mentor):
    case = open_case("misconduct")
    response = decide(iic_client, case, "remove_mentor")
    assert response.status_code == 409
    assert response.get_json()["message"] == "Record the mentor's side before removing them."
    respond(iic_client, case)
    assert decide(iic_client, case, "remove_mentor").status_code == 200


def test_a_removed_mentor_leaves_the_pool_and_their_students_return_to_the_queue(
    iic_client, open_case, other_mentorship, sample_mentorship, sample_mentor, student_user, mentor_user
):
    other = other_mentorship("Other Student")
    waiting = other_mentorship("Waiting Student", status="pending")
    case = open_case("misconduct")
    respond(iic_client, case)
    body = decide(iic_client, case, "remove_mentor").get_json()
    assert body["decision"] == "remove_mentor"

    db.session.refresh(sample_mentor)
    assert (sample_mentor.verification_status, sample_mentor.available) == (REMOVED, False)
    assert sample_mentor not in assignable_mentors().all()  # never recommended or assigned again
    assert [m.status for m in (sample_mentorship, other, waiting)] == ["ended_by_iic"] * 3
    assert db.session.query(Mentorship).filter_by(mentor_id=sample_mentor.id, status="active").count() == 0

    assert [m.problem.status for m in (sample_mentorship, other, waiting)] == ["reassignment_needed"] * 3
    assert sample_mentorship.problem.close_reason == REASON
    assert other.problem.close_reason == "Sample Mentor was removed from the mentor pool."
    for student in (other.problem.student, waiting.problem.student):
        [notice] = notices(student.user)
        assert notice.subject == "IIC is finding you another mentor"
        assert "your mentor is no longer available." in notice.body
    # The participants of the case hear the decision itself, once.
    assert [n.subject for n in notices(student_user)] == ["IIC's decision about your mentorship"]
    assert "Sample Mentor is no longer a mentor on the platform" in notices(mentor_user)[0].body

    entry = db.session.query(AuditLog).filter_by(action="remove_mentor").one()
    assert (entry.entity_type, entry.entity_id) == ("mentor", sample_mentor.id)


def test_removed_mentor_is_excluded_from_recommendations_and_assignment(
    iic_client, open_case, sample_mentorship, sample_mentor, sample_problem
):
    from app.settings.models import TopicTag

    tag = db.session.query(TopicTag).first()
    sample_mentor.tags = [tag]
    sample_problem.tags = [tag]
    db.session.commit()

    case = open_case("misconduct")
    respond(iic_client, case)
    assert decide(iic_client, case, "remove_mentor").status_code == 200

    recs = iic_client.get(f"/api/matching/problems/{sample_problem.id}/recommendations")
    assert recs.status_code == 200
    assert [m["id"] for m in recs.get_json()] == []

    eligible = iic_client.get(f"/api/matching/problems/{sample_problem.id}/eligible-mentors")
    assert eligible.status_code == 200
    assert [m["id"] for m in eligible.get_json()] == []

    assign = iic_client.post(f"/api/problems/{sample_problem.id}/assign", json={"mentor_id": sample_mentor.id})
    assert assign.status_code == 409
