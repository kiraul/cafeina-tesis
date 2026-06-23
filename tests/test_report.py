import unittest

from cafeina_tesis.describe.report import render_report


class TestRenderReport(unittest.TestCase):
    def test_includes_intake_group_chi2_section(self):
        summary = {
            "generated_at": "2026-01-01T00:00:00+00:00",
            "n": 100,
            "highlights": {
                "demographics": {"age": {"mean": 20, "sd": 2, "median": 20, "n": 100}},
                "intake": {
                    "mean_daily_caffeine_mg": 250,
                    "median_daily_caffeine_mg": 200,
                    "pct_exceeds_400mg": 20.0,
                    "pct_exceeds_200mg": 50.0,
                    "pct_any_consumer": 95.0,
                },
                "intake_groups": {"threshold_mg": 400, "under_400_n": 80, "over_400_n": 20},
                "intake_group_chi2": [
                    {
                        "variable": "gender",
                        "valid_n": 100,
                        "chi2": 1.5,
                        "df": 1,
                        "p_value": 0.22,
                    },
                    {
                        "variable": "caffeine_budget",
                        "valid_n": 100,
                        "chi2": 12.0,
                        "df": 2,
                        "p_value": 0.002,
                    },
                ],
                "knowledge": {"mean_quiz_score": 8.0, "max_score": 16, "pct_correct_mean": 50.0},
            },
            "table_files": [
                "tables/intake_400mg_demographics_chi2.csv",
                "tables/intake_400mg_vs_gender.csv",
                "tables/gender.csv",
            ],
        }
        report = render_report(summary)
        self.assertIn("## Demographics by 400 mg intake", report)
        self.assertIn("≤400 mg/day (n=80)", report)
        self.assertIn("| caffeine_budget |", report)
        self.assertIn("Significant at α = 0.05: caffeine_budget", report)
        self.assertIn("### Intake group comparisons", report)


if __name__ == "__main__":
    unittest.main()
