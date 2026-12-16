"""Suggested next steps (SCRUM-190, US-06): ideas for a mentorship's shared next-steps checklist.

Proposes up to MAX_STEPS short steps from the mentorship's goal, its problem (topic tags, description
and the outcome the student wants) and the steps already on the list, like the problem coach (US-22).
Nothing is saved here: a participant adds the steps they want with the usual add-step endpoint.

Sessions record no content (US-11), so none is sent. Emails, roll numbers and phone numbers are
removed from the free text first, and no names are sent.
"""

from flask_smorest import abort

from ..auth.models import User
from ..mentorships.models import Mentorship
from ..mentorships.services import get_participant_mentorship, load_steps
from .services import ask, parse_json, redact

MAX_STEPS = 4
STEP_MAX = 200  # characters: the add-step form's limit

# The rules: a step that suits each group of IIC's topic tags. {tags} is the problem's tags in that group.
GROUP_STEPS = {
    "Career direction": "List two or three roles you're considering, and what you want to find out about each.",
    "Jobs and internships": "Shortlist five openings to apply for, and ask your mentor to review your resume for them.",
    "Technical skills": "Pick a small project that uses {tags}, and agree its scope with your mentor.",
    "Higher studies and research": "List the programmes or labs you're considering, with their deadlines.",
    "Courses and academics": "Write down the topics you're stuck on, and bring them to your next session.",
    "Projects": "Break the project into milestones, each with a date.",
    "Entrepreneurship": "Write a one-page note on the problem you're solving and who it's for.",
}
NO_GOAL = "Agree on the goal of the mentorship, and write it in one sentence."
GENERAL_STEPS = [
    "Agree on a date for your next session.",
    "Note what you've finished since your last session, to share at the next one.",
]

SYSTEM = (
    "You help a university student in India and their volunteer mentor plan what to do next. You never "
    "answer the student's problem itself.\n"
    f"Suggest up to {MAX_STEPS} next steps the student can take in the next week or two, towards the goal "
    'of the mentorship. Each is one short sentence that starts with a verb, for example "Shortlist five '
    "internships to apply for.\" Don't repeat or reword a step that is already on the list, whether it is "
    "done or not, and build on the steps that are done. Use only the information given.\n"
    'Reply with JSON only, in this form: {"steps": ["..."]}'
)


def _join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _key(text: str) -> str:
    return " ".join(text.lower().split()).rstrip(".")


def _new_only(candidates: list[str], existing: list[dict]) -> list[str]:
    """Each step once, short enough for the checklist, and none already on it."""
    seen = {_key(step["text"]) for step in existing}
    kept = []
    for text in candidates:
        text = " ".join(text.split())[:STEP_MAX]
        if text and _key(text) not in seen:
            seen.add(_key(text))
            kept.append(text)
    return kept[:MAX_STEPS]


def rule_steps(mentorship: Mentorship, existing: list[dict]) -> list[str]:
    """The rules: the goal first if there is none, a step for each group of the problem's tags, then
    steps that suit any mentorship."""
    groups: dict[str, list[str]] = {}
    for tag in sorted(mentorship.problem.tags, key=lambda tag: tag.name):
        template = GROUP_STEPS.get(tag.category or "")
        if template:
            groups.setdefault(template, []).append(tag.name)
    candidates = [] if (mentorship.goal or "").strip() else [NO_GOAL]
    candidates += [template.format(tags=_join(names)) for template, names in groups.items()]
    return _new_only(candidates + GENERAL_STEPS, existing)


def _prompt(mentorship: Mentorship, existing: list[dict]) -> str:
    problem = mentorship.problem
    goal = (mentorship.goal or "").strip()
    outcome = (problem.desired_outcome or "").strip()
    lines = [
        f"Goal of the mentorship: {redact(goal) if goal else 'not written yet'}",
        f"Problem topic tags: {', '.join(sorted(tag.name for tag in problem.tags)) or 'none'}",
        f"The student's problem: {redact(problem.description.strip())}",
        f"The outcome the student wants: {redact(outcome) if outcome else 'not stated'}",
        "Steps already on the list:",
    ]
    lines += [f"- [{'done' if step['done'] else 'open'}] {redact(step['text'])}" for step in existing] or ["- none"]
    return "\n".join(lines)


def _checked(reply: dict, existing: list[dict]) -> list[str]:
    steps = reply.get("steps")
    if not isinstance(steps, list):
        raise ValueError("steps must be a list")
    kept = _new_only([step for step in steps if isinstance(step, str)], existing)
    if not kept:
        raise ValueError("no new steps")
    return kept


def suggest(mentorship_id: int, *, user: User) -> dict:
    """Suggested steps for a participant of an active mentorship. Nothing is saved."""
    mentorship = get_participant_mentorship(mentorship_id, user=user)
    if mentorship.status != "active":
        abort(409, message="Next steps can only be suggested for an active mentorship.")
    existing = load_steps(mentorship)
    steps, source = ask(
        SYSTEM,
        _prompt(mentorship, existing),
        parse=lambda reply: _checked(parse_json(reply), existing),
        fallback=lambda: rule_steps(mentorship, existing),
    )
    return {"steps": steps, "source": source}
