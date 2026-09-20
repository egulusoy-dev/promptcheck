"""Load a YAML test suite file into a Suite object."""
from __future__ import annotations

from pathlib import Path

import yaml

from .models import Suite, Case


def load_suite(path: str | Path) -> Suite:
    data = yaml.safe_load(Path(path).read_text())
    cases = [
        Case(id=c["id"], input=c["input"], criteria=list(c["criteria"]))
        for c in data["cases"]
    ]
    return Suite(
        prompt_path=data["prompt"],
        model=data["model"],
        cases=cases,
        judge_model=data.get("judge_model", "claude-sonnet-5"),
    )
