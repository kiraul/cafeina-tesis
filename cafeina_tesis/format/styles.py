from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from cafeina_tesis.describe.report import _format_p_value


@dataclass
class TableStyle:
    font_family: str = "DejaVu Sans"
    font_size: float = 9.0
    caption_font_size: float = 10.0
    header_fill: str = "#FFFFFF"
    header_text: str = "#1A1A1A"
    row_alt_fill: str = "#FFFFFF"
    total_row_fill: str = "#FFFFFF"
    text_color: str = "#1A1A1A"
    background: str = "#FFFFFF"
    rule_color: str = "#1A1A1A"
    rule_width: float = 1.0
    caption_above: bool = True
    number_tables: bool = True
    dpi: int = 300

    @classmethod
    def from_config(cls, config: dict[str, Any]) -> TableStyle:
        style = config.get("style", {})
        output = config.get("output", {})
        return cls(
            font_family=style.get("font_family", "DejaVu Sans"),
            font_size=float(style.get("font_size", 9)),
            caption_font_size=float(style.get("caption_font_size", 10)),
            header_fill=style.get("header_fill", "#FFFFFF"),
            header_text=style.get("header_text", "#1A1A1A"),
            row_alt_fill=style.get("row_alt_fill", "#FFFFFF"),
            total_row_fill=style.get("total_row_fill", "#FFFFFF"),
            text_color=style.get("text_color", "#1A1A1A"),
            background=style.get("background", "#FFFFFF"),
            rule_color=style.get("rule_color", "#1A1A1A"),
            rule_width=float(style.get("rule_width", 1.0)),
            caption_above=bool(style.get("caption_above", True)),
            number_tables=bool(style.get("number_tables", True)),
            dpi=int(output.get("dpi", 300)),
        )


NUMERIC_COLUMNS = {
    "n",
    "pct",
    "pct_of_valid",
    "valid_n",
    "mean",
    "sd",
    "median",
    "q1",
    "q3",
    "iqr",
    "min",
    "max",
    "yes_n",
    "yes_pct",
    "exceeded_n",
    "under_400_n",
    "under_400_pct",
    "over_400_n",
    "over_400_pct",
    "total_n",
    "under_400_pct_row",
    "over_400_pct_row",
    "chi2",
    "df",
    "p_value",
    "expected_min",
    "correct_n",
    "correct_pct",
    "no_se_pct",
    "mean_correct",
    "sd_correct",
    "agreement_n",
    "agreement_pct",
    "pct_within_row",
    "pct_within_col",
    "pct_within_tertile",
    "pct_within_knowledge",
    "endorsed_n",
    "mean_daily_caffeine_mg",
    "median_daily_caffeine_mg",
    "mean_high_day_caffeine_mg",
    "median_high_day_caffeine_mg",
    "mean_additional_caffeine_mg",
    "pct_exceeds_200mg",
    "pct_exceeds_400mg",
    "pct_high_day_exceeds_400mg",
    "pct_exceeds_500mg",
    "energy_drink_prevalence_pct",
    "mean_energy_drink_mg",
    "mean_quiz_score",
    "mean_quiz_domain_caffeine_content",
    "mean_quiz_domain_comparative_potency",
    "mean_quiz_domain_safety_risk",
    "mean_quiz_domain_ingredients_myths",
    "mean_units",
    "sd_units",
    "median_units",
    "pct_gt_zero",
    "consumer_n",
    "would_increase_n",
    "would_increase_pct",
    "non_empty_n",
    "pct_correct_mean",
    "max_score",
    "mean_answered",
    "min_answers",
    "mg_per_unit",
    "threshold_mg",
}


def is_total_label(label: str) -> bool:
    return str(label).strip().lower() in {"total", "totales"}


def is_total_row(row_values: list[str]) -> bool:
    first = str(row_values[0]).strip().lower() if row_values else ""
    return is_total_label(first)


def format_p_value_cell(value: Any) -> str:
    if value is None or pd_is_na(value):
        return "—"
    try:
        p = float(value)
    except (TypeError, ValueError):
        return str(value)
    if p >= 0.05:
        return "NS"
    if p < 0.001:
        return "<0.001**"
    return f"{p:.2f}**"


def format_chi2_stats(chi2_row: dict[str, Any]) -> tuple[str, str, str]:
    return (
        format_cell("chi2", chi2_row.get("chi2"), "chi2_summary"),
        format_cell("df", chi2_row.get("df"), "chi2_summary"),
        format_cell("p_value", chi2_row.get("p_value"), "chi2_summary"),
    )


def format_cell(column: str, value: Any, schema: str, *, percent_only: bool = False) -> str:
    if value is None or (isinstance(value, float) and pd_is_na(value)):
        return "—"
    if column == "p_value":
        return format_p_value_cell(value)
    if column in {"pct", "yes_pct", "correct_pct", "no_se_pct", "agreement_pct", "would_increase_pct"} or column.startswith(
        "pct_"
    ):
        try:
            number = float(value)
            if percent_only:
                return f"{number:.1f}"
            return f"{number:.1f}%"
        except (TypeError, ValueError):
            return str(value)
    if column in NUMERIC_COLUMNS:
        try:
            number = float(value)
            if column in {"n", "valid_n", "yes_n", "exceeded_n", "under_400_n", "over_400_n", "total_n", "df", "consumer_n"}:
                if number == int(number):
                    return f"{int(number):,}".replace(",", ".")
            if column == "chi2":
                return f"{number:.4f}"
            return f"{number:.2f}"
        except (TypeError, ValueError):
            return str(value)
    return str(value)


def pd_is_na(value: Any) -> bool:
    if value is None:
        return True
    if isinstance(value, float) and math.isnan(value):
        return True
    return False


def figure_size(n_rows: int, n_cols: int, font_size: float, *, has_group_header: bool = False) -> tuple[float, float]:
    width = min(14.0, max(5.5, 0.8 + n_cols * 1.05))
    if n_cols > 8:
        width = min(18.0, width * 1.05)
    height = max(2.0, 1.0 + n_rows * 0.34)
    if has_group_header:
        height += 0.35
    if font_size < 8:
        height += 0.4
    return width, height
