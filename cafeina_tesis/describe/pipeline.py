from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from cafeina_tesis.describe.report import render_report
from cafeina_tesis.describe.inferential import (
    OVER_400_LABEL,
    UNDER_400_LABEL,
    build_intake_group_demographic_tables,
    intake_400mg_groups,
)
from cafeina_tesis.describe.tables import (
    build_calibration_tables,
    build_consumption_tables,
    build_demographics_table,
    build_health_tables,
    build_knowledge_tables,
    build_stratified_tables,
    build_tier2_tables,
    prepare_describe_frame,
)
from cafeina_tesis.describe.stats import numeric_summary


def _table_filename(name: str) -> str:
    return name.replace(" ", "_") + ".csv"


def _collect_highlights(df: pd.DataFrame, config: dict[str, Any]) -> dict[str, Any]:
    cols = config.get("columns", {})
    intake_cols = cols.get("intake", {})
    highlights: dict[str, Any] = {"demographics": {}, "intake": {}, "knowledge": {}}

    age_col = cols.get("age", "QID3_TEXT")
    if age_col in df.columns:
        highlights["demographics"]["age"] = numeric_summary(df[age_col], "age")

    total_col = intake_cols.get("total", "daily_caffeine_mg")
    if total_col in df.columns:
        daily = df[total_col]
        highlights["intake"] = {
            "mean_daily_caffeine_mg": round(float(daily.mean()), 2),
            "median_daily_caffeine_mg": round(float(daily.median()), 2),
            "pct_exceeds_400mg": round(float(df[intake_cols.get("exceeds_400mg", "exceeds_400mg")].mean() * 100), 2)
            if intake_cols.get("exceeds_400mg", "exceeds_400mg") in df.columns
            else None,
            "pct_exceeds_200mg": round(float(df[intake_cols.get("exceeds_200mg", "exceeds_200mg")].mean() * 100), 2)
            if intake_cols.get("exceeds_200mg", "exceeds_200mg") in df.columns
            else None,
            "pct_any_consumer": round(float(df["any_caffeine_consumer"].mean() * 100), 2)
            if "any_caffeine_consumer" in df.columns
            else None,
        }
        additional_col = intake_cols.get("additional_total", "additional_caffeine_mg")
        if additional_col in df.columns:
            additional = df[additional_col]
            highlights["intake"]["mean_additional_caffeine_mg"] = round(float(additional.mean()), 2)
            highlights["intake"]["median_additional_caffeine_mg"] = round(float(additional.median()), 2)
        high_day_col = intake_cols.get("high_day_total", "high_day_caffeine_mg")
        if high_day_col in df.columns:
            high_day = df[high_day_col]
            highlights["intake"]["mean_high_day_caffeine_mg"] = round(float(high_day.mean()), 2)
            highlights["intake"]["median_high_day_caffeine_mg"] = round(float(high_day.median()), 2)
            highlights["intake"]["pct_high_day_exceeds_400mg"] = round(
                float(df[intake_cols.get("high_day_exceeds_400mg", "high_day_exceeds_400mg")].mean() * 100), 2
            ) if intake_cols.get("high_day_exceeds_400mg", "high_day_exceeds_400mg") in df.columns else None
            highlights["intake"]["pct_high_day_exceeds_200mg"] = round(
                float(df[intake_cols.get("high_day_exceeds_200mg", "high_day_exceeds_200mg")].mean() * 100), 2
            ) if intake_cols.get("high_day_exceeds_200mg", "high_day_exceeds_200mg") in df.columns else None

        threshold = float(
            config.get("intake_group_tests", {}).get(
                "threshold_mg", config.get("thresholds", {}).get("exceeds_400mg", 400)
            )
        )
        groups = intake_400mg_groups(daily, threshold)
        highlights["intake_groups"] = {
            "threshold_mg": threshold,
            "under_400_n": int((groups == UNDER_400_LABEL).sum()),
            "over_400_n": int((groups == OVER_400_LABEL).sum()),
        }

    score_col = cols.get("quiz_score", "SC_3Jkll3AwFeoEZJc")
    if score_col in df.columns:
        score = pd.to_numeric(df[score_col], errors="coerce")
        max_score = int(cols.get("quiz_score_max", 16))
        highlights["knowledge"] = {
            "mean_quiz_score": round(float(score.mean()), 2),
            "max_score": max_score,
            "pct_correct_mean": round(float(score.mean()) / max_score * 100, 2) if max_score else 0.0,
        }

    return highlights


def run_descriptive_stats(
    input_path: Path,
    output_dir: Path,
    config: dict[str, Any],
) -> dict[str, Any]:
    encoding = config.get("input", {}).get("encoding", "utf-8-sig")
    df = pd.read_csv(input_path, encoding=encoding)
    df = prepare_describe_frame(df, config)

    all_tables: dict[str, pd.DataFrame] = {}
    all_tables.update(build_demographics_table(df, config))
    all_tables.update(build_consumption_tables(df, config))
    all_tables.update(build_knowledge_tables(df, config))
    all_tables.update(build_health_tables(df, config))
    all_tables.update(build_calibration_tables(df, config))
    all_tables.update(build_stratified_tables(df, config))
    all_tables.update(build_tier2_tables(df, config))
    all_tables.update(build_intake_group_demographic_tables(df, config))

    output = config.get("output", {})
    tables_dir = output_dir / output.get("tables_dir", "tables")
    tables_dir.mkdir(parents=True, exist_ok=True)

    table_files: list[str] = []
    for name, table in all_tables.items():
        if table is None or table.empty:
            continue
        filename = _table_filename(name)
        table.to_csv(tables_dir / filename, index=False)
        table_files.append(f"tables/{filename}")

    highlights = _collect_highlights(df, config)
    chi2_table = all_tables.get("intake_400mg_demographics_chi2")
    if chi2_table is not None and not chi2_table.empty:
        highlights["intake_group_chi2"] = chi2_table.to_dict(orient="records")

    summary: dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "input_path": str(input_path),
        "n": len(df),
        "highlights": highlights,
        "table_files": sorted(table_files),
        "tables": {name: table.to_dict(orient="records") for name, table in all_tables.items() if not table.empty},
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path = output_dir / output.get("summary_file", "summary.json")
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")

    report_path = output_dir / output.get("report_file", "describe_report.md")
    report_path.write_text(render_report(summary), encoding="utf-8")

    return summary
