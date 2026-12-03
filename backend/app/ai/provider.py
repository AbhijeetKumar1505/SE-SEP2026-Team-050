"""The model behind the AI features: OpenRouter's chat completions API, which is OpenAI-compatible,
with a free model (decided at Sprint 2 planning, 29 Nov 2026).

The key and the model come from OPENROUTER_API_KEY and OPENROUTER_MODEL in backend/.env, never from
git or the web app. Without them there is no provider, and every feature uses its rules. Tests and CI
never call the network: they put a FakeProvider in app.extensions["ai_provider"].
"""

import json
import urllib.error
import urllib.request

from flask import current_app

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


class AIUnavailable(Exception):
    """The model could not answer: a timeout, an HTTP error such as a rate limit, or an unusable reply."""


class OpenRouterProvider:
    name = "openrouter"

    def __init__(self, api_key: str, model: str, timeout: float) -> None:
        self.api_key, self.model, self.timeout = api_key, model, timeout

    def complete(self, system: str, user: str, *, max_tokens: int = 400) -> str:
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "max_tokens": max_tokens,
            "temperature": 0.2,
            # openrouter/free can route to a reasoning model, whose thinking would use up max_tokens
            # and leave the answer empty or cut off. The answers here are short JSON: no thinking needed.
            "reasoning": {"enabled": False},
        }
        request = urllib.request.Request(
            OPENROUTER_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
                "X-Title": "IITM BS Mentoring",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.load(response)
        except urllib.error.HTTPError as error:  # 429 when the free model's rate limit is reached
            raise AIUnavailable(f"HTTP {error.code}") from error
        except (urllib.error.URLError, TimeoutError, OSError, ValueError) as error:
            raise AIUnavailable(type(error).__name__) from error
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as error:
            raise AIUnavailable("the reply has no message") from error
        if not isinstance(content, str) or not content.strip():
            raise AIUnavailable("the reply is empty")
        return content


class FakeProvider:
    """For tests: gives the scripted replies in turn (a string, or an exception to raise) and records
    every prompt, so a test can check what would have been sent."""

    name = "fake"

    def __init__(self, *replies) -> None:
        self.replies = list(replies)
        self.calls: list[dict] = []

    def complete(self, system: str, user: str, *, max_tokens: int = 400) -> str:
        self.calls.append({"system": system, "user": user, "max_tokens": max_tokens})
        reply = self.replies.pop(0) if self.replies else AIUnavailable("no reply scripted")
        if isinstance(reply, Exception):
            raise reply
        return reply


def get_provider():
    """The provider to ask, or None when no key and model are set."""
    provider = current_app.extensions.get("ai_provider")
    if provider is not None:
        return provider
    key, model = current_app.config.get("OPENROUTER_API_KEY"), current_app.config.get("OPENROUTER_MODEL")
    if not key or not model:
        return None
    return OpenRouterProvider(key, model, current_app.config.get("AI_TIMEOUT_SECONDS", 20))
