"""Validation helpers: sensible bounds, outlier detection, consistency checks.

These functions are pure: they take a DataFrame (with semantic column names)
and return boolean masks or annotated copies. The orchestration of *which*
rows get excluded vs. flagged vs. recoded lives in :mod:`cafeina_tesis.cleaning`.

All masks returned are ``True`` where the row VIOLATES the check (i.e. a
candidate for exclusion/flag), so they read naturally as ``df[mask]``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import io as data_io

# Values Qualtrics uses for an affirmative gate answer.
_YES = {"sí", "si"}

_DEFAULT_CONSUMPTION_GATES = ("toma_be", "toma_cafe", "toma_te", "toma_gaseosa")


def _is_blank(series: pd.Series) -> pd.Series:
    return series.isna() | (series.astype(str).str.strip() == "")


def _is_yes(series: pd.Series) -> pd.Series:
    return series.fillna("").str.strip().str.lower().isin(_YES)


# -----------------------------------------------------------------------------
# Stage 1 - completion (replaces strict Finished == True)
# -----------------------------------------------------------------------------
def insufficient_completion_masks(
    df: pd.DataFrame, completion_cfg: dict
) -> dict[str, pd.Series]:
    """Return violation masks for lax completion checks.

    Excludes rows that abandoned early or are missing data needed for the core
    analysis blocks (demographics, knowledge score, consumption gates). Rows
    with ``Finished != True`` but substantive answers are kept.
    """
    masks: dict[str, pd.Series] = {}

    min_prog = completion_cfg.get("min_progress")
    if min_prog is not None and "progress" in df.columns:
        prog = pd.to_numeric(df["progress"], errors="coerce")
        masks["progress_below_min"] = prog < min_prog

    required = completion_cfg.get("require_fields", [])
    if required:
        miss = pd.Series(False, index=df.index)
        for col in required:
            if col in df.columns:
                miss = miss | _is_blank(df[col])
            else:
                miss = pd.Series(True, index=df.index)
                break
        masks["missing_core_field"] = miss

    gate_cols = completion_cfg.get("consumption_gates", list(_DEFAULT_CONSUMPTION_GATES))
    if gate_cols:
        any_gate = pd.Series(False, index=df.index)
        for col in gate_cols:
            if col in df.columns:
                any_gate = any_gate | ~_is_blank(df[col])
        masks["no_consumption_gate"] = ~any_gate

    return masks


def coerce_counts(df: pd.DataFrame, count_cols: list[str]) -> pd.DataFrame:
    """Return a copy with beverage count columns coerced to numeric.

    Blank/NaN -> 0 (respondent left the cell empty = none consumed).
    Non-numeric junk -> NaN -> 0, but flagged separately by callers if needed.
    """
    out = df.copy()
    for col in count_cols:
        if col in out.columns:
            out[col] = pd.to_numeric(out[col], errors="coerce").fillna(0)
    return out


# -----------------------------------------------------------------------------
# Stage 3 - sensible bounds
# -----------------------------------------------------------------------------
def negative_count_mask(df: pd.DataFrame, count_cols: list[str]) -> pd.Series:
    """True where any beverage count is negative (data error)."""
    present = [c for c in count_cols if c in df.columns]
    if not present:
        return pd.Series(False, index=df.index)
    return (df[present] < 0).any(axis=1)


def total_drinks(df: pd.DataFrame, count_cols: list[str]) -> pd.Series:
    """Sum of all (non-negative) beverage counts per row."""
    present = [c for c in count_cols if c in df.columns]
    if not present:
        return pd.Series(0.0, index=df.index)
    return df[present].clip(lower=0).sum(axis=1)


def total_drinks_over_mask(df: pd.DataFrame, count_cols: list[str], ceiling: float) -> pd.Series:
    """True where total daily drinks exceed the ceiling."""
    return total_drinks(df, count_cols) > ceiling


def per_item_over_mask(df: pd.DataFrame, count_cols: list[str], ceiling: float) -> pd.Series:
    """True where any single beverage item exceeds the per-item ceiling."""
    present = [c for c in count_cols if c in df.columns]
    if not present:
        return pd.Series(False, index=df.index)
    return (df[present] > ceiling).any(axis=1)


def cap_per_item(df: pd.DataFrame, count_cols: list[str], ceiling: float) -> pd.DataFrame:
    """Return a copy with each count clipped to ``ceiling``."""
    out = df.copy()
    present = [c for c in count_cols if c in out.columns]
    out[present] = out[present].clip(upper=ceiling)
    return out


# -----------------------------------------------------------------------------
# Stage 4 - outliers
# -----------------------------------------------------------------------------
def iqr_outlier_mask(values: pd.Series, k: float = 3.0) -> pd.Series:
    """True where value exceeds Q3 + k*IQR (upper-tail outliers)."""
    v = pd.to_numeric(values, errors="coerce")
    q1, q3 = v.quantile(0.25), v.quantile(0.75)
    iqr = q3 - q1
    upper = q3 + k * iqr
    return v > upper


def over_threshold_mask(values: pd.Series, threshold: float) -> pd.Series:
    """True where value strictly exceeds threshold."""
    return pd.to_numeric(values, errors="coerce") > threshold


# -----------------------------------------------------------------------------
# Gate / quiz diagnostic helpers (inventory notebooks; not pipeline stages)
# -----------------------------------------------------------------------------
def gate_yes_but_zero_counts(
    df: pd.DataFrame, gate_col: str, count_cols: list[str]
) -> pd.Series:
    """True where the gate says "Sí" but every related count is 0.

    Example: ``toma_be == "Sí"`` but all energy-drink counts are 0.
    """
    if gate_col not in df.columns:
        return pd.Series(False, index=df.index)
    present = [c for c in count_cols if c in df.columns]
    if not present:
        return pd.Series(False, index=df.index)
    yes = _is_yes(df[gate_col])
    zero = (df[present].clip(lower=0).sum(axis=1) == 0)
    return yes & zero


def gate_no_but_positive_counts(
    df: pd.DataFrame, gate_col: str, count_cols: list[str]
) -> pd.Series:
    """True where the gate says "No" but some related count is > 0.

    These are candidates for recoding the gate to "Sí" (unambiguous fix).
    """
    if gate_col not in df.columns:
        return pd.Series(False, index=df.index)
    present = [c for c in count_cols if c in df.columns]
    if not present:
        return pd.Series(False, index=df.index)
    no = df[gate_col].fillna("").str.strip().str.lower().eq("no")
    positive = (df[present].clip(lower=0).sum(axis=1) > 0)
    return no & positive


def knowledge_straightlining_mask(df: pd.DataFrame, quiz_cols: list[str]) -> pd.Series:
    """True where all (non-null) knowledge quiz answers are identical.

    Only flags rows that answered at least ``min_items`` items, to avoid
    flagging mostly-blank rows.
    """
    present = [c for c in quiz_cols if c in df.columns]
    if len(present) < 2:
        return pd.Series(False, index=df.index)
    sub = df[present]
    nunique = sub.nunique(axis=1, dropna=True)
    answered = sub.notna().sum(axis=1)
    return (nunique == 1) & (answered >= max(3, len(present) // 2))
