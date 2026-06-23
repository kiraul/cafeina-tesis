from __future__ import annotations

import unittest
from pathlib import Path

import pandas as pd
from scipy.stats import chi2_contingency

from cafeina_tesis.config import load_config
from cafeina_tesis.describe.derived import add_describe_derived_columns
from cafeina_tesis.describe.inferential import (
    OVER_400_LABEL,
    UNDER_400_LABEL,
    build_intake_group_demographic_tables,
    chi_square_independence,
    intake_400mg_groups,
)
from cafeina_tesis.describe.stats import multiselect_endorsements, parse_multiselect_response

PROJECT_ROOT = Path(__file__).resolve().parents[1]
INTAKE_PATH = PROJECT_ROOT / "data" / "intake" / "responses_with_intake.csv"
DESCRIBE_CONFIG = PROJECT_ROOT / "config" / "describe.yaml"
SAVED_CROSSTAB = PROJECT_ROOT / "data" / "describe" / "tables" / "intake_400mg_vs_financial_support_gratuidad.csv"
SAVED_CHI2 = PROJECT_ROOT / "data" / "describe" / "tables" / "intake_400mg_demographics_chi2.csv"


def _load_analytic_frame() -> tuple[pd.DataFrame, dict]:
    if not INTAKE_PATH.exists():
        raise unittest.SkipTest(f"Intake file not found: {INTAKE_PATH}")
    config = load_config(DESCRIBE_CONFIG)
    df = pd.read_csv(INTAKE_PATH, encoding=config.get("input", {}).get("encoding", "utf-8-sig"))
    return add_describe_derived_columns(df, config), config


@unittest.skipUnless(INTAKE_PATH.exists(), "requires data/intake/responses_with_intake.csv")
class TestFinancialSupportGratuidadOnRealData(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.df, cls.config = _load_analytic_frame()
        cls.support_col = cls.config["columns"]["financial_support"]
        cls.support_opts = cls.config["multiselect_options"][cls.support_col]
        cls.coded = cls.df["financial_support_gratuidad"]
        cls.intake_groups = intake_400mg_groups(
            cls.df["daily_caffeine_mg"],
            float(cls.config.get("intake_group_tests", {}).get("threshold_mg", 400)),
        )

    def test_gratuidad_count_matches_multiselect_endorsement(self) -> None:
        endorsement = multiselect_endorsements(
            self.df[self.support_col],
            "financial_support",
            known_options=self.support_opts,
        )
        grat_endorsed = int(endorsement.loc[endorsement["option"] == "Gratuidad", "n"].iloc[0])
        grat_coded = int((self.coded == "Gratuidad").sum())
        self.assertEqual(grat_coded, grat_endorsed)
        self.assertEqual(grat_coded, 147)

    def test_binary_partition_covers_all_valid_responses(self) -> None:
        valid = self.coded.notna()
        grat = int((self.coded == "Gratuidad").sum())
        no_grat = int((self.coded == "No Gratuidad").sum())
        self.assertEqual(grat + no_grat, int(valid.sum()))
        self.assertEqual(int(valid.sum()), 420)
        self.assertEqual(no_grat, 273)

    def test_manual_parse_matches_derived_column(self) -> None:
        expected = []
        for value in self.df[self.support_col]:
            if pd.isna(value) or str(value).strip() == "":
                expected.append(pd.NA)
            elif "Gratuidad" in parse_multiselect_response(value, self.support_opts):
                expected.append("Gratuidad")
            else:
                expected.append("No Gratuidad")
        pd.testing.assert_series_equal(
            self.coded.reset_index(drop=True),
            pd.Series(expected, name="financial_support_gratuidad"),
            check_names=False,
        )

    def test_gratuidad_with_other_selections_still_counts_as_gratuidad(self) -> None:
        combined = self.df.loc[
            self.df[self.support_col].astype(str).str.contains("Gratuidad", na=False)
            & self.df[self.support_col].astype(str).str.contains(",", na=False),
            self.support_col,
        ]
        self.assertGreater(len(combined), 0, "expected some Gratuidad + other combinations in sample")
        self.assertTrue((self.coded.loc[combined.index] == "Gratuidad").all())

    def test_crosstab_row_and_column_totals_are_consistent(self) -> None:
        tables = build_intake_group_demographic_tables(self.df, self.config)
        crosstab = tables["intake_400mg_vs_financial_support_gratuidad"]
        data = crosstab.loc[crosstab["category"] != "Total"]

        self.assertEqual(int(data["under_400_n"].sum()), 338)
        self.assertEqual(int(data["over_400_n"].sum()), 82)
        self.assertEqual(int(data["total_n"].sum()), 420)
        self.assertEqual(int(data.loc[data["category"] == "Gratuidad", "total_n"].iloc[0]), 147)
        self.assertEqual(int(data.loc[data["category"] == "No Gratuidad", "total_n"].iloc[0]), 273)

        self.assertAlmostEqual(float(data["under_400_pct"].sum()), 100.0, places=2)
        self.assertAlmostEqual(float(data["over_400_pct"].sum()), 100.0, places=2)

        for _, row in data.iterrows():
            self.assertEqual(row["total_n"], row["under_400_n"] + row["over_400_n"])
            if row["total_n"]:
                self.assertAlmostEqual(row["under_400_pct_row"] + row["over_400_pct_row"], 100.0, places=2)

    def test_chi_square_matches_recomputed_contingency_table(self) -> None:
        tables = build_intake_group_demographic_tables(self.df, self.config)
        chi2_row = tables["intake_400mg_demographics_chi2"].query(
            "variable == 'financial_support_gratuidad'"
        ).iloc[0]

        frame = pd.DataFrame(
            {"category": self.coded, "intake_group": self.intake_groups}
        ).dropna()
        contingency = pd.crosstab(frame["category"], frame["intake_group"])
        contingency = contingency[[UNDER_400_LABEL, OVER_400_LABEL]]
        chi2, p_value, df, expected = chi2_contingency(contingency)

        self.assertEqual(int(chi2_row["valid_n"]), int(contingency.to_numpy().sum()))
        self.assertAlmostEqual(float(chi2_row["chi2"]), float(chi2), places=4)
        self.assertEqual(int(chi2_row["df"]), int(df))
        self.assertAlmostEqual(float(chi2_row["p_value"]), float(p_value), places=6)
        self.assertGreaterEqual(float(expected.min()), 5.0)

    def test_chi_square_result_is_significant_and_direction_is_sane(self) -> None:
        result = chi_square_independence(self.coded, self.intake_groups)
        self.assertLess(float(result["p_value"]), 0.05)

        frame = pd.DataFrame(
            {"category": self.coded, "intake_group": self.intake_groups}
        ).dropna()
        rates = (
            frame.assign(is_high=frame["intake_group"] == OVER_400_LABEL)
            .groupby("category")["is_high"]
            .mean()
        )
        self.assertGreater(float(rates["Gratuidad"]), float(rates["No Gratuidad"]))

    @unittest.skipUnless(SAVED_CROSSTAB.exists(), "requires generated describe tables")
    def test_saved_csv_matches_pipeline_output(self) -> None:
        tables = build_intake_group_demographic_tables(self.df, self.config)
        expected = tables["intake_400mg_vs_financial_support_gratuidad"]
        saved = pd.read_csv(SAVED_CROSSTAB)
        compare_cols = [
            "variable",
            "category",
            "under_400_n",
            "over_400_n",
            "under_400_pct",
            "over_400_pct",
            "total_n",
        ]
        pd.testing.assert_frame_equal(saved[compare_cols], expected[compare_cols], check_dtype=False)
        data = saved.loc[saved["category"] != "Total"]
        self.assertEqual(len(data), 2)

    @unittest.skipUnless(SAVED_CHI2.exists(), "requires generated describe tables")
    def test_saved_chi2_summary_matches_pipeline_output(self) -> None:
        tables = build_intake_group_demographic_tables(self.df, self.config)
        expected = tables["intake_400mg_demographics_chi2"].query(
            "variable == 'financial_support_gratuidad'"
        )
        saved = pd.read_csv(SAVED_CHI2).query("variable == 'financial_support_gratuidad'")
        pd.testing.assert_frame_equal(saved.reset_index(drop=True), expected.reset_index(drop=True))


if __name__ == "__main__":
    unittest.main()
