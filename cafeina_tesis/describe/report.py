from __future__ import annotations

from typing import Any

import pandas as pd


def render_report(summary: dict[str, Any]) -> str:
    lines = [
        "# Descriptive Statistics Report",
        "",
        f"**Generated:** {summary.get('generated_at', '')}",
        f"**Analytic N:** {summary.get('n', 0)}",
        "",
    ]

    demo = summary.get("highlights", {}).get("demographics", {})
    if demo:
        lines.extend(["## Sample", ""])
        if "age" in demo:
            age = demo["age"]
            lines.append(
                f"- Age (years): mean {age.get('mean')}, SD {age.get('sd')}, "
                f"median {age.get('median')} (n={age.get('n')})"
            )
        if "gender" in demo:
            lines.append(f"- Gender distribution: see `tables/gender.csv`")

    intake = summary.get("highlights", {}).get("intake", {})
    if intake:
        lines.extend(["", "## Caffeine intake", ""])
        lines.append(
            f"- Daily average (mg): mean {intake.get('mean_daily_caffeine_mg')}, "
            f"median {intake.get('median_daily_caffeine_mg')}"
        )
        if intake.get("mean_additional_caffeine_mg") is not None:
            lines.append(
                f"- Additional delta on high-caffeine days (mg): mean {intake.get('mean_additional_caffeine_mg')}, "
                f"median {intake.get('median_additional_caffeine_mg')}"
            )
        if intake.get("mean_high_day_caffeine_mg") is not None:
            lines.append(
                f"- High-day total (daily average + delta, mg): mean {intake.get('mean_high_day_caffeine_mg')}, "
                f"median {intake.get('median_high_day_caffeine_mg')}"
            )
        lines.append(f"- Daily average exceeds 400 mg/day: {intake.get('pct_exceeds_400mg')}%")
        lines.append(f"- Daily average exceeds 200 mg/day: {intake.get('pct_exceeds_200mg')}%")
        if intake.get("pct_high_day_exceeds_400mg") is not None:
            lines.append(f"- High-day total exceeds 400 mg/day: {intake.get('pct_high_day_exceeds_400mg')}%")
            lines.append(f"- High-day total exceeds 200 mg/day: {intake.get('pct_high_day_exceeds_200mg')}%")
        lines.append(f"- Any caffeine source: {intake.get('pct_any_consumer')}%")

    knowledge = summary.get("highlights", {}).get("knowledge", {})
    if knowledge:
        lines.extend(["", "## Knowledge", ""])
        lines.append(
            f"- Quiz score: mean {knowledge.get('mean_quiz_score')} / "
            f"{knowledge.get('max_score')} ({knowledge.get('pct_correct_mean')}% correct)"
        )

    lines.extend(
        [
            "",
            "## Tables",
            "",
            "All tables are saved under `data/describe/tables/` as CSV files.",
            "",
        ]
    )
    for name in summary.get("table_files", []):
        lines.append(f"- `{name}`")

    return "\n".join(lines) + "\n"
