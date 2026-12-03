"""I2 mentor fit notes (US-23): a short note on why each recommended mentor fits a problem.

The ranking stays the deterministic one from US-04 (matching.services). The notes only explain it:
they come back keyed by mentor ID, one for each mentor IIC asked about, so the order, and which
mentors are listed, never change.

Only the problem's topic tags and the student's guidance preference, and each mentor's topic tags and
mentoring style, go to the model. No names, contact details or problem description: the mentors are
called "Mentor 1", "Mentor 2" and so on, and the labels are mapped back to IDs here.
"""

import re

from flask_smorest import abort

from ..extensions import db
from ..matching.services import get_matchable_problem
from ..mentors.models import Mentor
from .services import ask, parse_json, redact

MAX_MENTORS = 10
NOTE_MAX = 400  # characters

SYSTEM = (
    "You write short notes for a programme coordinator who is assigning a volunteer mentor to a "
    "university student's problem. The mentors are already ranked by a fixed rule. You never change, "
    "question or add to that ranking, and you never say which mentor to choose.\n"
    "For each mentor, write one or two plain sentences: which of the problem's topic tags they cover, "
    "which they miss, and how their mentoring style fits the student's guidance preference. If either "
    "is missing, say so. Use only the information given. The coordinator sees each note beside the "
    'mentor\'s name, so never write "Mentor 1" or any label in a note: start with what the mentor '
    'covers, for example "Covers SQL and database design but not Python programming."\n'
    'Reply with JSON only, in this form: {"notes": {"Mentor 1": "...", "Mentor 2": "..."}}'
)
LABEL = re.compile(r"\bMentor \d+\b")


def _join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _sentence(text: str) -> str:
    return text if text.endswith((".", "!", "?")) else f"{text}."


def _style(mentor: Mentor) -> str:
    return (mentor.mentoring_style or "").strip()


def rule_note(problem_tags: list[str], guidance: str, mentor: Mentor) -> str:
    """The rules: the tags covered and missed, and the style beside the student's preference."""
    expertise = {tag.name for tag in mentor.tags}
    covered = [tag for tag in problem_tags if tag in expertise]
    missed = [tag for tag in problem_tags if tag not in expertise]
    parts = [f"Covers {_join(covered)}." if covered else "Covers none of the problem's topic tags."]
    if missed:
        parts.append(f"Doesn't cover {_join(missed)}.")
    style = _style(mentor)
    if style:
        parts.append(f"Mentoring style: {_sentence(style)}")
        parts.append(
            f"The student prefers: {_sentence(guidance)}" if guidance else "The student gave no guidance preference."
        )
    elif guidance:
        parts.append("No mentoring style recorded to compare with the student's guidance preference.")
    return " ".join(parts)


def _mentors(mentor_ids: list[int]) -> list[Mentor]:
    """The mentors asked about, in the order asked, each once: 422 if one doesn't exist."""
    ids = list(dict.fromkeys(mentor_ids))
    found = {mentor.id: mentor for mentor in db.session.query(Mentor).filter(Mentor.id.in_(ids))}
    missing = [mentor_id for mentor_id in ids if mentor_id not in found]
    if missing:
        message = f"No mentor with ID {missing[0]}."
        abort(422, message=message, errors={"json": {"mentor_ids": [message]}})
    return [found[mentor_id] for mentor_id in ids]


def _prompt(problem_tags: list[str], guidance: str, mentors: list[Mentor]) -> str:
    lines = [
        f"Problem topic tags: {', '.join(problem_tags) or 'none'}",
        f"Student's guidance preference: {redact(guidance) if guidance else 'none given'}",
    ]
    for number, mentor in enumerate(mentors, start=1):
        expertise = sorted(tag.name for tag in mentor.tags)
        style = _style(mentor)
        lines += [
            "",
            f"Mentor {number}",
            f"- Topic tags: {', '.join(expertise) or 'none'}",
            f"- Mentoring style: {redact(style) if style else 'not stated'}",
        ]
    return "\n".join(lines)


def _unlabelled(note: str, number: int) -> str:
    """The note without the prompt's labels, which mean nothing on the page: in Mentor 2's note,
    "Mentor 2 covers" reads "This mentor covers", and "Mentor 1" reads "another mentor"."""
    note = LABEL.sub(
        lambda label: "this mentor" if label.group() == f"Mentor {number}" else "another mentor", note.strip()
    )
    return "This" + note[4:] if note.startswith("this mentor") else note


def _checked(reply: dict, mentors: list[Mentor]) -> dict[str, str]:
    """A note for every mentor, or none at all: a partial answer falls back to the rules."""
    notes = reply.get("notes")
    if not isinstance(notes, dict):
        raise ValueError("notes must be an object")
    checked = {}
    for number, mentor in enumerate(mentors, start=1):
        note = notes.get(f"Mentor {number}")
        if not isinstance(note, str) or not note.strip():
            raise ValueError(f"no note for Mentor {number}")
        checked[str(mentor.id)] = _unlabelled(note, number)[:NOTE_MAX]
    return checked


def fit_notes(problem_id: int, mentor_ids: list[int]) -> dict:
    problem = get_matchable_problem(problem_id)
    mentors = _mentors(mentor_ids)
    problem_tags = sorted(tag.name for tag in problem.tags)
    guidance = (problem.guidance_preferences or "").strip()
    notes, source = ask(
        SYSTEM,
        _prompt(problem_tags, guidance, mentors),
        parse=lambda reply: _checked(parse_json(reply), mentors),
        fallback=lambda: {str(mentor.id): rule_note(problem_tags, guidance, mentor) for mentor in mentors},
        max_tokens=150 * len(mentors),
    )
    return {"notes": notes, "source": source}
