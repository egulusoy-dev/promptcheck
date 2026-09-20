"""Deterministic fake provider — used in tests and for offline demos, no API key needed."""
from __future__ import annotations

from .base import Completion


class FakeProvider:
    """Returns canned responses keyed by substring match on the prompt.

    Pass a dict of {substring: response_text}. First match wins; falls back
    to echoing the prompt if nothing matches.
    """

    def __init__(self, responses: dict[str, str] | None = None) -> None:
        self._responses = responses or {}

    def complete(self, *, model: str, system: str | None, prompt: str) -> Completion:
        text = next(
            (resp for key, resp in self._responses.items() if key in prompt),
            f"[fake:{model}] {prompt[:60]}",
        )
        return Completion(text=text, input_tokens=len(prompt) // 4, output_tokens=len(text) // 4, latency_ms=1.0)
