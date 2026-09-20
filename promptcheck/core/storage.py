"""Read/write baselines as plain JSON so they can be committed to git."""
from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path

from .models import Baseline, CaseResult, CriterionScore


def save_baseline(baseline: Baseline, path: str | Path) -> None:
    Path(path).write_text(json.dumps(asdict(baseline), indent=2, sort_keys=False))


def load_baseline(path: str | Path) -> Baseline:
    data = json.loads(Path(path).read_text())
    results = [
        CaseResult(
            case_id=r["case_id"],
            input=r["input"],
            output=r["output"],
            scores=[CriterionScore(**s) for s in r["scores"]],
            latency_ms=r["latency_ms"],
            input_tokens=r["input_tokens"],
            output_tokens=r["output_tokens"],
            timestamp=r["timestamp"],
        )
        for r in data["results"]
    ]
    return Baseline(
        prompt_hash=data["prompt_hash"],
        model=data["model"],
        created_at=data["created_at"],
        results=results,
    )
