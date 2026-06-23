from __future__ import annotations

from typing import Any

import pandas as pd


def _answered(series: pd.Series) -> pd.Series:
    return series.notna() & series.astype(str).str.strip().ne("")


def valid_n(series: pd.Series) -> int:
    return int(_answered(series).sum())


def n_pct_table(series: pd.Series, label: str = "value") -> pd.DataFrame:
    valid = series[_answered(series)]
    n = len(valid)
    counts = valid.value_counts(dropna=False).sort_index()
    rows = []
    for value, count in counts.items():
        rows.append(
            {
                "variable": label,
                "value": value,
                "n": int(count),
                "pct": round(count / n * 100, 2) if n else 0.0,
                "valid_n": n,
            }
        )
    return pd.DataFrame(rows)


def numeric_summary(series: pd.Series, label: str) -> dict[str, Any]:
    values = pd.to_numeric(series, errors="coerce").dropna()
    n = len(values)
    if n == 0:
        return {"variable": label, "n": 0}
    q1 = float(values.quantile(0.25))
    q3 = float(values.quantile(0.75))
    return {
        "variable": label,
        "n": n,
        "mean": round(float(values.mean()), 2),
        "sd": round(float(values.std(ddof=1)), 2) if n > 1 else 0.0,
        "median": round(float(values.median()), 2),
        "q1": round(q1, 2),
        "q3": round(q3, 2),
        "iqr": round(q3 - q1, 2),
        "min": round(float(values.min()), 2),
        "max": round(float(values.max()), 2),
    }


def parse_multiselect_response(value: Any, known_options: list[str]) -> list[str]:
    """Parse a Qualtrics multiselect string using longest-match against known options."""
    if pd.isna(value) or str(value).strip() == "":
        return []
    if not known_options:
        return [part.strip() for part in str(value).split(",") if part.strip()]

    remaining = str(value).strip()
    matched: list[str] = []
    sorted_opts = sorted(known_options, key=len, reverse=True)
    while remaining:
        found = next((opt for opt in sorted_opts if remaining.startswith(opt)), None)
        if not found:
            break
        matched.append(found)
        remaining = remaining[len(found) :].lstrip(",").strip()
    return matched


def multiselect_endorsements(
    series: pd.Series,
    label: str,
    *,
    known_options: list[str] | None = None,
) -> pd.DataFrame:
    valid = series[_answered(series)]
    n = len(valid)
    counts: dict[str, int] = {}
    options = known_options or []
    for value in valid:
        for option in parse_multiselect_response(value, options):
            counts[option] = counts.get(option, 0) + 1
    rows = [
        {
            "variable": label,
            "option": option,
            "n": count,
            "pct_of_valid": round(count / n * 100, 2) if n else 0.0,
            "valid_n": n,
        }
        for option, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    ]
    return pd.DataFrame(rows)


def exceedance_table(
    series: pd.Series,
    label: str,
    *,
    full_sample_n: int,
    consumer_mask: pd.Series | None = None,
) -> pd.DataFrame:
    values = pd.to_numeric(series, errors="coerce")
    rows = []
    for scope, mask in [
        ("full_sample", pd.Series(True, index=series.index)),
        ("consumers_only", consumer_mask if consumer_mask is not None else pd.Series(False, index=series.index)),
    ]:
        subset = values[mask & values.notna()]
        n = len(subset)
        if scope == "full_sample":
            n = full_sample_n
            subset = values[values.notna()]
        exceeded = int((subset > 0).sum()) if label.startswith("exceeds") else int(subset.astype(bool).sum())
        if label.startswith("exceeds"):
            exceeded = int(subset.astype(bool).sum())
        rows.append(
            {
                "metric": label,
                "scope": scope,
                "n": n,
                "exceeded_n": exceeded,
                "pct": round(exceeded / n * 100, 2) if n else 0.0,
            }
        )
    return pd.DataFrame(rows)


def tertile_labels(series: pd.Series) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    ranked = values.rank(method="first")
    try:
        return pd.qcut(ranked, q=3, labels=["Low", "Medium", "High"])
    except ValueError:
        return pd.Series(pd.NA, index=series.index)


def top_n_plus_other(series: pd.Series, top_n: int, label: str) -> pd.DataFrame:
    valid = series[_answered(series)].astype(str)
    n = len(valid)
    counts = valid.value_counts()
    top = counts.head(top_n)
    other_count = int(counts.iloc[top_n:].sum()) if len(counts) > top_n else 0
    rows = []
    for value, count in top.items():
        rows.append(
            {
                "variable": label,
                "value": value,
                "n": int(count),
                "pct": round(count / n * 100, 2) if n else 0.0,
                "valid_n": n,
            }
        )
    if other_count:
        rows.append(
            {
                "variable": label,
                "value": "Other",
                "n": other_count,
                "pct": round(other_count / n * 100, 2) if n else 0.0,
                "valid_n": n,
            }
        )
    return pd.DataFrame(rows)
