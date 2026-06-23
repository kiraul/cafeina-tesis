from __future__ import annotations

from pathlib import Path

import pandas as pd

from cafeina_tesis.format.registry import get_table_meta
from cafeina_tesis.format.render import render_table_png
from cafeina_tesis.format.styles import TableStyle, format_p_value_cell


def test_render_frequency_table_png(tmp_path: Path):
    df = pd.DataFrame(
        {
            "variable": ["gender", "gender"],
            "value": ["Hombre", "Mujer"],
            "n": [155, 255],
            "pct": [36.82, 60.57],
            "valid_n": [421, 421],
        }
    )
    meta = get_table_meta("gender", df, analytic_n=421)
    style = TableStyle(dpi=100)
    output = tmp_path / "gender.png"
    render_table_png(df, meta, style, output, table_number=1)
    assert output.exists()
    assert output.stat().st_size > 0


def test_render_intake_crosstab_png(tmp_path: Path):
    df = pd.DataFrame(
        {
            "variable": ["gender", "gender", "gender"],
            "category": ["Hombre", "Mujer", "Total"],
            "under_400_n": [124, 207, 339],
            "under_400_pct": [36.58, 61.06, 100.0],
            "over_400_n": [31, 48, 82],
            "over_400_pct": [37.8, 58.54, 100.0],
            "total_n": [155, 255, 421],
            "under_400_pct_row": [80.0, 81.18, None],
            "over_400_pct_row": [20.0, 18.82, None],
        }
    )
    meta = get_table_meta("intake_400mg_vs_gender", df, analytic_n=421)
    style = TableStyle(dpi=100)
    output = tmp_path / "intake_400mg_vs_gender.png"
    render_table_png(df, meta, style, output, table_number=2)
    assert output.exists()
    assert output.stat().st_size > 0


def test_format_p_value_ns_and_significant():
    assert format_p_value_cell(0.27) == "NS"
    assert format_p_value_cell(0.02) == "0.02**"
    assert format_p_value_cell(0.0005) == "<0.001**"


def test_render_intake_crosstab_with_chi2(tmp_path: Path):
    df = pd.DataFrame(
        {
            "category": ["Hombre", "Mujer"],
            "under_400_pct": [36.58, 61.06],
            "over_400_pct": [37.8, 58.54],
            "under_400_n": [124, 207],
            "over_400_n": [31, 48],
            "total_n": [155, 255],
        }
    )
    meta = get_table_meta("intake_400mg_vs_gender", df, analytic_n=421)
    chi2_row = {"chi2": 0.5227, "df": 2, "p_value": 0.77}
    output = tmp_path / "intake_crosstab_chi2.png"
    render_table_png(df, meta, TableStyle(dpi=100), output, chi2_row=chi2_row)
    assert output.exists()
