from promptcheck.core.models import Suite, Case
from promptcheck.core.providers.fake_provider import FakeProvider
from promptcheck.core.runner import run_suite


def test_run_suite_end_to_end(tmp_path):
    prompt_file = tmp_path / "prompt.txt"
    prompt_file.write_text("Classify the message as spam or not_spam.")

    suite = Suite(
        prompt_path=str(prompt_file),
        model="fake-model",
        judge_model="fake-judge",
        cases=[
            Case(
                id="obvious_spam",
                input="buy cheap watches now",
                criteria=["Classifies the message as spam"],
            )
        ],
    )

    task_provider = FakeProvider({"buy cheap watches now": "spam"})
    judge_provider = FakeProvider(
        {"Classifies the message as spam": '{"passed": true, "reasoning": "output was spam"}'}
    )

    result = run_suite(suite, task_provider, judge_provider)

    assert len(result.results) == 1
    case_result = result.results[0]
    assert case_result.output == "spam"
    assert case_result.passed
    assert case_result.scores[0].passed is True
