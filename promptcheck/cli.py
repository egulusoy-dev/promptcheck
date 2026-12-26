from __future__ import annotations

import os
import sys
from pathlib import Path

import click

from . import report
from .core.diff import diff_baselines, has_any_regression
from .core.providers.anthropic_provider import AnthropicProvider
from .core.providers.ollama_provider import OllamaProvider
from .core.runner import run_suite
from .core.storage import load_baseline, save_baseline
from .core.suite import load_suite

_PROVIDER_OPTION = click.option(
    "--provider",
    "provider_name",
    type=click.Choice(["anthropic", "ollama"]),
    default=None,
    help="LLM backend to use. Defaults to $PROMPTCHECK_PROVIDER, or 'anthropic' if "
    "ANTHROPIC_API_KEY is set, else 'ollama' (free, runs models locally).",
)


def _get_provider(provider_name: str | None):
    name = provider_name or os.environ.get("PROMPTCHECK_PROVIDER")
    if not name:
        name = "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "ollama"

    if name == "anthropic":
        return AnthropicProvider()
    if name == "ollama":
        return OllamaProvider()
    raise click.ClickException(f"Unknown provider '{name}'. Choose from: anthropic, ollama")


@click.group()
@click.version_option()
def main() -> None:
    """promptcheck — regression testing for LLM prompts and agents."""


@main.command()
@click.argument("suite_path", type=click.Path(exists=True))
@click.option("--out", "out_path", default="baseline.json", show_default=True, help="Where to write the baseline snapshot.")
@_PROVIDER_OPTION
def baseline(suite_path: str, out_path: str, provider_name: str | None) -> None:
    """Run a suite and save the results as the baseline to compare future runs against."""
    suite = load_suite(suite_path)
    click.echo(f"Running {len(suite.cases)} case(s) against {suite.model}...")
    result = run_suite(suite, _get_provider(provider_name))
    save_baseline(result, out_path)
    failing = [r for r in result.results if not r.passed]
    click.echo(f"Saved baseline to {out_path}")
    if failing:
        click.echo(click.style(f"Warning: {len(failing)} case(s) already fail their criteria in this baseline.", fg="yellow"))


@main.command()
@click.argument("suite_path", type=click.Path(exists=True))
@click.option("--baseline", "baseline_path", default="baseline.json", show_default=True, help="Baseline snapshot to compare against.")
@click.option("--format", "fmt", type=click.Choice(["terminal", "markdown"]), default="terminal")
@click.option("--out", "out_path", default=None, help="Also write the new run's results to this path.")
@_PROVIDER_OPTION
def run(suite_path: str, baseline_path: str, fmt: str, out_path: str | None, provider_name: str | None) -> None:
    """Re-run a suite and diff the results against a saved baseline.

    Exits non-zero if any criterion that used to pass now fails — use this
    in CI to block a prompt change that silently regresses behavior.
    """
    if not Path(baseline_path).exists():
        click.echo(f"No baseline found at {baseline_path}. Run 'promptcheck baseline' first.", err=True)
        sys.exit(2)

    suite = load_suite(suite_path)
    before = load_baseline(baseline_path)
    click.echo(f"Running {len(suite.cases)} case(s) against {suite.model}...")
    after = run_suite(suite, _get_provider(provider_name))

    if out_path:
        save_baseline(after, out_path)

    diffs = diff_baselines(before, after)
    output = report.render_markdown(diffs) if fmt == "markdown" else report.render_terminal(diffs)
    click.echo(output)

    if has_any_regression(diffs):
        sys.exit(1)


if __name__ == "__main__":
    main()
