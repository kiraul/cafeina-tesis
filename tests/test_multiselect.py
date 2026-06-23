import unittest

import pandas as pd

from cafeina_tesis.describe.stats import multiselect_endorsements, parse_multiselect_response

STOMACH = (
    "Molestias del estómago o problemas gastrointestinales "
    "(como acidez, nausea, dolor de estómago o diarrea)"
)
ADVERSE_OPTIONS = [
    STOMACH,
    "Palpitaciones/taquicardia",
    "Temblores",
    "Dolores de cabeza",
    "Incontinencia/urgencia de orinar",
    "Otro",
]


class TestMultiselectParsing(unittest.TestCase):
    def test_parse_stomach_option_with_internal_commas(self):
        parsed = parse_multiselect_response(STOMACH, ADVERSE_OPTIONS)
        self.assertEqual(parsed, [STOMACH])

    def test_parse_multiple_adverse_effects(self):
        value = f"{STOMACH},Palpitaciones/taquicardia,Dolores de cabeza"
        parsed = parse_multiselect_response(value, ADVERSE_OPTIONS)
        self.assertEqual(parsed, [STOMACH, "Palpitaciones/taquicardia", "Dolores de cabeza"])

    def test_multiselect_endorsements_counts_stomach_once(self):
        series = pd.Series([STOMACH, f"{STOMACH},Temblores"])
        table = multiselect_endorsements(series, "adverse_effects", known_options=ADVERSE_OPTIONS)
        stomach = table.loc[table["option"] == STOMACH].iloc[0]
        self.assertEqual(stomach["n"], 2)
        self.assertEqual(stomach["pct_of_valid"], 100.0)


if __name__ == "__main__":
    unittest.main()
