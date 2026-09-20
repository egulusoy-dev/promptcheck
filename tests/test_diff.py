from promptcheck.core.diff import diff_baselines, has_any_regression
from promptcheck.core.models import Baseline, CaseResult, CriterionScore


def _baseline(passed: bool) -> Baseline:
    return Baseline(
        prompt_hash="abc123",
        model="claude-sonnet-5",
        created_at="2026-01-01T00:00:00Z",
        results=[
            CaseResult(
                case_id="spam_check",
                input="buy cheap watches now!!!",
                output="spam" if passed else "other",
                scores=[CriterionScore(criterion="Classifies as spam", passed=passed, reasoning="")],
                latency_ms=100.0,
                input_tokens=10,
                output_tokens=1,
            )
        ],
    )


def test_no_regression_when_still_passing():
    diffs = diff_baselines(_baseline(True), _baseline(True))
    assert not has_any_regression(diffs)


def test_detects_regression_when_criterion_flips_to_failing():
    diffs = diff_baselines(_baseline(True), _baseline(False))
    assert has_any_regression(diffs)
    assert diffs[0].criterion_diffs[0].regressed


def test_new_case_with_no_baseline_is_not_a_regression():
    before = _baseline(True)
    before.results = []
    diffs = diff_baselines(before, _baseline(True))
    assert diffs[0].is_new
    assert not has_any_regression(diffs)


def test_improved_criterion_is_not_flagged_as_regression():
    diffs = diff_baselines(_baseline(False), _baseline(True))
    assert not has_any_regression(diffs)
    assert diffs[0].criterion_diffs[0].improved
