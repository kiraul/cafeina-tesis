from __future__ import annotations

from typing import Any

from cafeina_tesis.describe.table_sections import group_table_files as _group_table_files


def _format_p_value(p_value: Any) -> str:
    if p_value is None:
        return "—"
    try:
        p = float(p_value)
    except (TypeError, ValueError):
        return str(p_value)
    if p < 0.001:
        return "< 0.001"
    return f"{p:.3f}"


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

    intake_groups = summary.get("highlights", {}).get("intake_groups", {})
    chi2_rows = summary.get("highlights", {}).get("intake_group_chi2", [])
    if intake_groups or chi2_rows:
        lines.extend(["", "## Demographics by 400 mg intake", ""])
        threshold = intake_groups.get("threshold_mg", 400)
        under_n = intake_groups.get("under_400_n")
        over_n = intake_groups.get("over_400_n")
        if under_n is not None and over_n is not None:
            lines.append(
                f"- Daily average groups: ≤{threshold:g} mg/day (n={under_n}) vs "
                f">{threshold:g} mg/day (n={over_n})"
            )
        if chi2_rows:
            lines.append("- Pearson chi-square tests of independence:")
            lines.append("")
            lines.append("| Variable | valid n | χ² | df | p |")
            lines.append("|----------|---------|-----|----|----|")
            for row in chi2_rows:
                chi2 = row.get("chi2")
                chi2_str = f"{chi2:.4f}" if chi2 is not None else "—"
                df_val = row.get("df")
                df_str = str(df_val) if df_val is not None else "—"
                lines.append(
                    f"| {row.get('variable')} | {row.get('valid_n')} | {chi2_str} | {df_str} | "
                    f"{_format_p_value(row.get('p_value'))} |"
                )
            significant = [
                row["variable"]
                for row in chi2_rows
                if row.get("p_value") is not None and float(row["p_value"]) < 0.05
            ]
            lines.append("")
            if significant:
                lines.append(
                    f"- Significant at α = 0.05: {', '.join(significant)}. "
                    "See `tables/intake_400mg_vs_<variable>.csv` for crosstabs."
                )
            else:
                lines.append(
                    "- No demographic variable reached p < 0.05. "
                    "See `tables/intake_400mg_vs_<variable>.csv` for crosstabs."
                )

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
    table_files = summary.get("table_files", [])
    for section_name, paths in _group_table_files(table_files):
        lines.append(f"### {section_name}")
        lines.append("")
        for path in paths:
            lines.append(f"- `{path}`")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
