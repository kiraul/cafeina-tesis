from __future__ import annotations

from typing import Any

import pandas as pd


def _consumption_count_columns(key_config: dict[str, Any]) -> list[str]:
    columns: list[str] = []
    for group in key_config.get("gates", {}).values():
        columns.extend(group.get("columns", []))
    for group in key_config.get("additional", {}).values():
        columns.extend(group.get("columns", {}).keys())
    return columns


def build_implausible_intake_mask(
    df: pd.DataFrame,
    key_config: dict[str, Any],
    exclusion_config: dict[str, Any],
) -> tuple[pd.Series, pd.Series, dict[str, int]]:
    """Return (flagged mask, exclusion reasons, non-mutually-exclusive rule counts)."""
    if not exclusion_config.get("enabled", True):
        empty_mask = pd.Series(False, index=df.index)
        empty_reasons = pd.Series("", index=df.index, dtype="object")
        return empty_mask, empty_reasons, {}

    max_daily = float(exclusion_config.get("max_daily_caffeine_mg", 2000))
    max_units = float(exclusion_config.get("max_units_per_item", 50))
    daily_col = exclusion_config.get("daily_column", "daily_caffeine_mg")

    reasons = pd.Series("", index=df.index, dtype="object")
    counts: dict[str, int] = {}

    if daily_col in df.columns:
        high_daily = df[daily_col].gt(max_daily)
        counts["implausible_daily_caffeine_mg"] = int(high_daily.sum())
        reasons = reasons.where(~high_daily, "implausible_daily_caffeine_mg")

    count_columns = [column for column in _consumption_count_columns(key_config) if column in df.columns]
    if count_columns:
        unit_counts = df[count_columns].apply(pd.to_numeric, errors="coerce")
        high_units = unit_counts.gt(max_units).any(axis=1)
        counts["implausible_unit_count"] = int(high_units.sum())
        reasons = reasons.mask(
            high_units & reasons.eq(""),
            "implausible_unit_count",
        ).mask(
            high_units & reasons.ne(""),
            reasons + ";implausible_unit_count",
        )

    flagged = reasons.ne("")
    return flagged, reasons, counts
