import unittest

import pandas as pd

from cafeina_tesis.describe.inferential import (
    UNDER_400_LABEL,
    OVER_400_LABEL,
    build_intake_group_demographic_tables,
    chi_square_independence,
    crosstab_intake_vs_demographic,
    intake_400mg_groups,
)


class TestIntake400mgGroups(unittest.TestCase):
    def test_splits_at_threshold(self):
        mg = pd.Series([0, 400, 400.1, 800])
        groups = intake_400mg_groups(mg, threshold=400)
        self.assertEqual(groups.iloc[0], UNDER_400_LABEL)
        self.assertEqual(groups.iloc[1], UNDER_400_LABEL)
        self.assertEqual(groups.iloc[2], OVER_400_LABEL)
        self.assertEqual(groups.iloc[3], OVER_400_LABEL)


class TestCrosstabChiSquare(unittest.TestCase):
    def test_crosstab_counts_and_column_pct(self):
        demo = pd.Series(["A", "A", "B", "B"])
        intake = pd.Series(
            [UNDER_400_LABEL, OVER_400_LABEL, UNDER_400_LABEL, UNDER_400_LABEL]
        )
        table = crosstab_intake_vs_demographic(demo, intake, variable_name="test")
        row_a = table.loc[table["category"] == "A"].iloc[0]
        self.assertEqual(row_a["under_400_n"], 1)
        self.assertEqual(row_a["over_400_n"], 1)
        # Column %: 1 of 3 in ≤400 group; 1 of 1 in >400 group.
        self.assertEqual(row_a["under_400_pct"], 33.33)
        self.assertEqual(row_a["over_400_pct"], 100.0)
        # Row %: half of category A in each intake group.
        self.assertEqual(row_a["under_400_pct_row"], 50.0)
        self.assertEqual(row_a["over_400_pct_row"], 50.0)

    def test_chi_square_on_independent_table(self):
        demo = pd.Series(["A", "A", "B", "B", "A", "B"])
        intake = pd.Series(
            [
                UNDER_400_LABEL,
                UNDER_400_LABEL,
                UNDER_400_LABEL,
                OVER_400_LABEL,
                OVER_400_LABEL,
                OVER_400_LABEL,
            ]
        )
        result = chi_square_independence(demo, intake)
        self.assertEqual(result["valid_n"], 6)
        self.assertIsNotNone(result["chi2"])
        self.assertIsNotNone(result["p_value"])
        self.assertEqual(result["df"], 1)

    def test_build_tables_from_config(self):
        df = pd.DataFrame(
            {
                "daily_caffeine_mg": [100, 500, 200, 600],
                "QID4": ["Hombre", "Mujer", "Hombre", "Mujer"],
                "QID6": ["1", "2", "1", "2"],
                "QID5": ["A", "B", "A", "B"],
                "QID9": ["Alto", "Bajo", "Alto", "Bajo"],
                "financial_support_primary": ["Beca", "CAE", "Beca", "CAE"],
            }
        )
        config = {
            "thresholds": {"exceeds_400mg": 400, "career_top_n": 10},
            "columns": {
                "gender": "QID4",
                "year_of_study": "QID6",
                "career": "QID5",
                "caffeine_budget": "QID9",
                "intake": {"total": "daily_caffeine_mg"},
            },
            "intake_group_tests": {
                "enabled": True,
                "threshold_mg": 400,
                "demographics": {
                    "gender": "QID4",
                    "year_of_study": "QID6",
                },
            },
        }
        tables = build_intake_group_demographic_tables(df, config)
        self.assertIn("intake_400mg_vs_gender", tables)
        self.assertIn("intake_400mg_demographics_chi2", tables)
        self.assertEqual(len(tables["intake_400mg_demographics_chi2"]), 2)


if __name__ == "__main__":
    unittest.main()
