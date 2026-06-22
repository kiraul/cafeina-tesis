from __future__ import annotations

from typing import Any

import pandas as pd

# Survey sections mapped to Qualtrics ImportIds (see codebook.csv).
DEFAULT_DEMOGRAPHICS_COLUMNS = [
    "QID3_TEXT",
    "QID4",
    "QID5",
    "QID6",
    "QID7",
    "QID8",
    "QID9",
]

DEFAULT_KNOWLEDGE_COLUMNS = [
    "QID14",
    "QID15",
    "QID17",
    "QID18",
    "QID22",
    "QID23",
    "QID24",
    "QID84",
    "QID26",
    "QID27",
    "QID28",
    "QID29",
    "QID30",
    "QID31",
    "QID32",
    "QID33",
    "QID34",
    "QID35",
    "QID87",
    "QID38",
    "QID37",
    "QID36",
]

# Gate questions: "Do you drink energy drinks / coffee / tea / soda / …?"
DEFAULT_CONSUMPTION_GATE_COLUMNS = [
    "QID39",
    "QID42",
    "QID43",
    "QID45",
    "QID47",
    "QID50",
    "QID52",
    "QID54",
]

DEFAULT_CONTEXT_COLUMNS = [
    "QID72",
    "QID73",
    "QID75",
    "QID76",
    "QID78",
    "QID82",
    "QID83",
]


def _answered(series: pd.Series) -> pd.Series:
    return series.notna() & series.astype(str).str.strip().ne("")


def count_answered(df: pd.DataFrame, columns: list[str]) -> pd.Series:
    present = [column for column in columns if column in df.columns]
    if not present:
        return pd.Series(0, index=df.index, dtype="int64")
    return df[present].apply(_answered).sum(axis=1)


def _quality_settings(config: dict[str, Any]) -> dict[str, Any]:
    filters = config.get("filters", {})
    defaults = {
        "duration_column": "duration",
        "min_duration_seconds": 45,
        "demographics_columns": DEFAULT_DEMOGRAPHICS_COLUMNS,
        "min_demographics_answers": 3,
        "knowledge_columns": DEFAULT_KNOWLEDGE_COLUMNS,
        "min_knowledge_answers": 7,
        "consumption_gate_columns": DEFAULT_CONSUMPTION_GATE_COLUMNS,
        "min_consumption_gate_answers": 2,
        "context_columns": DEFAULT_CONTEXT_COLUMNS,
        "min_context_answers": 3,
        "min_demographics_for_context_fallback": 5,
    }
    settings = defaults.copy()
    settings.update(filters.get("response_quality", {}))
    return settings


def build_usability_masks(df: pd.DataFrame, config: dict[str, Any]) -> dict[str, pd.Series]:
    """Return mutually exclusive exclusion masks for unusable responses."""
    settings = _quality_settings(config)
    duration = pd.to_numeric(df.get(settings["duration_column"], pd.NA), errors="coerce")
    min_duration = int(settings["min_duration_seconds"])

    demographics = count_answered(df, list(settings["demographics_columns"]))
    knowledge = count_answered(df, list(settings["knowledge_columns"]))
    consumption = count_answered(df, list(settings["consumption_gate_columns"]))
    context = count_answered(df, list(settings["context_columns"]))

    min_demo = int(settings["min_demographics_answers"])
    min_knowledge = int(settings["min_knowledge_answers"])
    min_consumption = int(settings["min_consumption_gate_answers"])
    min_context = int(settings["min_context_answers"])
    min_demo_for_context = int(settings["min_demographics_for_context_fallback"])

    too_short = duration.isna() | duration.lt(min_duration)
    incomplete_demographics = ~too_short & demographics.lt(min_demo)

    has_core_content = knowledge.ge(min_knowledge) | consumption.ge(min_consumption)
    has_context_fallback = context.ge(min_context) & demographics.ge(min_demo_for_context)
    no_core_content = ~too_short & ~incomplete_demographics & ~(has_core_content | has_context_fallback)

    return {
        "too_short": too_short.fillna(True),
        "incomplete_demographics": incomplete_demographics.fillna(False),
        "no_core_content": no_core_content.fillna(False),
    }
