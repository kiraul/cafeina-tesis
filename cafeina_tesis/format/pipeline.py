from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from cafeina_tesis.describe.table_sections import group_table_keys
from cafeina_tesis.format.registry import get_table_meta
from cafeina_tesis.format.render import render_table_png
from cafeina_tesis.format.styles import TableStyle


@dataclass
class FormatReport:
    output_dir: Path
    exported: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.exported)


def get_describe_dir(config: dict[str, Any]) -> Path:
    return Path(config.get("input", {}).get("describe_dir", "data/describe"))


def get_tables_dir(config: dict[str, Any]) -> Path:
    describe_dir = get_describe_dir(config)
    tables_subdir = config.get("input", {}).get("tables_dir", "tables")
    return describe_dir / tables_subdir


def get_format_output_dir(config: dict[str, Any]) -> Path:
    return Path(config.get("output", {}).get("dir", "data/formatted_tables"))


def list_available_tables(tables_dir: Path) -> list[str]:
    if not tables_dir.is_dir():
        return []
    return sorted(path.stem for path in tables_dir.glob("*.csv"))


def resolve_selected_tables(config: dict[str, Any], tables_dir: Path) -> list[str]:
    available = list_available_tables(tables_dir)
    selection = config.get("selection", {})
    mode = selection.get("mode", "all")

    if mode == "all" or not mode:
        return available

    if mode == "sections":
        sections = selection.get("sections", [])
        if not sections:
            return available
        grouped = dict(group_table_keys(available))
        selected: list[str] = []
        for section in sections:
            selected.extend(grouped.get(section, []))
        return sorted(set(selected))

    if mode == "tables":
        chosen = selection.get("tables", [])
        return [key for key in chosen if key in available]

    return available


def load_summary(describe_dir: Path, config: dict[str, Any]) -> dict[str, Any] | None:
    summary_name = config.get("input", {}).get("summary_file", "summary.json")
    summary_path = describe_dir / summary_name
    if not summary_path.exists():
        return None
    with summary_path.open(encoding="utf-8") as handle:
        return json.load(handle)


def load_analytic_n(describe_dir: Path, config: dict[str, Any]) -> int | None:
    summary = load_summary(describe_dir, config)
    if not summary:
        return None
    n = summary.get("n")
    return int(n) if n is not None else None


def build_chi2_lookup(summary: dict[str, Any] | None) -> dict[str, dict[str, Any]]:
    if not summary:
        return {}
    rows = summary.get("highlights", {}).get("intake_group_chi2", [])
    return {str(row["variable"]): row for row in rows if row.get("variable")}


def chi2_variable_for_table(table_key: str) -> str | None:
    prefix = "intake_400mg_vs_"
    if table_key.startswith(prefix):
        return table_key[len(prefix) :]
    return None


def run_table_export(config: dict[str, Any]) -> FormatReport:
    describe_dir = get_describe_dir(config)
    tables_dir = get_tables_dir(config)
    output_dir = get_format_output_dir(config)
    style = TableStyle.from_config(config)
    language = config.get("style", {}).get("language", "es")

    report = FormatReport(output_dir=output_dir)
    if not tables_dir.is_dir():
        report.errors.append(f"Tables directory not found: {tables_dir}")
        return report

    selected = resolve_selected_tables(config, tables_dir)
    if not selected:
        report.errors.append(f"No CSV tables found in {tables_dir}")
        return report

    analytic_n = load_analytic_n(describe_dir, config)
    summary = load_summary(describe_dir, config)
    chi2_lookup = build_chi2_lookup(summary)
    manifest_entries: list[dict[str, Any]] = []

    for index, table_key in enumerate(selected, start=1):
        csv_path = tables_dir / f"{table_key}.csv"
        try:
            df = pd.read_csv(csv_path)
            meta = get_table_meta(table_key, df, analytic_n=analytic_n, language=language)
            png_path = output_dir / f"{table_key}.png"
            chi2_var = chi2_variable_for_table(table_key)
            chi2_row = chi2_lookup.get(chi2_var) if chi2_var else None
            render_table_png(
                df,
                meta,
                style,
                png_path,
                table_number=index if style.number_tables else None,
                chi2_row=chi2_row,
            )
            report.exported.append(table_key)
            manifest_entries.append(
                {
                    "table_key": table_key,
                    "caption": meta.caption,
                    "schema": meta.schema,
                    "source_csv": str(csv_path),
                    "output_png": str(png_path),
                }
            )
        except Exception as exc:  # noqa: BLE001 — collect per-table errors for CLI report
            report.errors.append(f"{table_key}: {exc}")

    manifest = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "describe_dir": str(describe_dir),
        "output_dir": str(output_dir),
        "analytic_n": analytic_n,
        "exported_count": len(report.exported),
        "tables": manifest_entries,
        "errors": report.errors,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    with (output_dir / "manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=False)
        handle.write("\n")

    return report
