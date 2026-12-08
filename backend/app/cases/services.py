"""C8 business rules for change, end and concern cases (US-07). IIC decides (US-18).

A student asks IIC to change their mentor or end the mentorship; either participant can raise a
concern (case type "misconduct"). The mentorship stays active while the case is open, and the other
participant is not told until IIC decides (Milestone 2 design, C8).

IIC reads the case, records the other participant's side, and decides with a reason: no change,
reassign, end the mentorship, or remove the mentor. A concern never removes a mentor by itself:
removal is a coordinator's decision, taken only after hearing the mentor. Both participants are
told the outcome, and the decision is in the audit log.
"""

from flask_smorest import abort
from sqlalchemy import and_, or_

from ..audit import services as audit
from ..audit.models import AuditLog
from ..auth.models import User
from ..auth.services import display_name
from ..extensions import db
from ..mentors.models import REMOVED, Mentor
from ..mentorships.access import coordinators, participant_side
from ..mentorships.models import Mentorship
from ..mentorships.services import end_by_iic
from ..models import utcnow
from ..monitoring.services import serialize_row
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
    kind = {"change": "a change", "end": "an end", "misconduct": "a concern"}.get(case_type, f"a {case_type}")
    audit.record("open_case", "case", case.id, actor=user, details=f"Opened {kind} case.")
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


# IIC's decisions, as the audit log names them, and what both participants are told.
DECISION_LABELS = {
    "no_change": "No change",
    "reassign": "Reassign",
    "end_mentorship": "End the mentorship",
    "remove_mentor": "Remove the mentor",
}
OUTCOMES = {
    "no_change": "The mentorship continues as it is.",
    "reassign": "The mentorship has ended, and IIC will find the student a new mentor.",
    "end_mentorship": "The mentorship has ended.",
    "remove_mentor": (
        "{mentor} is no longer a mentor on the platform, so the mentorship has ended. IIC will find the "
        "student a new mentor."
    ),
}


def get_case(case_id: int) -> CaseRecord:
    case = db.session.get(CaseRecord, case_id)
    if case is None:
        abort(404, message=f"No case with ID {case_id}.")
    return case


def reporter_side(case: CaseRecord) -> str:
    return "student" if case.reporter_user_id == case.mentorship.problem.student.user_id else "mentor"


def _undecided(case: CaseRecord) -> None:
    if case.status != "under_review":
        abort(409, message="IIC has already decided this case.")


def record_response(case_id: int, text: str, *, actor: User) -> CaseRecord:
    """IIC writes down the other participant's side, after speaking to them (US-18)."""
    case = get_case(case_id)
    _undecided(case)
    other = "mentor" if reporter_side(case) == "student" else "student"
    case.other_party_response = text
    # What they said stays on the case; the log notes only that it was recorded.
    audit.record("record_case_response", "case", case.id, actor=actor, details=f"Recorded the {other}'s side.")
    db.session.commit()
    return case


def decide(case_id: int, decision: str, reason: str, *, actor: User) -> CaseRecord:
    """IIC decides a case with a reason. The consequences follow at once, and both participants are told."""
    case = get_case(case_id)
    _undecided(case)
    mentorship: Mentorship = case.mentorship
    if decision == "remove_mentor":
        if case.case_type != "misconduct":
            abort(409, message="A mentor can be removed only over a concern, not over a change or end request.")
        if not case.other_party_response:
            abort(409, message="Record the mentor's side before removing them.")
    elif decision != "no_change" and mentorship.status != "active":
        abort(409, message="This mentorship has already ended. Decide on no change, or on removing the mentor.")

    problem, student, mentor = mentorship.problem, mentorship.problem.student, mentorship.mentor
    if decision == "reassign":
        end_by_iic(
            mentorship,
            reason="IIC granted a change of mentor.",
            details=f"Ended by case {case.id}: IIC will find {student.name} a new mentor.",
            actor=actor,
        )
        problem.status = "reassignment_needed"
        problem.close_reason = reason  # shown in IIC's queue as the reason to reassign
    elif decision == "end_mentorship":
        end_by_iic(mentorship, reason="IIC ended the mentorship.", details=f"Ended by case {case.id}.", actor=actor)
        problem.status = "closed"
        problem.closed_at = utcnow()
        problem.close_reason = reason
    elif decision == "remove_mentor":
        _remove_mentor(mentor, case, reason=reason, actor=actor)

    case.status = "decided"
    case.decision = decision
    case.decision_reason = reason
    case.decided_by_user_id = actor.id
    case.resolved_at = utcnow()
    audit.record("decide_case", "case", case.id, actor=actor, details=f"{DECISION_LABELS[decision]}: {reason}")
    outcome = OUTCOMES[decision].format(mentor=mentor.name)
    for person, link in ((student, "/student"), (mentor, "/mentor")):
        if person.user is not None:
            notifications.notify(
                person.user,
                "case_decided",
                link=link,
                name=person.name,
                student_name=student.name,
                mentor_name=mentor.name,
                outcome=outcome,
                reason=reason,
            )
    db.session.commit()
    return case


def _remove_mentor(mentor: Mentor, case: CaseRecord, *, reason: str, actor: User) -> None:
    """Take the mentor out of the pool, and return every student they mentor, or were assigned, to IIC's queue."""
    mentor.verification_status = REMOVED  # never recommended or assigned again (mentors.assignable_mentors)
    mentor.available = False
    audit.record("remove_mentor", "mentor", mentor.id, actor=actor, details=f"Removed by case {case.id}: {reason}")
    current = [m for m in mentor.mentorships if m.status in ("active", "pending")]
    for mentorship in current:
        end_by_iic(
            mentorship,
            reason="IIC removed the mentor.",
            details=f"Ended because {mentor.name} was removed (case {case.id}).",
            actor=actor,
        )
        problem = mentorship.problem
        problem.status = "reassignment_needed"
        if mentorship.id == case.mentorship_id:
            problem.close_reason = reason
            continue  # this student hears the decision itself
        problem.close_reason = f"{mentor.name} was removed from the mentor pool."
        if problem.student.user is not None:
            notifications.notify(
                problem.student.user,
                "finding_new_mentor",
                link="/student",
                student_name=problem.student.name,
                title=problem.title,
                reason="your mentor is no longer available.",
            )


def history(case: CaseRecord) -> list[AuditLog]:
    """The case's and its mentorship's audit entries, newest first."""
    return (
        audit.entries()
        .filter(
            or_(
                and_(AuditLog.entity_type == "case", AuditLog.entity_id == case.id),
                and_(AuditLog.entity_type == "mentorship", AuditLog.entity_id == case.mentorship_id),
            )
        )
        .all()
    )


def serialize_detail(case: CaseRecord) -> dict:
    """Everything IIC needs on the case page: both sides, the mentorship at a glance, and the history."""
    mentorship = case.mentorship
    return {
        **serialize_case(case),
        "reporter": reporter_side(case),
        "student": mentorship.problem.student.name,
        "mentor": mentorship.mentor.name,
        "other_party_response": case.other_party_response,
        "decided_by": display_name(case.decided_by),
        "mentorship": serialize_row(mentorship),
        "history": history(case),
    }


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
