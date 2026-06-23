from __future__ import annotations

from typing import Any

import pandas as pd

from cafeina_tesis.describe.stats import parse_multiselect_response
from cafeina_tesis.intake.compute import _is_yes, parse_mg_from_text


def energy_drink_unit_columns(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c.startswith("QID41_")]


def compute_energy_drink_units(df: pd.DataFrame, ed_gate_col: str) -> pd.Series:
    count_cols = energy_drink_unit_columns(df)
    if ed_gate_col not in df.columns or not count_cols:
        return pd.Series(0.0, index=df.index)
    gate_yes = df[ed_gate_col].map(_is_yes)
    units = df[count_cols].apply(pd.to_numeric, errors="coerce").fillna(0).sum(axis=1)
    return units.where(gate_yes, 0.0)


def add_describe_derived_columns(df: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    """Add describe-only derived columns (not written back to intake dataset)."""
    result = df.copy()
    cols = config.get("columns", {})
    gates = cols.get("consumption_gates", {})
    thresholds = config.get("thresholds", {})
    ed_gate = gates.get("energy_drinks", "QID39")

    units = compute_energy_drink_units(result, ed_gate)
    result["energy_drink_units_per_day"] = units
    if ed_gate in result.columns:
        result["energy_drink_daily_user"] = result[ed_gate].map(_is_yes) & (units > 0)

    if "daily_caffeine_mg" in result.columns and "additional_caffeine_mg" in result.columns:
        daily = result["daily_caffeine_mg"]
        result["high_day_uplift_ratio"] = result["additional_caffeine_mg"] / daily.where(daily > 0)

    t500 = float(thresholds.get("exceeds_500mg", 500))
    if "daily_caffeine_mg" in result.columns:
        result["exceeds_500mg"] = result["daily_caffeine_mg"] > t500
    if "high_day_caffeine_mg" in result.columns:
        result["high_day_exceeds_500mg"] = result["high_day_caffeine_mg"] > t500

    support_col = cols.get("financial_support", "QID8")
    support_opts = config.get("multiselect_options", {}).get(support_col, [])
    if support_col in result.columns:
        result["financial_support_primary"] = result[support_col].map(
            lambda v: _primary_multiselect(v, support_opts)
        )
        result["financial_support_gratuidad"] = _multiselect_membership(
            result[support_col], "Gratuidad", support_opts, yes_label="Gratuidad", no_label="No Gratuidad"
        )

    transport_col = cols.get("transport", "QID7")
    transport_opts = config.get("multiselect_options", {}).get(transport_col, [])
    if transport_col in result.columns:
        result["transport_metro"] = _multiselect_membership(
            result[transport_col], "Metro", transport_opts, yes_label="Metro", no_label="No Metro"
        )

    return result


def _multiselect_membership(
    series: pd.Series,
    option: str,
    known_options: list[str],
    *,
    yes_label: str,
    no_label: str,
) -> pd.Series:
    def classify(value: Any) -> Any:
        if pd.isna(value) or str(value).strip() == "":
            return pd.NA
        parsed = parse_multiselect_response(value, known_options)
        return yes_label if option in parsed else no_label

    return series.map(classify)


def _primary_multiselect(value: Any, known_options: list[str]) -> Any:
    if pd.isna(value) or str(value).strip() == "":
        return pd.NA
    parsed = parse_multiselect_response(value, known_options)
    if parsed:
        return parsed[0]
    return str(value).split(",")[0].strip()


def domain_scores(df: pd.DataFrame, config: dict[str, Any]) -> pd.DataFrame:
    """Per-row correct counts by quiz domain."""
    answer_key: dict[str, str] = config.get("quiz_answer_key", {})
    domains: dict[str, list[str]] = config.get("quiz_domains", {})
    scores = pd.DataFrame(index=df.index)
    for domain, items in domains.items():
        present = [item for item in items if item in df.columns and item in answer_key]
        if not present:
            continue
        correct = sum((df[item] == answer_key[item]).astype(int) for item in present)
        scores[f"quiz_domain_{domain}"] = correct
    return scores


def manual_text_summary(df: pd.DataFrame, column: str, label: str) -> dict[str, Any]:
    if column not in df.columns:
        return {"column": column, "label": label, "non_empty_n": 0}
    series = df[column]
    non_empty = series.notna() & series.astype(str).str.strip().ne("")
    n = int(non_empty.sum())
    parsed = parse_mg_from_text(series.loc[non_empty])
    parseable = parsed.notna()
    row: dict[str, Any] = {
        "column": column,
        "label": label,
        "non_empty_n": n,
        "parseable_mg_n": int(parseable.sum()),
    }
    if parseable.any():
        row["mean_parsed_mg"] = round(float(parsed[parseable].mean()), 2)
        row["median_parsed_mg"] = round(float(parsed[parseable].median()), 2)
    else:
        row["mean_parsed_mg"] = None
        row["median_parsed_mg"] = None
    return row
