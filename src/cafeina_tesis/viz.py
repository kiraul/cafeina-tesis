"""Standard figures for the thesis.

Matplotlib/seaborn helpers with consistent styling. Figures are saved to
``outputs/figures/`` via :func:`save_fig`. Colors are left to the active
theme/rcParams so light/dark rendering both work.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from . import config


def set_style() -> None:
    """Apply a clean default style for thesis figures."""
    try:
        import seaborn as sns

        sns.set_theme(context="notebook", style="whitegrid")
    except ImportError:
        plt.style.use("seaborn-v0_8-whitegrid")


def save_fig(fig: plt.Figure, name: str, dpi: int = 200) -> Path:
    """Save a figure to outputs/figures/ as PNG (and return the path)."""
    config.ensure_dirs()
    path = config.FIGURES_DIR / (name if name.endswith((".png", ".pdf")) else f"{name}.png")
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    return path


def cleaning_funnel(funnel: list[tuple[str, int]], ax=None):
    """Horizontal bar 'funnel' of rows remaining after each cleaning stage."""
    stages = [s for s, _ in funnel]
    counts = [n for _, n in funnel]
    if ax is None:
        _, ax = plt.subplots(figsize=(8, 0.6 * len(stages) + 1))
    ax.barh(range(len(stages)), counts)
    ax.set_yticks(range(len(stages)))
    ax.set_yticklabels(stages)
    ax.invert_yaxis()
    ax.set_xlabel("Rows remaining")
    ax.set_title("Cleaning funnel")
    for i, n in enumerate(counts):
        ax.text(n, i, f" {n}", va="center")
    return ax


def distribution(series: pd.Series, title: str = "", bins: int = 30, ax=None):
    """Histogram of a numeric series (e.g. cafeina_mg_dia)."""
    if ax is None:
        _, ax = plt.subplots(figsize=(7, 4))
    pd.to_numeric(series, errors="coerce").dropna().plot.hist(bins=bins, ax=ax)
    ax.set_title(title or getattr(series, "name", "distribution"))
    return ax
