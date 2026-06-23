from __future__ import annotations

import pandas as pd

from cafeina_tesis.format.registry import detect_schema, get_table_meta


def test_detect_frequency_schema():
    df = pd.DataFrame({"variable": ["gender"], "value": ["Hombre"], "n": [10], "pct": [50.0], "valid_n": [20]})
    assert detect_schema(df, "gender") == "frequency"


def test_detect_intake_crosstab_schema():
    df = pd.DataFrame(
        {
            "category": ["Hombre"],
            "under_400_n": [5],
            "under_400_pct": [50.0],
            "over_400_n": [2],
            "over_400_pct": [20.0],
            "total_n": [7],
        }
    )
    assert detect_schema(df, "intake_400mg_vs_gender") == "intake_crosstab"


def test_detect_chi2_schema_override():
    df = pd.DataFrame(
        {
            "variable": ["gender"],
            "column": ["QID4"],
            "valid_n": [100],
            "under_400_n": [80],
            "over_400_n": [20],
            "chi2": [1.2],
            "df": [1],
            "p_value": [0.27],
            "expected_min": [5.0],
        }
    )
    assert detect_schema(df, "intake_400mg_demographics_chi2") == "chi2_summary"


def test_spanish_column_labels():
    df = pd.DataFrame({"value": ["Hombre"], "n": [10], "pct": [50.0], "valid_n": [20]})
    meta = get_table_meta("gender", df, analytic_n=20)
    assert meta.column_labels["pct"] == "%"
    assert meta.column_labels["value"] == "Categoría"
    assert "N analítico = 20" in meta.footnote
