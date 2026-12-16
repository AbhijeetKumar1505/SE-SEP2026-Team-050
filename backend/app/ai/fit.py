"""I2 mentor fit notes (US-23, SCRUM-189): the challenges a student is likely to meet, and a short
note on how each recommended mentor fits the problem and covers those challenges.

The ranking stays the deterministic one from US-04 (matching.services). The notes only explain it:
they come back keyed by mentor ID, one for each mentor IIC asked about, so the order, and which
mentors are listed, never change.

Only the problem's topic tags and the student's guidance preference, and each mentor's topic tags,
mentoring style, headline and experience, go to the model. Nothing identifies the student, and no
names, contact details or problem description are sent: the mentors are called "Mentor 1", "Mentor 2"
and so on, and the labels are mapped back to IDs here.
"""

import re
from typing import NamedTuple

from flask_smorest import abort

from ..extensions import db
from ..matching.services import get_matchable_problem
from ..mentors.models import Mentor
from ..settings.models import TopicTag
from .services import ask, parse_json, redact

MAX_MENTORS = 10
NOTE_MAX = 600  # characters
MAX_CHALLENGES = 5  # a problem has at most 5 tags, so the rules never drop one
CHALLENGE_MAX = 150  # characters

# The rules: the challenge that each group of IIC's topic tags tends to bring. A challenge with {tag}
# is about one skill, so each of the problem's tags in that group gets its own. Tags in other groups,
# such as the catch-all, share the general challenge.
CHALLENGES = {
    "Career direction": "Choosing a direction without first-hand knowledge of the roles",
    "Jobs and internships": "Standing out in applications and interviews",
    "Technical skills": "Building practical depth in {tag}",
    "Higher studies and research": "Planning applications, entrance tests and deadlines",
    "Courses and academics": "Keeping up with demanding coursework",
    "Projects": "Scoping a project so that it gets finished",
    "Entrepreneurship": "Testing an idea with little time or money",
}
GENERAL_CHALLENGE = "Turning a broad problem into concrete steps"

SYSTEM = (
    "You write short notes for a programme coordinator who is assigning a volunteer mentor to a "
    "university student's problem. The mentors are already ranked by a fixed rule. You never change, "
    "question or add to that ranking, and you never say which mentor to choose.\n"
    f"First, name up to {MAX_CHALLENGES} challenges the student is likely to meet during the mentorship, "
    "judged only from the problem's topic tags and the student's guidance preference. Each is a short "
    'phrase, for example "Standing out in internship applications".\n'
    "Then, for each mentor, write at most three short, plain sentences: which of the problem's topic "
    "tags they cover and which they miss, which of those challenges their topic tags, headline and "
    "experience cover, and how their mentoring style fits the student's guidance preference. If any of "
    "these is missing, say so in a few words and never guess it: for example, with no guidance "
    "preference, don't say what the student prefers. Use only the information given. The coordinator "
    'sees each note beside the mentor\'s name, so never write "Mentor 1" or any label in a note: start '
    'with what the mentor covers, for example "Covers SQL and database design but not Python programming."\n'
    'Reply with JSON only, in this form: {"challenges": ["..."], "notes": {"Mentor 1": "...", "Mentor 2": "..."}}'
)
LABEL = re.compile(r"\bMentor \d+\b")
KEY = re.compile(r"(?:mentor)?\s*#?\s*(\d+)", re.IGNORECASE)  # "Mentor 1", also "mentor 1", "Mentor #1" or "1"


def _join(names: list[str]) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _sentence(text: str) -> str:
    return text if text.endswith((".", "!", "?")) else f"{text}."


def _style(mentor: Mentor) -> str:
    return (mentor.mentoring_style or "").strip()


class Challenge(NamedTuple):
    text: str
    tags: set[str]  # the problem's tags behind it: a mentor with one of them covers it
    group: str | None  # or, for a challenge about the whole group, a mentor with any tag in the group


def rule_challenges(tags: list[TopicTag]) -> list[Challenge]:
    """The rules: the likely challenges of the problem's tags, one for each group or each skill."""
    found: dict[str, tuple[str | None, list[str]]] = {}
    for tag in sorted(tags, key=lambda tag: tag.name):
        template = CHALLENGES.get(tag.category or "", GENERAL_CHALLENGE)
        if "{tag}" in template:  # one skill: only a mentor with that very tag covers it
            text, group = template.format(tag=tag.name), None
        else:  # the whole group: any of the group's tags covers it, except for the general challenge
            text, group = template, (tag.category if template != GENERAL_CHALLENGE else None)
        found.setdefault(text, (group, []))[1].append(tag.name)
    if not found:
        return [Challenge(GENERAL_CHALLENGE, set(), None)]
    return [Challenge(text, set(names), group) for text, (group, names) in found.items()][:MAX_CHALLENGES]


def _covers(mentor: Mentor, challenge: Challenge) -> bool:
    return any(
        tag.name in challenge.tags or (challenge.group and tag.category == challenge.group) for tag in mentor.tags
    )


def _phrase(challenge: Challenge) -> str:
    return challenge.text[:1].lower() + challenge.text[1:]


def rule_note(problem_tags: list[str], guidance: str, mentor: Mentor, challenges=()) -> str:
    """The rules: the tags covered and missed, the likely challenges those tags cover, and the style
    beside the student's preference."""
    expertise = {tag.name for tag in mentor.tags}
    covered = [tag for tag in problem_tags if tag in expertise]
    missed = [tag for tag in problem_tags if tag not in expertise]
    parts = [f"Covers {_join(covered)}." if covered else "Covers none of the problem's topic tags."]
    if missed:
        parts.append(f"Doesn't cover {_join(missed)}.")
    assessable = [challenge for challenge in challenges if challenge.tags]
    met = [_phrase(challenge) for challenge in assessable if _covers(mentor, challenge)]
    unmet = [_phrase(challenge) for challenge in assessable if not _covers(mentor, challenge)]
    if met:
        parts.append(f"Likely challenges it covers: {'; '.join(met)}.")
    if unmet:
        parts.append(f"Likely challenges it doesn't cover: {'; '.join(unmet)}.")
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
        headline = (mentor.headline or "").strip()
        experience = [str(item).strip() for item in mentor.experience or [] if str(item).strip()]
        lines += [
            "",
            f"Mentor {number}",
            f"- Topic tags: {', '.join(expertise) or 'none'}",
            f"- Mentoring style: {redact(style) if style else 'not stated'}",
            f"- Headline: {redact(headline) if headline else 'none'}",
            f"- Experience: {redact('; '.join(experience)) if experience else 'none listed'}",
        ]
    return "\n".join(lines)


def _unlabelled(note: str, number: int) -> str:
    """The note without the prompt's labels, which mean nothing on the page: in Mentor 2's note,
    "Mentor 2 covers" reads "This mentor covers", and "Mentor 1" reads "another mentor"."""
    note = LABEL.sub(
        lambda label: "this mentor" if label.group() == f"Mentor {number}" else "another mentor", note.strip()
    )
    return "This" + note[4:] if note.startswith("this mentor") else note


def _checked(reply: dict, mentors: list[Mentor]) -> dict:
    """Some challenges and a note for every mentor, or none at all: a partial answer falls back to the rules."""
    challenges = reply.get("challenges")
    if not isinstance(challenges, list):
        raise ValueError("challenges must be a list")
    named = []
    for challenge in challenges:
        text = " ".join(challenge.split())[:CHALLENGE_MAX] if isinstance(challenge, str) else ""
        if text and text.lower() not in {known.lower() for known in named}:
            named.append(text)
    if not named:
        raise ValueError("no challenges")
    notes = reply.get("notes")
    if not isinstance(notes, dict):
        raise ValueError("notes must be an object")
    by_number = {}
    for key, note in notes.items():
        match = KEY.fullmatch(str(key).strip())
        if match:
            by_number.setdefault(int(match.group(1)), note)
    checked = {}
    for number, mentor in enumerate(mentors, start=1):
        note = by_number.get(number)
        if not isinstance(note, str) or not note.strip():
            raise ValueError(f"no note for Mentor {number}")
        checked[str(mentor.id)] = _unlabelled(note, number)[:NOTE_MAX]
    return {"challenges": named[:MAX_CHALLENGES], "notes": checked}


def fit_notes(problem_id: int, mentor_ids: list[int]) -> dict:
    problem = get_matchable_problem(problem_id)
    mentors = _mentors(mentor_ids)
    problem_tags = sorted(tag.name for tag in problem.tags)
    guidance = (problem.guidance_preferences or "").strip()
    challenges = rule_challenges(list(problem.tags))

    def rules() -> dict:
        return {
            "challenges": [challenge.text for challenge in challenges],
            "notes": {str(mentor.id): rule_note(problem_tags, guidance, mentor, challenges) for mentor in mentors},
        }

    result, source = ask(
        SYSTEM,
        _prompt(problem_tags, guidance, mentors),
        parse=lambda reply: _checked(parse_json(reply), mentors),
        fallback=rules,
        max_tokens=100 + 200 * len(mentors),
    )
    return {**result, "source": source}
