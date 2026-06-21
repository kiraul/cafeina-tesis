"""Derived variables computed AFTER cleaning.

Authoritative home for:
    * ``compute_caffeine_mg``  - total daily caffeine (mg) from beverage counts
      (also used by the cleaning Stage 4 outlier check).
    * ``knowledge_tier``       - split SC0 into low/mid/high groups.
    * ``add_derived``          - convenience that attaches all derived columns.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import config


def compute_caffeine_mg(
    df: pd.DataFrame,
    cmap: dict | None = None,
    content: dict | None = None,
) -> pd.Series:
    """Total daily caffeine in mg = sum(count_i * mg_per_serving_i).

    Uses the ACTUAL consumption counts only (not the hypothetical block).
    Missing/blank counts are treated as 0. Counts are expected to already be
    numeric (cleaning coerces them); we coerce defensively here too.
    """
    cmap = cmap or config.column_map()
    content = content or config.caffeine_content()

    # Flatten the caffeine content map: semantic_col -> mg
    mg_by_col: dict[str, float] = {}
    for family in ("energy_drinks", "coffee", "tea", "soda", "bars"):
        mg_by_col.update(content.get(family, {}) or {})

    total = pd.Series(0.0, index=df.index)
    for col, mg in mg_by_col.items():
        if col in df.columns:
            counts = pd.to_numeric(df[col], errors="coerce").fillna(0).clip(lower=0)
            total = total + counts * float(mg)
    return total


def knowledge_tier(
    score: pd.Series,
    grouping: str = "tertile",
    custom_cutoffs: list[float] | None = None,
    labels: dict | None = None,
) -> pd.Series:
    """Categorize knowledge score into ordered groups.

    Args:
        score: numeric SC0 series.
        grouping: ``tertile`` | ``median`` | ``custom``.
        custom_cutoffs: e.g. ``[6, 11]`` -> low<=6, 7..11 mid, >11 high.
        labels: dict with ``low``/``mid``/``high`` display labels.
    """
    labels = labels or {"low": "low", "mid": "mid", "high": "high"}
    s = pd.to_numeric(score, errors="coerce")

    if grouping == "median":
        med = s.median()
        cats = np.where(s <= med, labels["low"], labels["high"])
        return pd.Series(pd.Categorical(cats, categories=[labels["low"], labels["high"]],
                                        ordered=True), index=s.index)

    if grouping == "custom" and custom_cutoffs:
        lo, hi = custom_cutoffs[0], custom_cutoffs[-1]
        cats = np.select(
            [s <= lo, (s > lo) & (s <= hi), s > hi],
            [labels["low"], labels["mid"], labels["high"]],
            default=np.nan,
        )
        return pd.Series(pd.Categorical(cats, categories=[labels["low"], labels["mid"], labels["high"]],
                                        ordered=True), index=s.index)

    # default: tertiles
    try:
        cats = pd.qcut(s, 3, labels=[labels["low"], labels["mid"], labels["high"]])
    except ValueError:
        # not enough distinct values for 3 bins; fall back to median split
        return knowledge_tier(s, grouping="median", labels=labels)
    return cats


def add_derived(
    df: pd.DataFrame,
    cmap: dict | None = None,
    content: dict | None = None,
    params: dict | None = None,
) -> pd.DataFrame:
    """Attach all derived analysis columns to a (cleaned) DataFrame."""
    cmap = cmap or config.column_map()
    content = content or config.caffeine_content()
    params = params or config.analysis_params()

    out = df.copy()
    if "cafeina_mg_dia" not in out.columns:
        out["cafeina_mg_dia"] = compute_caffeine_mg(out, cmap, content)

    k = params.get("knowledge", {})
    out["conocimiento_nivel"] = knowledge_tier(
        out.get("conocimiento_score"),
        grouping=k.get("grouping", "tertile"),
        custom_cutoffs=k.get("custom_cutoffs"),
        labels=k.get("labels", {"low": "low", "mid": "mid", "high": "high"}),
    )

    limit = params.get("caffeine", {}).get("recommended_daily_limit_mg", 400)
    if params.get("caffeine", {}).get("flag_exceeds_limit", True):
        out["supera_limite_400mg"] = out["cafeina_mg_dia"] > limit

    # Energy-drink consumer flag
    be_cols = cmap["groups"].get("energy_drink_counts", [])
    present = [c for c in be_cols if c in out.columns]
    if present:
        out["be_consumidor"] = out[present].clip(lower=0).sum(axis=1) > 0

    return out
