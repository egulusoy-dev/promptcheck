"""Compare two Baselines and report which criteria regressed."""
from __future__ import annotations

from dataclasses import dataclass

from .models import Baseline, CaseResult


@dataclass
class CriterionDiff:
    criterion: str
    before: bool
    after: bool

    @property
    def regressed(self) -> bool:
        return self.before and not self.after

    @property
    def improved(self) -> bool:
        return not self.before and self.after


@dataclass
class CaseDiff:
    case_id: str
    before: CaseResult | None
    after: CaseResult | None
    criterion_diffs: list[CriterionDiff]
    output_changed: bool

    @property
    def has_regression(self) -> bool:
        return any(d.regressed for d in self.criterion_diffs)

    @property
    def is_new(self) -> bool:
        return self.before is None

    @property
    def is_removed(self) -> bool:
        return self.after is None


def diff_baselines(before: Baseline, after: Baseline) -> list[CaseDiff]:
    before_by_id = {r.case_id: r for r in before.results}
    after_by_id = {r.case_id: r for r in after.results}
    all_ids = list(dict.fromkeys([*before_by_id, *after_by_id]))  # preserve order

    diffs: list[CaseDiff] = []
    for case_id in all_ids:
        b = before_by_id.get(case_id)
        a = after_by_id.get(case_id)

        criterion_diffs: list[CriterionDiff] = []
        if b and a:
            b_scores = {s.criterion: s.passed for s in b.scores}
            a_scores = {s.criterion: s.passed for s in a.scores}
            for criterion in dict.fromkeys([*b_scores, *a_scores]):
                criterion_diffs.append(
                    CriterionDiff(
                        criterion=criterion,
                        before=b_scores.get(criterion, False),
                        after=a_scores.get(criterion, False),
                    )
                )

        diffs.append(
            CaseDiff(
                case_id=case_id,
                before=b,
                after=a,
                criterion_diffs=criterion_diffs,
                output_changed=bool(b and a and b.output != a.output),
            )
        )
    return diffs


def has_any_regression(diffs: list[CaseDiff]) -> bool:
    return any(d.has_regression for d in diffs)
