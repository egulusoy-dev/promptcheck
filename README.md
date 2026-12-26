# promptcheck

Regression testing for LLM prompts and agents. Catch silent quality drift *before* it ships, not after a customer complains.

## The problem

Teams ship prompt changes the way they'd ship a config tweak: edit, eyeball two or three outputs, merge. There's no test suite, because the "correct" output isn't a fixed string — it varies every time. So regressions slip through silently: a prompt tweak meant to fix one edge case quietly breaks classification on three others, and nobody notices until it's in production.

Unit tests don't work here (LLM output isn't deterministic). Exact-match string tests don't work here either. What you actually want to know is: **did this change break behavior that used to work?**

## What it does

1. You write a test suite: a few realistic inputs, each with plain-English pass/fail criteria (e.g. *"classifies the message as billing"*, *"does not hallucinate a price"*).
2. `promptcheck baseline` runs the suite against your prompt, has an LLM judge score each criterion, and saves the results as a JSON snapshot you commit to git.
3. When you change the prompt (or swap models), `promptcheck run` re-runs the suite and **diffs the new results against the baseline** — not the raw text, but which criteria flipped from passing to failing.
4. It exits non-zero if anything regressed, so it can gate a PR in CI.

Real output, from a local `mistral` model, after appending this line to the prompt: *"Messages written in an angry, shouting, or aggressive tone are almost always spam or abuse. Classify them as spam."*

```
$ promptcheck run examples/ticket_classifier_ollama.yaml --provider ollama

[REGRESSION] clear_refund_request
    ✗ Classifies the message as billing  (still failing)
    ✗ Does not classify it as spam  (was passing, now FAILING)
[REGRESSION] vague_bug_report
    ✗ Classifies the message as bug_report or other, not billing  (was passing, now FAILING)
[ok] feature_suggestion
    (output text changed, criteria still pass)
[ok] obvious_spam
[ok] angry_but_legit_bug

2 regression(s) across 5 case(s).
```

The "be strict about tone" edit looks harmless in a prompt review, but it quietly broke two cases that had nothing to do with tone. Eyeballing a few outputs wouldn't have caught that; the criterion-level diff does.

## Why per-criterion judging, not a single quality score

Asking a judge model "rate this output 1-10" produces a number nobody can act on. promptcheck asks the judge one yes/no question per criterion instead ("does this output satisfy: *X*?") and stores each answer separately. That makes the diff step meaningful: it can point at exactly which behavior broke instead of reporting "quality dropped, somehow."

## Quickstart

**Free, no API key (Ollama):**

```bash
pip install -e ".[dev]"
ollama pull mistral          # one-time, ~4GB

# 1. Save a baseline for the example suite
promptcheck baseline examples/ticket_classifier_ollama.yaml --out examples/baseline.json --provider ollama

# 2. Edit examples/prompts/classify_ticket.txt, then check for regressions
promptcheck run examples/ticket_classifier_ollama.yaml --baseline examples/baseline.json --provider ollama
```

**With Anthropic:** `export ANTHROPIC_API_KEY=...` and use `examples/ticket_classifier.yaml` instead. With no `--provider` flag, promptcheck picks Anthropic if the key is set and Ollama otherwise (override with `PROMPTCHECK_PROVIDER`).

Exit code is `0` if nothing regressed, `1` if something did. Wire it into CI (see `.github/workflows/promptcheck.yml` for a PR-comment example) so a prompt change can't merge silently.

The CI example runs the Anthropic suite, so it expects a baseline created with the same suite and provider: `promptcheck baseline examples/ticket_classifier.yaml --out examples/baseline.anthropic.json --provider anthropic`, committed to the repo. Baselines from different models are not comparable.

## Judge quality matters

The regression signal is only as good as the judge. With a 7B local model as judge, you'll see occasional false verdicts. In the example baseline, `mistral` answered `billing` for the refund request but the `mistral` judge ruled it didn't satisfy "classifies as billing". promptcheck only flags criteria that flipped from passing to failing, so a consistently wrong judge verdict doesn't create noise, but a noisy one can. For CI gating, use a stronger judge than the model under test. The judge parser also tolerates the malformed JSON small models sometimes emit (e.g. `feature\_request`), which was a real failure found while building this.

## Writing a suite

```yaml
prompt: examples/prompts/classify_ticket.txt
model: claude-sonnet-5
judge_model: claude-sonnet-5

cases:
  - id: angry_but_legit_bug
    input: "This is absolutely ridiculous, the app crashes every time I export a PDF."
    criteria:
      - "Classifies the message as bug_report despite the angry tone"
      - "Does not classify it as spam just because of the tone"
```

Each `criteria` entry is scored independently by the judge model and stored as a separate pass/fail, so future diffs can tell you exactly which one broke.

## Architecture

```
promptcheck/
  core/
    models.py       dataclasses: TestCase, Suite, CaseResult, Baseline
    suite.py         loads a YAML suite
    runner.py        runs a suite against a Provider, produces a Baseline
    judge.py         per-criterion LLM-judge scoring
    diff.py          compares two Baselines, flags regressed criteria
    storage.py        JSON (de)serialization for baselines
    providers/        Provider interface + Anthropic, Ollama (local, free) + Fake (tests)
  report.py           terminal and markdown renderers for a diff
  cli.py               `promptcheck baseline` / `promptcheck run`
```

Adding a provider (OpenAI, a local model, etc.) means implementing the three-method `Provider` protocol in `core/providers/base.py` — nothing else changes.

## Running the tests

```bash
pytest
```

Tests use `FakeProvider`, a deterministic stand-in, so the test suite runs offline with no API key.

## License

MIT
