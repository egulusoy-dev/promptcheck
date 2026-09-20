"""Executes a Suite against a Provider and produces CaseResults."""
from __future__ import annotations

import hashlib
from pathlib import Path

from . import judge
from .models import Baseline, CaseResult, Suite
from .providers.base import Provider
from datetime import datetime, timezone


def prompt_hash(prompt_path: str) -> str:
    content = Path(prompt_path).read_text()
    return hashlib.sha256(content.encode()).hexdigest()[:12]


def run_suite(suite: Suite, provider: Provider, judge_provider: Provider | None = None) -> Baseline:
    judge_provider = judge_provider or provider
    system_prompt = Path(suite.prompt_path).read_text()

    results: list[CaseResult] = []
    for case in suite.cases:
        completion = provider.complete(model=suite.model, system=system_prompt, prompt=case.input)
        scores = judge.score_all(judge_provider, suite.judge_model, case.input, completion.text, case.criteria)
        results.append(
            CaseResult(
                case_id=case.id,
                input=case.input,
                output=completion.text,
                scores=scores,
                latency_ms=completion.latency_ms,
                input_tokens=completion.input_tokens,
                output_tokens=completion.output_tokens,
            )
        )

    return Baseline(
        prompt_hash=prompt_hash(suite.prompt_path),
        model=suite.model,
        created_at=datetime.now(timezone.utc).isoformat(),
        results=results,
    )
