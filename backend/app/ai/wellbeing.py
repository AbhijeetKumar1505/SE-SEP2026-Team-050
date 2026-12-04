"""I8 wellbeing check (US-24): does a student's feedback comment need IIC to read it for their wellbeing?

It runs when a student's progress feedback is saved (monitoring/review.py raises the flag). Only the
comment goes to the model, with personal details removed. The AI never contacts anyone and never
changes the mentorship: it only points IIC to a comment, and IIC decides what to do.

The rules always run too. If the model can't answer, the rules decide. If the model sees no concern
but the comment mentions self-harm or not wanting to live, the rules still raise the flag: missing
such a comment costs far more than IIC reading one that turns out to be fine.
"""

import re

from .services import MODEL, RULES, ask, parse_json, redact

QUOTE_MAX = 300  # characters
WHY_MAX = 200

A = "['’]?"  # an apostrophe, straight or curly, or none: "can't", "can’t", "cant"

# (pattern, why, serious): the first that matches decides. Serious ones are flagged whatever the model says.
CONCERNS = [
    (
        rf"suicid|kill(?:ing)? myself|end(?:ing)? (?:it all|my life)|self[- ]harm|(?:hurt|harm)(?:ing)? myself"
        rf"|don{A}t want to (?:live|be alive|be here)|better off without me",
        "It mentions self-harm or not wanting to live.",
        True,
    ),
    (
        rf"hopeless|worthless|can{A}t go on|cannot go on|no reason to|nothing (?:seems |feels |is )?worth it",
        "It sounds hopeless.",
        True,
    ),
    (
        r"depress|anxious|anxiety|panic attack|mental health|breakdown|crying",
        "It mentions anxiety, depression or another mental health struggle.",
        False,
    ),
    (
        rf"overwhelm|burn(?:ed|t)? ?out|exhausted|can{A}t cope|cannot cope|too much pressure|stressed"
        rf"|can{A}t sleep|not sleeping",
        "It mentions feeling overwhelmed, stressed or burnt out.",
        False,
    ),
    (r"lonely|isolated|no one to talk to|alone in this", "It mentions feeling lonely or isolated.", False),
    (
        r"harass|unsafe|uncomfortable|threaten|bull(?:y|ied|ying)|inappropriate",
        "It mentions feeling unsafe or uncomfortable.",
        False,
    ),
]

SYSTEM = (
    "You help the coordinator of a university mentoring programme look after its students. You read one "
    "progress-feedback comment a student wrote about their mentoring, and decide whether the coordinator "
    "should read it for the student's wellbeing: for example signs of distress, burnout, hopelessness, "
    "loneliness, feeling unsafe or harassed, or any mention of self-harm. Ordinary frustration with slow "
    "progress, or a busy week, is not a concern. You never diagnose anyone and never suggest contacting "
    "anyone: the coordinator decides.\n"
    'Reply with JSON only. When the comment needs reading: {"concern": true, "quote": "the exact words '
    'from the comment that raised it", "why": "one short sentence for the coordinator"}. Otherwise: '
    '{"concern": false}'
)


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+|\n+", text) if part.strip()]


def _short(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def rule_check(comment: str) -> dict | None:
    """The rules: the first concern a keyword shows, quoting the sentence it is in. None if there is none."""
    for pattern, why, serious in CONCERNS:
        for sentence in _sentences(comment):
            if re.search(pattern, sentence, re.IGNORECASE):
                return {"quote": _short(sentence, QUOTE_MAX), "why": why, "serious": serious}
    return None


def _checked(reply: dict, comment: str) -> dict | None:
    """The model's verdict, or None for no concern. The quote must come from the comment."""
    concern = reply.get("concern")
    if not isinstance(concern, bool):
        raise ValueError("concern must be true or false")
    if not concern:
        return None
    why = reply.get("why")
    if not isinstance(why, str) or not why.strip():
        raise ValueError("a concern needs a reason")
    quote = reply.get("quote")
    found = (
        isinstance(quote, str)
        and quote.strip()
        and " ".join(quote.split()).lower() in " ".join(comment.split()).lower()
    )
    return {
        "quote": _short(quote if found else comment, QUOTE_MAX),
        "why": _short(why, WHY_MAX),
        "serious": False,
    }


def check(comment: str) -> dict | None:
    """{quote, why, source} when the comment may need a wellbeing check, else None."""
    comment = (comment or "").strip()
    if not comment:
        return None
    rules = rule_check(comment)
    verdict, source = ask(
        SYSTEM,
        f"The student's comment:\n{redact(comment)}",
        parse=lambda reply: _checked(parse_json(reply), comment),
        fallback=lambda: rules,
        max_tokens=200,
    )
    if verdict is None and source == MODEL and rules is not None and rules["serious"]:
        verdict, source = rules, RULES
    if verdict is None:
        return None
    return {"quote": verdict["quote"], "why": verdict["why"], "source": source}
