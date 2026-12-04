"""I8 feedback summary (US-24): a short summary of both sides' feedback and the session pattern, for IIC.

Only the feedback (who gave it, when, the progress reported and the comment, with personal details
removed) and the session dates go to the model: no names, and sessions never record what was said.
There is no rule-based summary: when the model can't answer, IIC gets a 503 and reads the feedback,
which the review page always shows.
"""

from flask_smorest import abort

from ..extensions import db
from ..feedback.models import Feedback
from ..mentorships.access import participant_side
from ..mentorships.models import Mentorship
from ..models import as_utc
from .services import MODEL, ask, parse_json, redact

SUMMARY_MAX = 1000  # characters

SYSTEM = (
    "You help the coordinator of a university mentoring programme review one mentorship between a "
    "student and a volunteer mentor. You get the progress feedback both sides gave (who gave it, when, "
    "the progress they reported and their comment) and the dates of their sessions. Write a short, "
    "neutral summary in 2 to 4 sentences: how each side sees progress, whether they agree, and the "
    'session pattern, such as regular sessions or a long gap. Say "the student" and "the mentor". Use '
    "only the information given: never guess what was discussed in a session, and never recommend an "
    "action.\n"
    'Reply with JSON only, in this form: {"summary": "..."}'
)

PROGRESS = {"no_progress": "no progress", "some_progress": "some progress", "goal_met": "goal met"}
UNAVAILABLE = (
    "The AI summary isn't available right now: the model is busy or not set up. The feedback below is "
    "complete; try again in a few minutes."
)


def _day(moment) -> str:
    return as_utc(moment).date().isoformat()


def _prompt(mentorship: Mentorship, feedback: list[Feedback]) -> str:
    lines = ["Feedback, oldest first:"]
    for item in feedback:
        side = participant_side(mentorship, item.author)
        comment = redact(" ".join(item.comments.split())) if item.comments else "no comment"
        progress = PROGRESS.get(item.progress_status, item.progress_status)
        lines.append(f"- {_day(item.submitted_at)}, {side}, {progress}: {comment}")
    lines += ["", "Sessions:"]
    sessions = sorted(mentorship.sessions, key=lambda s: as_utc(s.held_at or s.planned_at or s.created_at))
    lines += [f"- {_day(s.held_at or s.planned_at or s.created_at)}, {s.status}" for s in sessions] or ["- none yet"]
    return "\n".join(lines)


def _checked(reply: dict) -> str:
    summary = reply.get("summary")
    if not isinstance(summary, str) or not summary.strip():
        raise ValueError("no summary")
    return " ".join(summary.split())[:SUMMARY_MAX]


def summarise(mentorship_id: int) -> dict:
    mentorship = db.session.get(Mentorship, mentorship_id)
    if mentorship is None:
        abort(404, message=f"No mentorship with ID {mentorship_id}.")
    feedback = sorted(mentorship.feedbacks, key=lambda item: (as_utc(item.submitted_at), item.id))
    if not feedback:
        abort(409, message="There is no feedback to summarise yet.")
    summary, source = ask(
        SYSTEM, _prompt(mentorship, feedback), parse=lambda reply: _checked(parse_json(reply)), fallback=lambda: None
    )
    if source != MODEL:
        abort(503, message=UNAVAILABLE)
    return {"summary": summary, "feedback_count": len(feedback)}
