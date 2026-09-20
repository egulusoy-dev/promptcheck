"""Data structures shared across promptcheck."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Case:
    id: str
    input: str
    criteria: list[str]


@dataclass
class Suite:
    prompt_path: str
    model: str
    cases: list[Case]
    judge_model: str = "claude-sonnet-5"


@dataclass
class CriterionScore:
    criterion: str
    passed: bool
    reasoning: str


@dataclass
class CaseResult:
    case_id: str
    input: str
    output: str
    scores: list[CriterionScore]
    latency_ms: float
    input_tokens: int
    output_tokens: int
    timestamp: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    @property
    def passed(self) -> bool:
        return all(s.passed for s in self.scores)


@dataclass
class Baseline:
    prompt_hash: str
    model: str
    created_at: str
    results: list[CaseResult]
