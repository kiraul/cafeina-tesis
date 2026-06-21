"""Project paths and YAML config loading.

Centralizes filesystem layout so notebooks and modules never hard-code paths.
All paths are resolved relative to the repository root (the parent of ``src/``),
which keeps things working whether code runs from ``notebooks/`` or the root.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

# Repo root = two levels up from this file: src/cafeina_tesis/config.py -> repo
ROOT = Path(__file__).resolve().parents[2]

CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
EXTERNAL_DIR = DATA_DIR / "external"
PROCESSED_DIR = DATA_DIR / "processed"
QUARANTINE_DIR = DATA_DIR / "quarantine"
OUTPUTS_DIR = ROOT / "outputs"
FIGURES_DIR = OUTPUTS_DIR / "figures"
TABLES_DIR = OUTPUTS_DIR / "tables"
REPORTS_DIR = OUTPUTS_DIR / "reports"
DOCS_DIR = ROOT / "docs"

# Canonical artifact locations
CLEAN_DATASET = PROCESSED_DIR / "responses_clean.parquet"
EXCLUSION_LOG = REPORTS_DIR / "exclusion_log.csv"
CLEANING_SUMMARY = REPORTS_DIR / "cleaning_summary.md"
CRITERIA_SNAPSHOT = PROCESSED_DIR / "exclusion_criteria_used.yaml"


def load_yaml(path: str | Path) -> dict[str, Any]:
    """Load a YAML file into a dict."""
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_config(name: str) -> dict[str, Any]:
    """Load a config file by base name from ``config/``.

    Example: ``load_config("exclusion_criteria")`` loads
    ``config/exclusion_criteria.yaml``.
    """
    return load_yaml(CONFIG_DIR / f"{name}.yaml")


def exclusion_criteria() -> dict[str, Any]:
    return load_config("exclusion_criteria")


def analysis_params() -> dict[str, Any]:
    return load_config("analysis_params")


def column_map() -> dict[str, Any]:
    return load_config("column_map")


def caffeine_content() -> dict[str, Any]:
    return load_config("caffeine_content")


def latest_raw_csv() -> Path:
    """Return the most recent CSV in ``data/raw/`` (by name, descending)."""
    candidates = sorted(RAW_DIR.glob("*.csv"), reverse=True)
    if not candidates:
        raise FileNotFoundError(f"No CSV files found in {RAW_DIR}")
    return candidates[0]


def ensure_dirs() -> None:
    """Create output/processed/quarantine dirs if missing (idempotent)."""
    for d in (PROCESSED_DIR, QUARANTINE_DIR, FIGURES_DIR, TABLES_DIR, REPORTS_DIR):
        d.mkdir(parents=True, exist_ok=True)
