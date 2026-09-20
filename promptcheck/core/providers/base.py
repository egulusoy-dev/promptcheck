"""Provider interface. Add new LLM backends by implementing this."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass
class Completion:
    text: str
    input_tokens: int
    output_tokens: int
    latency_ms: float


class Provider(Protocol):
    def complete(self, *, model: str, system: str | None, prompt: str) -> Completion:
        ...
