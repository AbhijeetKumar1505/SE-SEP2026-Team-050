"""Ask the model, and fall back to rules when it cannot answer (Milestone 2 report, section 5.8).

Free models are rate-limited and can be slow, so a timeout, an error, a rate limit, a missing key or
a reply that cannot be used never fails the request: the feature's rule-based answer is returned
instead. Every answer says where it came from (`source`: model or rules).
"""

import json
import re
from collections.abc import Callable
from typing import Any

from flask import current_app

from .provider import AIUnavailable, get_provider

MODEL, RULES = "model", "rules"

# Never sent to the model, even when someone types them into a description or a comment.
PRIVATE = [
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "[email]"),
    (re.compile(r"\b\d{2}[a-z]\d{7}\b", re.IGNORECASE), "[roll number]"),
    (re.compile(r"(?<!\w)\+?\d[\d -]{8,}\d(?!\w)"), "[phone number]"),
]


def redact(text: str) -> str:
    for pattern, replacement in PRIVATE:
        text = pattern.sub(replacement, text)
    return text


def parse_json(reply: str) -> dict:
    """The JSON object in a model's reply, which may sit in a ``` block or after a sentence."""
    start, end = reply.find("{"), reply.rfind("}")
    if start < 0 or end < start:
        raise ValueError("the reply holds no JSON object")
    data = json.loads(reply[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError("the reply's JSON is not an object")
    return data


def ask(
    system: str, user: str, *, parse: Callable[[str], Any], fallback: Callable[[], Any], max_tokens: int = 400
) -> tuple[Any, str]:
    """The model's answer, parsed, and MODEL; or the fallback's answer and RULES."""
    provider = get_provider()
    if provider is not None:
        try:
            return parse(provider.complete(system, user, max_tokens=max_tokens)), MODEL
        except (AIUnavailable, ValueError, TypeError) as error:
            # The reason only: prompts and replies are never logged.
            current_app.logger.warning("The AI model could not answer (%s); using the rules.", error)
    return fallback(), RULES
