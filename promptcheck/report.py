"""Render a CaseDiff list as terminal text or markdown (for CI/PR comments)."""
from __future__ import annotations

from .core.diff import CaseDiff

_CHECK = "✓"
_CROSS = "✗"


def render_terminal(diffs: list[CaseDiff]) -> str:
    lines: list[str] = []
    regressions = 0
    for d in diffs:
        if d.is_new:
            lines.append(f"+ {d.case_id}  (new case, no baseline)")
            continue
        if d.is_removed:
            lines.append(f"- {d.case_id}  (removed from suite)")
            continue

        marker = "REGRESSION" if d.has_regression else "ok"
        lines.append(f"[{marker}] {d.case_id}")
        for cd in d.criterion_diffs:
            if cd.regressed:
                regressions += 1
                lines.append(f"    {_CROSS} {cd.criterion}  (was passing, now FAILING)")
            elif cd.improved:
                lines.append(f"    {_CHECK} {cd.criterion}  (newly passing)")
            elif not cd.after:
                lines.append(f"    {_CROSS} {cd.criterion}  (still failing)")
        if d.output_changed and not d.has_regression:
            lines.append("    (output text changed, criteria still pass)")

    summary = f"\n{regressions} regression(s) across {len(diffs)} case(s)."
    return "\n".join(lines) + summary


def render_markdown(diffs: list[CaseDiff]) -> str:
    lines = ["| Case | Status | Details |", "|---|---|---|"]
    regressions = 0
    for d in diffs:
        if d.is_new:
            lines.append(f"| `{d.case_id}` | 🆕 new | no baseline to compare |")
            continue
        if d.is_removed:
            lines.append(f"| `{d.case_id}` | 🗑️ removed | — |")
            continue

        details = []
        for cd in d.criterion_diffs:
            if cd.regressed:
                regressions += 1
                details.append(f"❌ **regressed**: {cd.criterion}")
            elif cd.improved:
                details.append(f"✅ newly passing: {cd.criterion}")
            elif not cd.after:
                details.append(f"⚠️ still failing: {cd.criterion}")
        status = "🔴 regression" if d.has_regression else "🟢 ok"
        lines.append(f"| `{d.case_id}` | {status} | {'<br>'.join(details) or '—'} |")

    header = f"### promptcheck: {regressions} regression(s) across {len(diffs)} case(s)\n"
    return header + "\n".join(lines)
