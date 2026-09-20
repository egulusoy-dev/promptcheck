"""Anthropic API provider. Requires ANTHROPIC_API_KEY in the environment."""
from __future__ import annotations

import os
import time

from .base import Completion


class AnthropicProvider:
    def __init__(self, api_key: str | None = None) -> None:
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "The 'anthropic' package is required. Install with: pip install anthropic"
            ) from exc

        key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError(
                "Set ANTHROPIC_API_KEY in your environment to use the Anthropic provider."
            )
        self._client = anthropic.Anthropic(api_key=key)

    def complete(self, *, model: str, system: str | None, prompt: str) -> Completion:
        start = time.perf_counter()
        kwargs = {}
        if system:
            kwargs["system"] = system
        response = self._client.messages.create(
            model=model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
            **kwargs,
        )
        latency_ms = (time.perf_counter() - start) * 1000
        text = "".join(
            block.text for block in response.content if getattr(block, "type", "") == "text"
        )
        return Completion(
            text=text,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            latency_ms=latency_ms,
        )
