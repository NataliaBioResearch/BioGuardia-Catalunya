import unittest
from datetime import date

import pandas as pd

from core.analysis import calcular_indicadors_resum, filtrar_periode


class FiltrarPeriodeTests(unittest.TestCase):
    def setUp(self):
        self.registres = pd.DataFrame(
            {
                "data_utc": [
                    "2025-01-01",
                    "2025-01-15",
                    "2025-02-01",
                    "Sense data",
                    "N/D",
                ],
                "especie": ["A", "B", "C", "D", "E"],
            }
        )

    def test_inclou_extrems_i_exclou_dates_fora_de_periode(self):
        result = filtrar_periode(
            self.registres, date(2025, 1, 1), date(2025, 1, 31)
        )
        self.assertEqual(result["especie"].tolist(), ["A", "B"])

    def test_registres_sense_data_exclosos_per_defecte(self):
        result = filtrar_periode(
            self.registres, date(2025, 1, 1), date(2025, 1, 31)
        )
        self.assertFalse(result["especie"].isin(["D", "E"]).any())

    def test_registres_sense_data_inclosos_només_si_solicitat(self):
        result = filtrar_periode(
            self.registres,
            date(2025, 1, 1),
            date(2025, 1, 31),
            incloure_sense_data=True,
        )
        self.assertEqual(result["especie"].tolist(), ["A", "B", "D", "E"])

    def test_indicadors_no_compten_registres_sense_data_com_a_esforc_temporal(self):
        indicadors = calcular_indicadors_resum(
            pd.DataFrame(
                {
                    "data_utc": ["2025-01-01", "2025-01-03", "Sense data"],
                    "edat_sexe": ["Cria", "Adult", "Immadur"],
                    "nom_cientific": ["A", "A", "B"],
                }
            )
        )
        self.assertEqual(indicadors["registres_datats"], 2)
        self.assertEqual(indicadors["dies_calendari"], 3)
        self.assertEqual(indicadors["registres_per_100_dies"], 66.7)
        self.assertEqual(indicadors["deteccions_juvenils"], 2)
        self.assertEqual(indicadors["proporcio_juvenils"], 66.7)
        self.assertAlmostEqual(indicadors["shannon"], 0.6365, places=4)
        self.assertEqual(indicadors["taxons_identificats"], 2)

    def test_shannon_exclou_registres_sense_taxo_identificat(self):
        indicadors = calcular_indicadors_resum(
            pd.DataFrame(
                {
                    "data_utc": ["2025-01-01", "2025-01-02", "2025-01-03"],
                    "edat_sexe": ["Adult", "Adult", "Adult"],
                    "nom_cientific": ["A", "B", "N/D"],
                }
            )
        )
        self.assertAlmostEqual(indicadors["shannon"], 0.6931, places=4)
        self.assertEqual(indicadors["taxons_identificats"], 2)

    def test_shannon_no_disponible_si_no_hi_ha_taxons_identificats(self):
        indicadors = calcular_indicadors_resum(
            pd.DataFrame(
                {
                    "data_utc": ["2025-01-01"],
                    "edat_sexe": ["Adult"],
                    "nom_cientific": ["N/D"],
                }
            )
        )
        self.assertIsNone(indicadors["shannon"])

    def test_indicador_temporal_no_disponible_si_no_hi_ha_dates(self):
        indicadors = calcular_indicadors_resum(
            pd.DataFrame(
                {
                    "data_utc": ["Sense data"],
                    "edat_sexe": ["Adult"],
                    "nom_cientific": ["A"],
                }
            )
        )
        self.assertIsNone(indicadors["registres_per_100_dies"])


if __name__ == "__main__":
    unittest.main()
