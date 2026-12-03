"""S2 problem coach (US-22): suggested topic tags and hints that make a student's problem clearer.

Only the description is sent to the model, with personal details removed, together with IIC's
active topic tags. Suggestions are only ever tags from that list, at most the form's limit. The
student decides what to use.
"""

import re

from ..extensions import db
from ..settings.models import TopicTag
from .services import ask, parse_json, redact

MAX_TAGS = 5  # the problem form's limit
MAX_HINTS = 4
SHORT = 150  # characters: below this, ask for more detail

# The rules: keywords that suggest each of IIC's seeded tags.
TAG_KEYWORDS = [
    (r"career path|career options|which career|career switch", "Choosing a career path"),
    (r"day[- ]to[- ]day|what the role|role involves|industry", "Industry and role requirements"),
    (r"intern", "Finding internships"),
    (r"job search|placement|apply(?:ing)? for jobs|job offer", "Job search strategy"),
    (r"interview", "Technical interview preparation"),
    (r"resume|\bcv\b|portfolio|linkedin", "Resume and portfolio"),
    (r"\bdsa\b|algorithm|data structure|leetcode|competitive programming", "Data structures and algorithms (DSA)"),
    (r"\bsql\b|database|dbms", "SQL and database design"),
    (r"python", "Python programming"),
    (r"deep learning|neural network|\bcnn\b|transformer", "Deep learning"),
    (r"computer vision|image|object detection|\byolo\b", "Computer vision"),
    (r"speech|\basr\b|audio", "Speech technology"),
    (r"\bnlp\b|natural language|language model|\bllm", "Natural language processing"),
    (r"analytics|business analyst|data analyst|dashboard|power bi|tableau", "Data and business analytics"),
    (r"web dev|frontend|backend|react|javascript|app development|android|flutter", "Web and app development"),
    (r"data engineer|pipeline|airflow|spark|\betl\b", "Data engineering"),
    (r"vlsi|electronics|chip|verilog", "VLSI and core electronics"),
    (r"abroad|\bgre\b|ielts|toefl|\bms\b|phd", "Master's or PhD abroad"),
    (r"research career|research", "Research careers"),
    (r"\bgate\b|m\.?tech|higher studies", "GATE and higher studies in India"),
    (r"neuroscience", "Computational neuroscience"),
    (r"elective", "Choosing electives"),
    (r"course load|how many courses|which courses this term", "Planning a term's course load"),
    (r"difficult course|failing|struggling with (?:the )?course|backlog", "Getting through a difficult course"),
    (r"\bcgpa\b|\bgpa\b|grades", "Improving CGPA"),
    (r"course project|stuck on (?:my |the )?project", "Stuck on a course project"),
    (r"research project|niche project", "Niche or research project"),
    (r"startup|founder", "Starting a startup"),
    (r"family business", "Joining or growing a family business"),
]

HINTS = [
    (
        r"engineer|analyst|scientist|developer|researcher|manager|\brole\b|field",
        "Name the role or field you're aiming for.",
    ),
    (r"month|week|year|semester|term|deadline|by \w+ 20\d\d", 'Add a timeframe, for example "over the next 6 months".'),
    (
        r"finished|completed|tried|know|learned|learnt|done|built|studied",
        "Say what you've already tried or learned, so your mentor can start from there.",
    ),
]

SYSTEM = (
    "You help a university student in India describe the problem they want a mentor's help with, so "
    "that the programme can match them with the right mentor. You never answer the problem itself.\n"
    f"Suggest up to {MAX_TAGS} topic tags, using only the exact names in the list given, and only tags "
    "the description is clearly about: fewer tags are better than a loose fit. Then give up to "
    f"{MAX_HINTS} short hints, one sentence each, about what the description is missing: for example "
    "the role or field they aim for, a timeframe, or what they have already tried. Write the hints to "
    'the student, as "you", for example "Name the role you\'re aiming for." Give no hints if the '
    "description is already clear.\n"
    'Reply with JSON only, in this form: {"tags": ["..."], "hints": ["..."]}'
)


def active_tags() -> list[str]:
    return [name for (name,) in db.session.query(TopicTag.name).filter_by(retired=False).order_by(TopicTag.name)]


def rule_coach(description: str, tags: list[str]) -> dict:
    """The rules: keyword matches among the active tags, and the checks the description misses."""
    allowed = set(tags)
    suggested = [tag for pattern, tag in TAG_KEYWORDS if tag in allowed and re.search(pattern, description, re.I)]
    hints = [hint for pattern, hint in HINTS if not re.search(pattern, description, re.I)]
    if len(description.strip()) < SHORT:
        hints.append("Add a little more detail. Mentors help most with a specific problem.")
    return {"tags": suggested[:MAX_TAGS], "hints": hints[:MAX_HINTS]}


def _checked(reply: dict, tags: list[str]) -> dict:
    """Keep only what the form can use: known active tags, each once, and short plain hints."""
    if not isinstance(reply.get("tags", []), list) or not isinstance(reply.get("hints", []), list):
        raise ValueError("tags and hints must be lists")
    by_lower = {tag.lower(): tag for tag in tags}
    suggested = []
    for tag in reply.get("tags") or []:
        name = by_lower.get(str(tag).strip().lower())
        if name and name not in suggested:
            suggested.append(name)
    hints = [str(hint).strip()[:200] for hint in reply.get("hints") or [] if str(hint).strip()]
    return {"tags": suggested[:MAX_TAGS], "hints": hints[:MAX_HINTS]}


def coach(description: str) -> dict:
    tags = active_tags()
    user = "Topic tags you may suggest:\n" + "\n".join(f"- {tag}" for tag in tags)
    user += f"\n\nThe student's description:\n{redact(description.strip())}"
    result, source = ask(
        SYSTEM,
        user,
        parse=lambda reply: _checked(parse_json(reply), tags),
        fallback=lambda: rule_coach(description, tags),
    )
    return {**result, "source": source}
