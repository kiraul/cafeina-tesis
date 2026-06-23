from __future__ import annotations

from typing import Any

import pandas as pd
from scipy.stats import chi2_contingency

from cafeina_tesis.describe.stats import _answered


UNDER_400_LABEL = "≤400 mg/day"
OVER_400_LABEL = ">400 mg/day"


def intake_400mg_groups(daily_mg: pd.Series, threshold: float = 400.0) -> pd.Series:
    """Split daily caffeine intake into ≤threshold and >threshold groups."""
    values = pd.to_numeric(daily_mg, errors="coerce")
    groups = pd.Series(pd.NA, index=daily_mg.index, dtype="object")
    groups.loc[values.notna() & (values <= threshold)] = UNDER_400_LABEL
    groups.loc[values.notna() & (values > threshold)] = OVER_400_LABEL
    return groups


def _collapse_career(series: pd.Series, top_n: int) -> pd.Series:
    valid = series[_answered(series)].astype(str)
    if valid.empty:
        return series
    counts = valid.value_counts()
    top_values = set(counts.head(top_n).index)
    return series.map(lambda v: v if pd.isna(v) or str(v).strip() == "" or v in top_values else "Other")


def _prepare_demographic_series(
    df: pd.DataFrame,
    column: str,
    *,
    collapse_career_top_n: int | None = None,
) -> pd.Series:
    if column not in df.columns:
        return pd.Series(pd.NA, index=df.index)
    series = df[column]
    if collapse_career_top_n is not None:
        return _collapse_career(series, collapse_career_top_n)
    return series


def crosstab_intake_vs_demographic(
    demographic: pd.Series,
    intake_group: pd.Series,
    *,
    variable_name: str,
) -> pd.DataFrame:
    """Wide crosstab with n and column-% for each intake group."""
    frame = pd.DataFrame({"category": demographic, "intake_group": intake_group})
    frame = frame.loc[_answered(frame["category"]) & frame["intake_group"].notna()]
    if frame.empty:
        return pd.DataFrame()

    counts = (
        frame.groupby(["category", "intake_group"], observed=True)
        .size()
        .reset_index(name="n")
    )
    col_totals = counts.groupby("intake_group", observed=True)["n"].transform("sum")
    counts["pct_within_intake_group"] = (counts["n"] / col_totals * 100).round(2)

    wide_rows = []
    for category in sorted(counts["category"].unique(), key=str):
        row: dict[str, Any] = {"variable": variable_name, "category": str(category)}
        cat = counts.loc[counts["category"] == category]
        for label, prefix in [(UNDER_400_LABEL, "under_400"), (OVER_400_LABEL, "over_400")]:
            cell = cat.loc[cat["intake_group"] == label]
            row[f"{prefix}_n"] = int(cell["n"].iloc[0]) if not cell.empty else 0
            row[f"{prefix}_pct"] = float(cell["pct_within_intake_group"].iloc[0]) if not cell.empty else 0.0
        row_total = row["under_400_n"] + row["over_400_n"]
        row["total_n"] = row_total
        if row_total:
            row["under_400_pct_row"] = round(row["under_400_n"] / row_total * 100, 2)
            row["over_400_pct_row"] = round(row["over_400_n"] / row_total * 100, 2)
        else:
            row["under_400_pct_row"] = 0.0
            row["over_400_pct_row"] = 0.0
        wide_rows.append(row)

    result = pd.DataFrame(wide_rows)
    group_totals = counts.groupby("intake_group", observed=True)["n"].sum()
    total_row: dict[str, Any] = {
        "variable": variable_name,
        "category": "Total",
        "under_400_n": int(group_totals.get(UNDER_400_LABEL, 0)),
        "over_400_n": int(group_totals.get(OVER_400_LABEL, 0)),
        "total_n": int(group_totals.sum()),
        "under_400_pct": 100.0 if UNDER_400_LABEL in group_totals.index else 0.0,
        "over_400_pct": 100.0 if OVER_400_LABEL in group_totals.index else 0.0,
        "under_400_pct_row": "",
        "over_400_pct_row": "",
    }
    return pd.concat([result, pd.DataFrame([total_row])], ignore_index=True)


def chi_square_independence(
    demographic: pd.Series,
    intake_group: pd.Series,
) -> dict[str, Any]:
    """Pearson chi-square test of independence on a demographic × intake-group table."""
    frame = pd.DataFrame({"category": demographic, "intake_group": intake_group})
    frame = frame.loc[_answered(frame["category"]) & frame["intake_group"].notna()]
    if frame.empty:
        return {"valid_n": 0, "chi2": None, "df": None, "p_value": None, "expected_min": None}

    contingency = pd.crosstab(frame["category"], frame["intake_group"])
    # Ensure both intake columns exist for consistent ordering.
    for label in [UNDER_400_LABEL, OVER_400_LABEL]:
        if label not in contingency.columns:
            contingency[label] = 0
    contingency = contingency[[UNDER_400_LABEL, OVER_400_LABEL]]
    contingency = contingency.loc[contingency.sum(axis=1) > 0]

    if contingency.shape[0] < 2 or contingency.shape[1] < 2:
        return {
            "valid_n": int(contingency.to_numpy().sum()),
            "chi2": None,
            "df": None,
            "p_value": None,
            "expected_min": None,
        }

    chi2, p_value, df, expected = chi2_contingency(contingency)
    group_sizes = contingency.sum(axis=0)
    return {
        "valid_n": int(contingency.to_numpy().sum()),
        "under_400_n": int(group_sizes.get(UNDER_400_LABEL, 0)),
        "over_400_n": int(group_sizes.get(OVER_400_LABEL, 0)),
        "chi2": round(float(chi2), 4),
        "df": int(df),
        "p_value": round(float(p_value), 6) if p_value >= 0.000001 else float(f"{p_value:.2e}"),
        "expected_min": round(float(expected.min()), 4),
    }


def build_intake_group_demographic_tables(df: pd.DataFrame, config: dict[str, Any]) -> dict[str, pd.DataFrame]:
    """Crosstabs and chi-square tests: ≤400 vs >400 mg/day by demographic variable."""
    test_config = config.get("intake_group_tests", {})
    if not test_config.get("enabled", True):
        return {}

    cols = config.get("columns", {})
    intake_cols = cols.get("intake", {})
    total_col = intake_cols.get("total", "daily_caffeine_mg")
    if total_col not in df.columns:
        return {}

    threshold = float(test_config.get("threshold_mg", config.get("thresholds", {}).get("exceeds_400mg", 400)))
    demographics: dict[str, str] = test_config.get("demographics", {})
    if not demographics:
        demographics = {
            "gender": cols.get("gender", "QID4"),
            "year_of_study": cols.get("year_of_study", "QID6"),
            "career": cols.get("career", "QID5"),
            "caffeine_budget": cols.get("caffeine_budget", "QID9"),
            "transport_metro": "transport_metro",
            "financial_support_gratuidad": "financial_support_gratuidad",
        }

    career_top_n = int(test_config.get("career_top_n", config.get("thresholds", {}).get("career_top_n", 10)))
    intake_group = intake_400mg_groups(df[total_col], threshold)

    tables: dict[str, pd.DataFrame] = {}
    chi2_rows: list[dict[str, Any]] = []

    for var_name, column in demographics.items():
        collapse = career_top_n if var_name == "career" else None
        demo_series = _prepare_demographic_series(df, column, collapse_career_top_n=collapse)
        if demo_series.isna().all():
            continue

        crosstab = crosstab_intake_vs_demographic(demo_series, intake_group, variable_name=var_name)
        if not crosstab.empty:
            tables[f"intake_400mg_vs_{var_name}"] = crosstab

        chi2_result = chi_square_independence(demo_series, intake_group)
        chi2_rows.append({"variable": var_name, "column": column, **chi2_result})

    if chi2_rows:
        tables["intake_400mg_demographics_chi2"] = pd.DataFrame(chi2_rows)

    return tables
