from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import pandas as pd

from cafeina_tesis.format.registry import TableMeta
from cafeina_tesis.format.styles import format_cell, format_chi2_stats, is_total_label


@dataclass
class TableLayout:
    headers: list[str]
    rows: list[list[str]]
    group_header: str | None = None
    group_column_start: int = 1
    group_column_count: int = 0
    footnote_lines: list[str] = field(default_factory=list)
    text_columns: set[int] = field(default_factory=lambda: {0})
    total_rows: set[int] = field(default_factory=set)


def _footnote_lines(meta: TableMeta) -> list[str]:
    if meta.schema == "chi2_summary" or meta.schema == "intake_crosstab":
        return [
            "**P < 0,05",
            "gl, grados de libertad; NS, no significativo",
        ]
    if meta.footnote:
        return [meta.footnote]
    return []


def _skip_total(df: pd.DataFrame, schema: str) -> pd.DataFrame:
    if schema != "intake_crosstab":
        return df
    label_col = "category" if "category" in df.columns else "value"
    if label_col not in df.columns:
        return df
    mask = df[label_col].astype(str).str.strip().str.lower().isin({"total", "totales"})
    return df.loc[~mask].copy()


def build_layout(df: pd.DataFrame, meta: TableMeta, chi2_row: dict[str, Any] | None = None) -> TableLayout:
    builder = {
        "frequency": _layout_frequency,
        "multiselect": _layout_multiselect,
        "numeric_summary": _layout_numeric_summary,
        "gate_prevalence": _layout_gate_prevalence,
        "exceedance": _layout_exceedance,
        "intake_crosstab": _layout_intake_crosstab,
        "chi2_summary": _layout_chi2_summary,
        "stratified": _layout_stratified,
        "crosstab": _layout_crosstab,
        "generic": _layout_generic,
    }
    fn = builder.get(meta.schema, _layout_generic)
    layout = fn(_skip_total(df, meta.schema), meta, chi2_row)
    if not layout.footnote_lines:
        layout.footnote_lines = _footnote_lines(meta)
    return layout


def _layout_frequency(df: pd.DataFrame, meta: TableMeta, chi2_row: dict[str, Any] | None) -> TableLayout:
    rows: list[list[str]] = []
    total_rows: set[int] = set()
    for _, row in df.iterrows():
        label = str(row.get("value", ""))
        if is_total_label(label):
            total_rows.add(len(rows))
        rows.append(
            [
                label,
                format_cell("pct", row.get("pct"), meta.schema),
            ]
        )
    return TableLayout(
        headers=["Categoría", "%"],
        rows=rows,
        text_columns={0},
        total_rows=total_rows,
    )


def _layout_multiselect(df: pd.DataFrame, meta: TableMeta, chi2_row: dict[str, Any] | None) -> TableLayout:
    rows = [
        [str(row.get("option", "")), format_cell("pct_of_valid", row.get("pct_of_valid"), meta.schema)]
        for _, row in df.iterrows()
    ]
    return TableLayout(headers=["Opción", "% (válidos)"], rows=rows, text_columns={0})


def _layout_numeric_summary(df: pd.DataFrame, meta: TableMeta, chi2_row: dict[str, Any] | None) -> TableLayout:
    row = df.iloc[0]
    headers = [meta.column_labels.get(col, col) for col in meta.display_columns]
    values = [format_cell(col, row[col], meta.schema) for col in meta.display_columns]
    return TableLayout(headers=headers, rows=[values], text_columns=set())


def _layout_gate_prevalence(df: pd.DataFrame, meta: TableMeta, chi2_row: dict[str, Any] | None) -> TableLayout:
    rows = [
        [
            str(row.get("source", row.get("column", ""))),
            format_cell("yes_pct", row.get("yes_pct"), meta.schema),
        ]
        for _, row in df.iterrows()
    ]
    return TableLayout(headers=["Fuente", "% (sí)"], rows=rows, text_columns={0})


def _layout_exceedance(df: pd.DataFrame, meta: TableMeta, chi2_row: dict[str, Any] | None) -> TableLayout:
    rows = [
        [
            str(row.get("measure", "")),
            format_cell("threshold_mg", row.get("threshold_mg"), meta.schema),
            format_cell("pct", row.get("pct"), meta.schema),
        ]
        for _, row in df.iterrows()
    ]
    return TableLayout(headers=["Medida", "Umbral (mg)", "%"], rows=rows, text_columns={0})


def _layout_intake_crosstab(
    df: pd.DataFrame,
    meta: TableMeta,
    chi2_row: dict[str, Any] | None,
) -> TableLayout:
    stats = format_chi2_stats(chi2_row) if chi2_row else ("", "", "")
    rows: list[list[str]] = []
    for row_num, (_, row) in enumerate(df.iterrows()):
        category = str(row.get("category", ""))
        if row_num == 0:
            rows.append(
                [
                    category,
                    format_cell("under_400_pct", row.get("under_400_pct"), meta.schema, percent_only=True),
                    format_cell("over_400_pct", row.get("over_400_pct"), meta.schema, percent_only=True),
                    stats[0],
                    stats[1],
                    stats[2],
                ]
            )
        else:
            rows.append(
                [
                    f"  {category}",
                    format_cell("under_400_pct", row.get("under_400_pct"), meta.schema, percent_only=True),
                    format_cell("over_400_pct", row.get("over_400_pct"), meta.schema, percent_only=True),
                    "",
                    "",
                    "",
                ]
            )
    return TableLayout(
        headers=["", "≤400 mg (%)", ">400 mg (%)", "χ²", "gl", "P"],
        rows=rows,
        group_header="Grupo de ingesta diaria (mg/día)",
        group_column_start=1,
        group_column_count=2,
        text_columns={0},
    )


def _layout_chi2_summary(df: pd.DataFrame, meta: TableMeta, chi2_row: dict[str, Any] | None) -> TableLayout:
    rows = []
    for _, row in df.iterrows():
        rows.append(
            [
                str(row.get("variable", "")),
                format_cell("valid_n", row.get("valid_n"), meta.schema),
                format_cell("chi2", row.get("chi2"), meta.schema),
                format_cell("df", row.get("df"), meta.schema),
                format_cell("p_value", row.get("p_value"), meta.schema),
            ]
        )
    return TableLayout(
        headers=["Variable", "n válido", "χ²", "gl", "P"],
        rows=rows,
        text_columns={0},
    )


def _layout_stratified(df: pd.DataFrame, meta: TableMeta, chi2_row: dict[str, Any] | None) -> TableLayout:
    headers = [meta.column_labels.get(col, col) for col in meta.display_columns]
    rows = [
        [format_cell(col, row[col], meta.schema) for col in meta.display_columns]
        for _, row in df.iterrows()
    ]
    numeric_cols = {idx for idx, col in enumerate(meta.display_columns) if idx > 1}
    return TableLayout(headers=headers, rows=rows, text_columns={0, 1})


def _layout_crosstab(df: pd.DataFrame, meta: TableMeta, chi2_row: dict[str, Any] | None) -> TableLayout:
    headers = [meta.column_labels.get(col, col) for col in meta.display_columns]
    rows = [
        [format_cell(col, row[col], meta.schema) for col in meta.display_columns]
        for _, row in df.iterrows()
    ]
    return TableLayout(headers=headers, rows=rows, text_columns={0, 1})


def _layout_generic(df: pd.DataFrame, meta: TableMeta, chi2_row: dict[str, Any] | None) -> TableLayout:
    headers = [meta.column_labels.get(col, col) for col in meta.display_columns]
    rows = [
        [format_cell(col, row[col], meta.schema) for col in meta.display_columns]
        for _, row in df.iterrows()
    ]
    return TableLayout(headers=headers, rows=rows, text_columns={0})
