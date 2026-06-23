import unittest

import pandas as pd

from cafeina_tesis.describe.derived import add_describe_derived_columns


class TestDerivedBinaryDemographics(unittest.TestCase):
    def test_transport_metro_and_gratuidad(self):
        df = pd.DataFrame(
            {
                "QID7": ["Metro,Micro", "Micro", "Metro", ""],
                "QID8": ["Gratuidad,Beca", "Beca", "Gratuidad", None],
            }
        )
        config = {
            "columns": {"transport": "QID7", "financial_support": "QID8"},
            "multiselect_options": {
                "QID7": ["Micro", "Metro", "Auto"],
                "QID8": ["Beca", "Gratuidad", "Crédito estudiantil (CAE, FSCU...)"],
            },
        }
        result = add_describe_derived_columns(df, config)
        self.assertEqual(result["transport_metro"].tolist(), ["Metro", "No Metro", "Metro", pd.NA])
        self.assertEqual(
            result["financial_support_gratuidad"].tolist(),
            ["Gratuidad", "No Gratuidad", "Gratuidad", pd.NA],
        )


if __name__ == "__main__":
    unittest.main()
