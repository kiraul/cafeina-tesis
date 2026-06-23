from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from cafeina_tesis.format.pipeline import run_table_export


def test_pipeline_exports_manifest(tmp_path: Path):
    describe_dir = tmp_path / "describe"
    tables_dir = describe_dir / "tables"
    tables_dir.mkdir(parents=True)
    output_dir = tmp_path / "formatted"

    pd.DataFrame(
        {"variable": ["gender"], "value": ["Hombre"], "n": [10], "pct": [100.0], "valid_n": [10]}
    ).to_csv(tables_dir / "gender.csv", index=False)

    pd.DataFrame({"variable": ["age_years"], "n": [10], "mean": [20.5], "sd": [1.2], "median": [20.0]}).to_csv(
        tables_dir / "age_summary.csv", index=False
    )

    with (describe_dir / "summary.json").open("w", encoding="utf-8") as handle:
        json.dump({"n": 10}, handle)

    config = {
        "input": {"describe_dir": str(describe_dir), "tables_dir": "tables", "summary_file": "summary.json"},
        "output": {"dir": str(output_dir), "dpi": 100},
        "style": {"language": "es", "number_tables": True},
        "selection": {"mode": "all"},
    }

    report = run_table_export(config)
    assert report.count == 2
    assert (output_dir / "gender.png").exists()
    assert (output_dir / "age_summary.png").exists()
    manifest_path = output_dir / "manifest.json"
    assert manifest_path.exists()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["exported_count"] == 2
    assert manifest["analytic_n"] == 10


def test_pipeline_section_selection(tmp_path: Path):
    describe_dir = tmp_path / "describe"
    tables_dir = describe_dir / "tables"
    tables_dir.mkdir(parents=True)
    output_dir = tmp_path / "formatted"

    pd.DataFrame(
        {"variable": ["gender"], "value": ["Hombre"], "n": [10], "pct": [100.0], "valid_n": [10]}
    ).to_csv(tables_dir / "gender.csv", index=False)
    pd.DataFrame({"measure": ["x"], "threshold_mg": [400], "scope": ["all"], "n": [10], "exceeded_n": [2], "pct": [20.0]}).to_csv(
        tables_dir / "exceedance.csv", index=False
    )

    config = {
        "input": {"describe_dir": str(describe_dir), "tables_dir": "tables"},
        "output": {"dir": str(output_dir), "dpi": 100},
        "style": {"number_tables": False},
        "selection": {"mode": "sections", "sections": ["Sample and demographics"]},
    }

    report = run_table_export(config)
    assert report.count == 1
    assert (output_dir / "gender.png").exists()
    assert not (output_dir / "exceedance.png").exists()
