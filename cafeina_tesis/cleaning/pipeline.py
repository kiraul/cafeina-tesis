from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from cafeina_tesis.cleaning.filters import apply_filters, build_filter_rules
from cafeina_tesis.qualtrics import QualtricsExport, load_qualtrics_export


@dataclass
class CleaningReport:
    input_path: str
    output_dir: str
    generated_at: str
    raw_responses: int
    kept_responses: int
    excluded_responses: int
    exclusion_counts: dict[str, int]
    dropped_columns: list[str]
    exclusion_note: str = (
        "exclusion_counts are non-mutually-exclusive; one response may match several rules."
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _drop_columns(df: pd.DataFrame, columns: list[str]) -> tuple[pd.DataFrame, list[str]]:
    present = [column for column in columns if column in df.columns]
    return df.drop(columns=present), present


def clean_survey_data(
    input_path: Path,
    output_dir: Path,
    config: dict[str, Any],
) -> CleaningReport:
    encoding = config.get("input", {}).get("encoding", "utf-8-sig")
    export = load_qualtrics_export(input_path, encoding=encoding)
    rules = build_filter_rules(export.responses, config)
    kept, excluded, exclusion_counts = apply_filters(export.responses, rules)

    drop_columns = config.get("columns", {}).get("drop", [])
    kept, dropped_kept = _drop_columns(kept, drop_columns)
    excluded, dropped_excluded = _drop_columns(excluded, drop_columns)
    dropped_columns = sorted(set(dropped_kept + dropped_excluded))

    output = config.get("output", {})
    output_dir.mkdir(parents=True, exist_ok=True)

    kept.to_csv(output_dir / output.get("responses_file", "responses.csv"), index=False)
    excluded.to_csv(output_dir / output.get("excluded_file", "excluded.csv"), index=False)
    export.codebook.to_csv(output_dir / output.get("codebook_file", "codebook.csv"), index=False)

    report = CleaningReport(
        input_path=str(input_path),
        output_dir=str(output_dir),
        generated_at=datetime.now(timezone.utc).isoformat(),
        raw_responses=len(export.responses),
        kept_responses=len(kept),
        excluded_responses=len(excluded),
        exclusion_counts=exclusion_counts,
        dropped_columns=dropped_columns,
    )
    report_path = output_dir / output.get("report_file", "cleaning_report.json")
    report_path.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return report
