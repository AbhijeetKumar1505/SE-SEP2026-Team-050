"""Who may act on a mentorship (its student or its mentor), and who at IIC looks after it."""

from flask_smorest import abort
from sqlalchemy import select

from ..auth.models import IIC, Role, User, user_role
from ..extensions import db
from .models import Mentorship


def participant_side(mentorship: Mentorship, user: User) -> str:
    """Return "student" or "mentor" for a participant; 403 for anyone else."""
    if mentorship.problem.student.user_id == user.id:
        return "student"
    if mentorship.mentor.user_id == user.id:
        return "mentor"
    abort(403, message="You are not part of this mentorship.")


def require_participant_or_iic(mentorship: Mentorship, user: User) -> str:
    """Return "student", "mentor", or "iic"; 403 for anyone else."""
    if mentorship.problem.student.user_id == user.id:
        return "student"
    if mentorship.mentor.user_id == user.id:
        return "mentor"
    if IIC in user.role_names:
        return IIC
    abort(403, message="You are not part of this mentorship.")


def coordinators(mentorship: Mentorship) -> list[User]:
    """Who at IIC hears about a mentorship: the coordinator who assigned the mentor, or else every IIC user."""
    if mentorship.assigned_by is not None:
        return [mentorship.assigned_by]
    iic = select(user_role.c.user_id).join(Role, Role.id == user_role.c.role_id).where(Role.name == IIC)
    return db.session.query(User).filter(User.id.in_(iic)).order_by(User.id).all()
