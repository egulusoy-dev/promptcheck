from promptcheck.core.judge import score_criterion
from promptcheck.core.providers.fake_provider import FakeProvider


def test_score_criterion_parses_clean_json():
    provider = FakeProvider({"": '{"passed": true, "reasoning": "looks right"}'})
    score = score_criterion(provider, "fake-judge", "input", "output", "some criterion")
    assert score.passed is True
    assert score.reasoning == "looks right"


def test_score_criterion_tolerates_invalid_json_escapes():
    # Observed from a real local-model (mistral) run: the judge markdown-escaped
    # an underscore inside the JSON string, e.g. `feature\_request`, which is not
    # a valid JSON escape sequence and used to make json.loads raise.
    provider = FakeProvider(
        {"": '{"passed": true, "reasoning": "classified as feature\\_request"}'}
    )
    score = score_criterion(provider, "fake-judge", "input", "output", "some criterion")
    assert score.passed is True
    assert "feature_request" in score.reasoning


def test_score_criterion_reports_unparseable_response():
    provider = FakeProvider({"": "I think this passes, no JSON here"})
    score = score_criterion(provider, "fake-judge", "input", "output", "some criterion")
    assert score.passed is False
    assert "unparseable" in score.reasoning
