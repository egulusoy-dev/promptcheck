from promptcheck.core.models import Baseline, CaseResult, CriterionScore
from promptcheck.core.storage import load_baseline, save_baseline


def test_save_and_load_round_trip(tmp_path):
    original = Baseline(
        prompt_hash="deadbeef",
        model="claude-sonnet-5",
        created_at="2026-01-01T00:00:00Z",
        results=[
            CaseResult(
                case_id="case1",
                input="hello",
                output="world",
                scores=[CriterionScore(criterion="says hello back", passed=True, reasoning="it did")],
                latency_ms=42.5,
                input_tokens=3,
                output_tokens=2,
                timestamp="2026-01-01T00:00:01Z",
            )
        ],
    )

    path = tmp_path / "baseline.json"
    save_baseline(original, path)
    loaded = load_baseline(path)

    assert loaded == original
