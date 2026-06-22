from __future__ import annotations

from pathlib import Path

from cafeina_tesis.config import load_config
from cafeina_tesis.intake.pipeline import estimate_intake

DEFAULT_CONFIG = Path("config/estimate_intake.yaml")


def main() -> None:
    config_path = DEFAULT_CONFIG
    if not config_path.exists():
        raise SystemExit(f"Config not found: {config_path}")

    config = load_config(config_path)
    input_path = Path(config.get("input", {}).get("path", "data/clean/responses.csv"))
    output_dir = Path(config.get("output", {}).get("dir", "data/intake"))

    if not input_path.exists():
        raise SystemExit(f"Input not found: {input_path}\nRun clean-data first.")

    report = estimate_intake(input_path, output_dir, config)

    print(f"Input:   {report.input_path}")
    print(f"Output:  {report.output_path}")
    if report.n_excluded:
        print(f"Excluded: {report.n_excluded} (see {report.excluded_path})")
    print(f"N:       {report.n_responses} (from {report.n_input_responses} cleaned)")
    print(f"Daily average (mg): mean {report.mean_daily_caffeine_mg}, median {report.median_daily_caffeine_mg}")
    print(f"Additional delta (mg): mean {report.mean_additional_caffeine_mg}, median {report.median_additional_caffeine_mg}")
    print(f"High-day total (mg): mean {report.mean_high_day_caffeine_mg}, median {report.median_high_day_caffeine_mg}")
    print(f"Daily >400 mg: {report.pct_exceeds_400mg}% | >200 mg: {report.pct_exceeds_200mg}%")
    print(f"High-day >400 mg: {report.pct_high_day_exceeds_400mg}% | >200 mg: {report.pct_high_day_exceeds_200mg}%")
    print(f"Any source: {report.pct_any_consumer}%")


if __name__ == "__main__":
    main()
