from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from cafeina_tesis.config import load_config
from cafeina_tesis.intake.compute import apply_thresholds, compute_intake, load_caffeine_key
from cafeina_tesis.intake.exclusions import build_implausible_intake_mask


@dataclass
class IntakeReport:
    input_path: str
    output_path: str
    excluded_path: str | None
    caffeine_key_path: str
    generated_at: str
    n_input_responses: int
    n_responses: int
    n_excluded: int
    exclusion_counts: dict[str, int]
    mean_daily_caffeine_mg: float
    median_daily_caffeine_mg: float
    mean_additional_caffeine_mg: float
    median_additional_caffeine_mg: float
    mean_high_day_caffeine_mg: float
    median_high_day_caffeine_mg: float
    pct_exceeds_400mg: float
    pct_exceeds_200mg: float
    pct_high_day_exceeds_400mg: float
    pct_high_day_exceeds_200mg: float
    pct_any_consumer: float

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def estimate_intake(
    input_path: Path,
    output_dir: Path,
    config: dict[str, Any],
) -> IntakeReport:
    encoding = config.get("input", {}).get("encoding", "utf-8-sig")
    key_path = Path(config.get("caffeine_key", "config/caffeine_key.yaml"))
    key_config = load_caffeine_key(key_path)

    df = pd.read_csv(input_path, encoding=encoding)
    n_input = len(df)
    df = compute_intake(df, key_config)
    df = apply_thresholds(df, config.get("thresholds", {}))

    exclusion_config = config.get("exclusion", {})
    implausible_mask, exclusion_reasons, exclusion_counts = build_implausible_intake_mask(
        df, key_config, exclusion_config
    )

    output = config.get("output", {})
    output_dir.mkdir(parents=True, exist_ok=True)
    excluded_path: str | None = None
    if implausible_mask.any():
        excluded = df.loc[implausible_mask].copy()
        excluded["_exclusion_reasons"] = exclusion_reasons.loc[implausible_mask]
        excluded_file = output_dir / output.get("excluded_file", "excluded.csv")
        excluded.to_csv(excluded_file, index=False)
        excluded_path = str(excluded_file)

    kept = df.loc[~implausible_mask].copy()

    output_path = output_dir / output.get("responses_file", "responses_with_intake.csv")
    kept.to_csv(output_path, index=False)

    daily = kept["daily_caffeine_mg"]
    additional = kept["additional_caffeine_mg"]
    high_day = kept["high_day_caffeine_mg"]
    report = IntakeReport(
        input_path=str(input_path),
        output_path=str(output_path),
        excluded_path=excluded_path,
        caffeine_key_path=str(key_path),
        generated_at=datetime.now(timezone.utc).isoformat(),
        n_input_responses=n_input,
        n_responses=len(kept),
        n_excluded=int(implausible_mask.sum()),
        exclusion_counts=exclusion_counts,
        mean_daily_caffeine_mg=round(float(daily.mean()), 2),
        median_daily_caffeine_mg=round(float(daily.median()), 2),
        mean_additional_caffeine_mg=round(float(additional.mean()), 2),
        median_additional_caffeine_mg=round(float(additional.median()), 2),
        mean_high_day_caffeine_mg=round(float(high_day.mean()), 2),
        median_high_day_caffeine_mg=round(float(high_day.median()), 2),
        pct_exceeds_400mg=round(float(kept["exceeds_400mg"].mean() * 100), 2),
        pct_exceeds_200mg=round(float(kept["exceeds_200mg"].mean() * 100), 2),
        pct_high_day_exceeds_400mg=round(float(kept["high_day_exceeds_400mg"].mean() * 100), 2),
        pct_high_day_exceeds_200mg=round(float(kept["high_day_exceeds_200mg"].mean() * 100), 2),
        pct_any_consumer=round(float(kept["any_caffeine_consumer"].mean() * 100), 2),
    )

    report_path = output_dir / output.get("report_file", "intake_report.json")
    report_path.write_text(json.dumps(report.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
    return report
