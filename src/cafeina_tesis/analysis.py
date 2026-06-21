"""Hypothesis tests and group comparisons (post-cleaning).

Thin, well-documented wrappers around scipy/statsmodels so the analysis
notebooks stay readable and the statistical choices are explicit and
configurable via ``config/analysis_params.yaml``.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats


@dataclass
class TestResult:
    name: str
    statistic: float
    pvalue: float
    n: int
    extra: dict

    def __str__(self) -> str:
        return (
            f"{self.name}: stat={self.statistic:.4f}, p={self.pvalue:.4g}, "
            f"n={self.n}"
        )


def correlation(
    x: pd.Series, y: pd.Series, method: str = "spearman"
) -> TestResult:
    """Correlation between two numeric series, dropping pairwise NaNs.

    H1 of the thesis: knowledge score vs. daily caffeine mg (expect negative).
    """
    df = pd.DataFrame({"x": pd.to_numeric(x, errors="coerce"),
                       "y": pd.to_numeric(y, errors="coerce")}).dropna()
    if method == "pearson":
        r, p = stats.pearsonr(df["x"], df["y"])
    else:
        r, p = stats.spearmanr(df["x"], df["y"])
    return TestResult(f"{method}_correlation", float(r), float(p), len(df), {})


def group_comparison(
    values: pd.Series,
    groups: pd.Series,
    test: str = "mannwhitney",
    normality_test: str = "shapiro",
) -> TestResult:
    """Compare a numeric outcome between two groups.

    Used for high- vs. low-knowledge caffeine consumption (Objective 3).
    If ``test == "auto"``, picks t-test when both groups look normal, else
    Mann-Whitney U.
    """
    df = pd.DataFrame({"v": pd.to_numeric(values, errors="coerce"), "g": groups}).dropna()
    levels = [g for g in df["g"].unique()]
    if len(levels) != 2:
        # collapse ordered tiers to extremes if more than 2 present
        ordered = list(pd.Series(df["g"]).cat.categories) if hasattr(df["g"], "cat") else sorted(levels)
        levels = [ordered[0], ordered[-1]]
    a = df.loc[df["g"] == levels[0], "v"]
    b = df.loc[df["g"] == levels[1], "v"]

    chosen = test
    if test == "auto":
        def _normal(s):
            if len(s) < 3:
                return False
            return stats.shapiro(s).pvalue > 0.05 if normality_test == "shapiro" else True
        chosen = "ttest" if (_normal(a) and _normal(b)) else "mannwhitney"

    if chosen == "ttest":
        stat, p = stats.ttest_ind(a, b, equal_var=False)
    else:
        stat, p = stats.mannwhitneyu(a, b, alternative="two-sided")
    return TestResult(
        f"{chosen}_{levels[0]}_vs_{levels[1]}", float(stat), float(p), len(df),
        {"group_a": str(levels[0]), "group_b": str(levels[1]),
         "median_a": float(a.median()), "median_b": float(b.median())},
    )


def chi_square(cat_a: pd.Series, cat_b: pd.Series) -> TestResult:
    """Chi-square test of independence between two categoricals.

    Used for knowledge tier x exceeds-limit, knowledge x adverse-effect, etc.
    """
    table = pd.crosstab(cat_a, cat_b)
    chi2, p, dof, _ = stats.chi2_contingency(table)
    return TestResult("chi_square", float(chi2), float(p), int(table.values.sum()),
                      {"dof": int(dof), "table": table})
