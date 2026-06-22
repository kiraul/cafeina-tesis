from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pandas as pd

from cafeina_tesis.config import load_config

YES_VALUES = {"Sí", "Si", "Sí-- Descríbelos"}


def load_caffeine_key(path: Path) -> dict[str, Any]:
    return load_config(path)


def _is_yes(value: Any) -> bool:
    if pd.isna(value):
        return False
    text = str(value).strip()
    return text in YES_VALUES or text.startswith("Sí")


def _parse_count(series: pd.Series, gate: pd.Series | None) -> pd.Series:
    counts = pd.to_numeric(series, errors="coerce")
    if gate is None:
        return counts.fillna(0)
    gate_yes = gate.map(_is_yes)
    return counts.where(~gate_yes, counts.fillna(0)).fillna(0)


def parse_mg_from_text(series: pd.Series) -> pd.Series:
    """Extract the first mg value from free-text responses."""

    def _one(value: Any) -> float:
        if pd.isna(value):
            return float("nan")
        text = str(value)
        match = re.search(r"(\d+(?:[.,]\d+)?)\s*mg", text, flags=re.IGNORECASE)
        if match:
            return float(match.group(1).replace(",", "."))
        return float("nan")

    return series.map(_one)


def _compute_count_group_mg(
    df: pd.DataFrame,
    group: dict[str, Any],
    units: dict[str, float],
) -> pd.Series:
    gate_col = group.get("gate")
    gate_series = df[gate_col] if gate_col in df.columns else None
    total = pd.Series(0.0, index=df.index)
    for column in group.get("columns", []):
        if column not in df.columns:
            continue
        mg_per_unit = float(units.get(column, 0))
        counts = _parse_count(df[column], gate_series)
        total = total + counts * mg_per_unit
    return total


def _compute_mapped_count_group_mg(
    df: pd.DataFrame,
    group: dict[str, Any],
    units: dict[str, float],
) -> pd.Series:
    gate_col = group.get("gate")
    gate_series = df[gate_col] if gate_col in df.columns else None
    total = pd.Series(0.0, index=df.index)
    for add_column, unit_ref in group.get("columns", {}).items():
        if add_column not in df.columns:
            continue
        mg_per_unit = float(units.get(unit_ref, 0))
        counts = _parse_count(df[add_column], gate_series)
        total = total + counts * mg_per_unit
    return total


def _compute_manual_source_mg(
    df: pd.DataFrame,
    source: dict[str, Any],
) -> pd.Series:
    gate_col = source.get("gate")
    text_col = source.get("text_column")
    if gate_col not in df.columns or text_col not in df.columns:
        return pd.Series(0.0, index=df.index)
    gate_yes = df[gate_col].map(_is_yes)
    parsed = parse_mg_from_text(df[text_col]).fillna(0)
    return parsed.where(gate_yes, 0.0)


def compute_intake(df: pd.DataFrame, key_config: dict[str, Any]) -> pd.DataFrame:
    result = df.copy()
    units: dict[str, float] = key_config.get("units", {})
    gates_config: dict[str, Any] = key_config.get("gates", {})

    group_mg: dict[str, pd.Series] = {}
    for group_name, group in gates_config.items():
        group_mg[group_name] = _compute_count_group_mg(result, group, units)

    result["energy_drink_mg"] = group_mg.get("energy_drinks", pd.Series(0.0, index=result.index))
    result["coffee_mg"] = group_mg.get("coffee", pd.Series(0.0, index=result.index))
    result["tea_mg"] = group_mg.get("tea", pd.Series(0.0, index=result.index))
    result["soda_mg"] = group_mg.get("soda", pd.Series(0.0, index=result.index))
    protein_bar_mg = group_mg.get("protein_bars", pd.Series(0.0, index=result.index))

    pills_mg = pd.Series(0.0, index=result.index)
    other_text_mg = pd.Series(0.0, index=result.index)
    for source_name, source in key_config.get("manual_sources", {}).items():
        assigned = _compute_manual_source_mg(result, source)
        if source_name == "pills":
            pills_mg = assigned
        else:
            other_text_mg = assigned

    result["other_mg"] = protein_bar_mg + pills_mg + other_text_mg
    result["daily_caffeine_mg"] = (
        result["energy_drink_mg"]
        + result["coffee_mg"]
        + result["tea_mg"]
        + result["soda_mg"]
        + result["other_mg"]
    )

    additional_group_mg: dict[str, pd.Series] = {}
    additional_config: dict[str, Any] = key_config.get("additional", {})
    for group_name, group in additional_config.items():
        if "text_column" in group:
            additional_group_mg[group_name] = _compute_manual_source_mg(result, group)
        else:
            additional_group_mg[group_name] = _compute_mapped_count_group_mg(result, group, units)

    result["additional_energy_drink_mg"] = additional_group_mg.get(
        "energy_drinks", pd.Series(0.0, index=result.index)
    )
    result["additional_coffee_mg"] = additional_group_mg.get("coffee", pd.Series(0.0, index=result.index))
    result["additional_tea_mg"] = additional_group_mg.get("tea", pd.Series(0.0, index=result.index))
    result["additional_soda_mg"] = additional_group_mg.get("soda", pd.Series(0.0, index=result.index))
    additional_protein_bar_mg = additional_group_mg.get("protein_bars", pd.Series(0.0, index=result.index))
    additional_pills_mg = additional_group_mg.get("pills", pd.Series(0.0, index=result.index))
    additional_other_text_mg = additional_group_mg.get("other", pd.Series(0.0, index=result.index))
    result["additional_other_mg"] = additional_protein_bar_mg + additional_pills_mg + additional_other_text_mg
    result["additional_caffeine_mg"] = (
        result["additional_energy_drink_mg"]
        + result["additional_coffee_mg"]
        + result["additional_tea_mg"]
        + result["additional_soda_mg"]
        + result["additional_other_mg"]
    )
    result["high_day_caffeine_mg"] = result["daily_caffeine_mg"] + result["additional_caffeine_mg"]

    gate_cols = key_config.get("gates", {})
    consumption_gates = [g.get("gate") for g in gate_cols.values() if g.get("gate")]
    manual_gates = [s.get("gate") for s in key_config.get("manual_sources", {}).values()]
    all_gates = [c for c in consumption_gates + manual_gates if c in result.columns]
    if all_gates:
        any_consumer = result[all_gates].apply(lambda row: any(_is_yes(v) for v in row), axis=1)
    else:
        any_consumer = pd.Series(False, index=result.index)

    result["any_caffeine_consumer"] = any_consumer
    result["caffeine_sources_used"] = result[all_gates].apply(
        lambda row: sum(_is_yes(v) for v in row),
        axis=1,
    )

    return result


def apply_thresholds(
    df: pd.DataFrame,
    thresholds: dict[str, Any],
) -> pd.DataFrame:
    result = df.copy()
    t400 = float(thresholds.get("exceeds_400mg", 400))
    t200 = float(thresholds.get("exceeds_200mg", 200))
    result["exceeds_400mg"] = result["daily_caffeine_mg"] > t400
    result["exceeds_200mg"] = result["daily_caffeine_mg"] > t200
    result["high_day_exceeds_400mg"] = result["high_day_caffeine_mg"] > t400
    result["high_day_exceeds_200mg"] = result["high_day_caffeine_mg"] > t200
    return result
