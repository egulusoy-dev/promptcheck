"""LLM-judge: scores an output against a list of plain-English criteria.

We ask for one criterion at a time rather than a single aggregate score.
A single "rate this 1-10" call is noisy and unactionable; per-criterion
pass/fail with a reason is stable enough to diff run-to-run and tells you
*which* behavior broke, not just that something did.
"""
from __future__ import annotations

import json
import re

from .models import CriterionScore
from .providers.base import Provider

_JUDGE_PROMPT = """You are evaluating whether an AI system's output satisfies a specific criterion.

Task input given to the system:
---
{input}
---

System's output:
---
{output}
---

Criterion to check: {criterion}

Respond with ONLY a JSON object, no other text:
{{"passed": true or false, "reasoning": "one sentence explanation"}}
"""

# Smaller local models sometimes escape characters JSON doesn't allow
# (e.g. `feature\_request`), which trips up json.loads even though the
# object is otherwise well-formed. Strip backslashes that aren't part of
# a valid JSON escape before parsing.
_INVALID_ESCAPE = re.compile(r'\\(?!["\\/bfnrtu])')


def _parse_json_object(text: str) -> dict:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return json.loads(_INVALID_ESCAPE.sub("", text))


def score_criterion(provider: Provider, judge_model: str, task_input: str, output: str, criterion: str) -> CriterionScore:
    prompt = _JUDGE_PROMPT.format(input=task_input, output=output, criterion=criterion)
    completion = provider.complete(model=judge_model, system=None, prompt=prompt)
    match = re.search(r"\{.*\}", completion.text, re.DOTALL)
    if not match:
        return CriterionScore(criterion=criterion, passed=False, reasoning=f"unparseable judge response: {completion.text!r}")
    try:
        data = _parse_json_object(match.group(0))
        return CriterionScore(criterion=criterion, passed=bool(data["passed"]), reasoning=data.get("reasoning", ""))
    except (json.JSONDecodeError, KeyError) as exc:
        return CriterionScore(criterion=criterion, passed=False, reasoning=f"judge parse error: {exc}")


def score_all(provider: Provider, judge_model: str, task_input: str, output: str, criteria: list[str]) -> list[CriterionScore]:
    return [score_criterion(provider, judge_model, task_input, output, c) for c in criteria]
