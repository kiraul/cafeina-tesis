from __future__ import annotations

from pathlib import Path

from cafeina_tesis.config import load_config
from cafeina_tesis.describe.pipeline import run_descriptive_stats
from cafeina_tesis.intake.pipeline import estimate_intake

DEFAULT_CONFIG = Path("config/describe.yaml")
INTAKE_CONFIG = Path("config/estimate_intake.yaml")


def main() -> None:
    config_path = DEFAULT_CONFIG
    if not config_path.exists():
        raise SystemExit(f"Config not found: {config_path}")

    config = load_config(config_path)
    intake_path = Path(config.get("input", {}).get("responses_path", "data/intake/responses_with_intake.csv"))
    output_dir = Path(config.get("output", {}).get("dir", "data/describe"))

    if not intake_path.exists():
        if not INTAKE_CONFIG.exists():
            raise SystemExit(
                f"Intake data not found: {intake_path}\nRun estimate-intake first."
            )
        intake_config = load_config(INTAKE_CONFIG)
        clean_path = Path(intake_config.get("input", {}).get("path", "data/clean/responses.csv"))
        if not clean_path.exists():
            raise SystemExit(f"Cleaned data not found: {clean_path}\nRun clean-data first.")
        print("Intake file missing — running estimate-intake first...")
        estimate_intake(clean_path, Path(intake_config.get("output", {}).get("dir", "data/intake")), intake_config)

    summary = run_descriptive_stats(intake_path, output_dir, config)

    print(f"Input:  {summary['input_path']}")
    print(f"Output: {output_dir}")
    print(f"N:      {summary['n']}")
    print(f"Tables: {len(summary['table_files'])} files in {output_dir / 'tables'}")
    print(f"Report: {output_dir / config.get('output', {}).get('report_file', 'describe_report.md')}")


if __name__ == "__main__":
    main()
