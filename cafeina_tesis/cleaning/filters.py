from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from cafeina_tesis.cleaning.quality import build_usability_masks


@dataclass(frozen=True)
class FilterRule:
    name: str
    description: str
    mask: pd.Series


def _truthy_flag(series: pd.Series) -> pd.Series:
    return series.astype(str).str.strip().str.lower().eq("true")


def _parse_age(series: pd.Series) -> pd.Series:
    cleaned = series.astype(str).str.strip()
    return pd.to_numeric(cleaned.where(cleaned.str.fullmatch(r"\d+")), errors="coerce")


def build_filter_rules(df: pd.DataFrame, config: dict[str, Any]) -> list[FilterRule]:
    filters = config.get("filters", {})
    rules: list[FilterRule] = []

    if filters.get("require_usable_response", True):
        usability = build_usability_masks(df, config)
        rules.extend(
            [
                FilterRule(
                    name="too_short",
                    description="Duration below minimum or missing",
                    mask=usability["too_short"],
                ),
                FilterRule(
                    name="incomplete_demographics",
                    description="Too few demographic answers after passing the screeners",
                    mask=usability["incomplete_demographics"],
                ),
                FilterRule(
                    name="no_core_content",
                    description=(
                        "No usable analytic block (knowledge, consumption gates, or late-section context)"
                    ),
                    mask=usability["no_core_content"],
                ),
            ]
        )
    else:
        if filters.get("require_finished", False):
            column = filters["finished_column"]
            value = str(filters.get("finished_value", "True"))
            rules.append(
                FilterRule(
                    name="incomplete_response",
                    description=f"{column} != {value!r}",
                    mask=df[column].astype(str).ne(value),
                )
            )

        if filters.get("require_full_progress", False):
            column = filters["progress_column"]
            target = filters.get("progress_value", 100)
            progress = pd.to_numeric(df[column], errors="coerce")
            rules.append(
                FilterRule(
                    name="partial_progress",
                    description=f"{column} != {target}",
                    mask=progress.ne(target),
                )
            )

    if filters.get("require_chilean", True):
        column = filters["chilean_column"]
        value = filters.get("chilean_value", "Sí")
        rules.append(
            FilterRule(
                name="not_chilean",
                description=f"{column} != {value!r}",
                mask=df[column].astype(str).ne(value),
            )
        )

    if filters.get("require_undergrad_puc", True):
        column = filters["undergrad_column"]
        value = filters.get("undergrad_value", "Sí")
        rules.append(
            FilterRule(
                name="not_puc_undergrad",
                description=f"{column} != {value!r}",
                mask=df[column].astype(str).ne(value),
            )
        )

    if filters.get("apply_age_range", True):
        column = filters["age_column"]
        age_min = int(filters.get("age_min", 18))
        age_max = int(filters.get("age_max", 25))
        ages = _parse_age(df[column])
        rules.append(
            FilterRule(
                name="age_outside_range",
                description=f"{column} not in [{age_min}, {age_max}] or missing",
                mask=ages.isna() | ages.lt(age_min) | ages.gt(age_max),
            )
        )

    if filters.get("exclude_duplicate_respondent", True):
        column = filters["duplicate_column"]
        rules.append(
            FilterRule(
                name="duplicate_respondent",
                description=f"{column} flagged by Qualtrics",
                mask=_truthy_flag(df[column]),
            )
        )

    if filters.get("exclude_ballot_stuffing", True):
        column = filters["ballot_column"]
        rules.append(
            FilterRule(
                name="ballot_box_stuffing",
                description=f"{column} flagged by Qualtrics",
                mask=_truthy_flag(df[column]),
            )
        )

    return rules


def apply_filters(df: pd.DataFrame, rules: list[FilterRule]) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, int]]:
    working = df.copy()
    working["_exclusion_reasons"] = ""

    exclusion_counts: dict[str, int] = {}
    for rule in rules:
        flagged = rule.mask.fillna(False)
        exclusion_counts[rule.name] = int(flagged.sum())
        working.loc[flagged, "_exclusion_reasons"] = working.loc[flagged, "_exclusion_reasons"].map(
            lambda existing: rule.name if not existing else f"{existing};{rule.name}"
        )

    excluded = working[working["_exclusion_reasons"].ne("")].copy()
    kept = working[working["_exclusion_reasons"].eq("")].copy()
    kept = kept.drop(columns=["_exclusion_reasons"])
    return kept, excluded, exclusion_counts
