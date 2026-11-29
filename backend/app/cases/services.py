"""C8 business rules for change, end and concern cases (US-07). IIC decides (US-18).

A student asks IIC to change their mentor or end the mentorship; either participant can raise a
concern (case type "misconduct"). The mentorship stays active while the case is open, and the other
participant is not told until IIC decides (Milestone 2 design, C8).
"""

from flask_smorest import abort

from ..audit import services as audit
from ..auth.models import User
from ..extensions import db
from ..mentorships.access import coordinators, participant_side
from ..mentorships.models import Mentorship
from ..notifications import services as notifications
from .models import CaseRecord

# Case types only the student can open. A mentor who wants to stop ends the mentorship themselves (C7).
STUDENT_ONLY = {"change", "end"}

# How the notice to IIC describes each case type.
REQUESTS = {
    "change": "asked for a different mentor",
    "end": "asked to end the mentorship",
    "misconduct": "raised a concern",
}


def open_case(mentorship_id: int, values: dict, *, user: User) -> CaseRecord:
    mentorship = db.session.get(Mentorship, mentorship_id)
    if mentorship is None:
        abort(404, message=f"No mentorship with ID {mentorship_id}.")
    side = participant_side(mentorship, user)
    case_type = values["case_type"]
    if side == "mentor" and case_type in STUDENT_ONLY:
        abort(
            403,
            message="Only the student can ask IIC for this. To stop mentoring, end the mentorship with a reason.",
        )
    if mentorship.status != "active":
        abort(409, message="This mentorship is not active, so IIC cannot review a case about it.")
    already_open = (
        db.session.query(CaseRecord.id)
        .filter(CaseRecord.mentorship_id == mentorship.id, CaseRecord.status == "under_review")
        .first()
    )
    if already_open:
        abort(409, message="A case about this mentorship is already with IIC.")
    case = CaseRecord(
        mentorship_id=mentorship.id,
        reporter_user_id=user.id,
        case_type=case_type,
        status="under_review",
        details=values["details"],
    )
    db.session.add(case)
    db.session.flush()
    audit.record("open_case", "case", case.id, actor=user, details=f"Opened a {case_type} case.")
    student, mentor = mentorship.problem.student, mentorship.mentor
    for coordinator in coordinators(mentorship):
        notifications.notify(
            coordinator,
            "case_opened",
            link=f"/iic/cases/{case.id}",
            reporter_name=student.name if side == "student" else mentor.name,
            request=REQUESTS[case_type],
            student_name=student.name,
            mentor_name=mentor.name,
        )
    db.session.commit()
    return case


def serialize_case(case: CaseRecord) -> dict:
    return {
        "id": case.id,
        "mentorship_id": case.mentorship_id,
        "case_type": case.case_type,
        "status": case.status,
        "details": case.details,
        "decision": case.decision,
        "decision_reason": case.decision_reason,
        "opened_at": case.opened_at,
        "resolved_at": case.resolved_at,
    }
