import unittest

import pandas as pd

from unittest.mock import patch

from scripts.sincronitzar_catalunya import (
    normalitzar_moment_utc,
    normalitzar_registres_externs,
    obtenir_paquet_ambiental_complet,
)


class NormalitzacioDadesExternesTests(unittest.TestCase):
    def test_converteix_marca_temporal_amb_fus_a_utc(self):
        self.assertEqual(
            normalitzar_moment_utc("2026-12-16T10:24:00+01:00"),
            ("2026-12-16", "09:24"),
        )

    def test_no_inventa_hora_sense_fus_horari(self):
        self.assertEqual(
            normalitzar_moment_utc("2026-12-16"),
            ("2026-12-16", "N/D"),
        )

    def test_neteja_atributs_no_observats_en_registres_antics(self):
        df = pd.DataFrame([{
            "notes": "Sincronitzat automàticament (iNat ID: 123)",
            "sensor": "iNaturalist",
            "qualitat_prova": "🟢 Alta (Xarxa Pública CAT)",
            "validacio": "✅ Validat",
            "nom_cientific": "Turdus merula",
            "hora_utc": "12:00",
            "estat_uicn": "🟢 Risc mínim / Sense amenaça",
            "estat_ecologic": "✅ Autòctona",
            "estat_sanitari": "✅ Sa / Normal",
            "benestar_animal": "😌 Conducta natural / Relaxat",
            "accio": "Observació directa",
            "temp_c": 18.2,
            "estat_terreny_sat": "Cobertura territorial verificada",
            "llindar_ambiental": "🟢 DINS DE LLINDAR AMBIENTAL PERMÈS",
        }])

        netejat = normalitzar_registres_externs(df).iloc[0]

        self.assertEqual(netejat["hora_utc"], "N/D")
        self.assertEqual(netejat["validacio"], "⏳ Pendent")
        self.assertEqual(netejat["estat_uicn"], "⚪ Estat UICN no verificat")
        self.assertEqual(netejat["estat_ecologic"], "⚪ Origen no verificat")
        self.assertEqual(netejat["estat_sanitari"], "No avaluat")
        self.assertEqual(netejat["accio"], "No documentada a la font")
        self.assertEqual(netejat["temp_c"], "N/D")
        self.assertEqual(netejat["estat_terreny_sat"], "N/D")
        self.assertEqual(netejat["llindar_ambiental"], "N/D")
        self.assertIn("hora i fus horari no recuperables", netejat["notes"])

    def test_conserva_dades_dorigen_en_registre_nou(self):
        df = pd.DataFrame([{
            "notes": "Sincronitzat automàticament (iNat ID: 456)",
            "qualitat_prova": "iNaturalist · grau Research",
            "validacio": "✅ Validat",
            "nom_cientific": "Turdus merula",
            "hora_utc": "09:24",
            "lluna_%": "N/D",
            "estat_uicn": "⚪ Estat UICN no verificat",
            "estat_ecologic": "✅ Autòctona (iNaturalist)",
            "estat_sanitari": "No avaluat",
            "temp_c": "N/D",
        }])

        conservat = normalitzar_registres_externs(df).iloc[0]

        self.assertEqual(conservat["hora_utc"], "09:24")
        self.assertEqual(conservat["estat_ecologic"], "✅ Autòctona (iNaturalist)")
        self.assertEqual(conservat["qualitat_prova"], "iNaturalist · grau Research")

    @patch("scripts.sincronitzar_catalunya.requests.get")
    def test_cache_meteo_separa_hores_delmateix_dia(self, mock_get):
        mock_get.return_value.json.return_value = {}
        cache = {}

        obtenir_paquet_ambiental_complet(
            41.3874, 2.1686, "2026-12-16", "09:00", cache_meteo=cache
        )
        obtenir_paquet_ambiental_complet(
            41.3874, 2.1686, "2026-12-16", "10:00", cache_meteo=cache
        )

        self.assertIn("41.39_2.17_2026-12-16_09:00", cache)
        self.assertIn("41.39_2.17_2026-12-16_10:00", cache)


if __name__ == "__main__":
    unittest.main()
