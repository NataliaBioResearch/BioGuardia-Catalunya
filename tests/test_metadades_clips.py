import unittest

from core.connectors import extreure_data_hora_clip, extreure_ubicacio_clip


class MetadadesClipsTests(unittest.TestCase):
    def test_extreu_data_hora_i_lloc_del_nom_darxiu(self):
        nom_arxiu = "Camera_20261228_1215_Collserola.mp4"

        self.assertEqual(extreure_data_hora_clip(nom_arxiu), ("2026-12-28", "12:15"))
        self.assertEqual(extreure_ubicacio_clip(nom_arxiu), "Collserola")

    def test_no_inventa_lloc_si_no_es_reconeix_al_nom(self):
        self.assertIsNone(extreure_ubicacio_clip("Camera_20261228_1215.mp4"))


if __name__ == "__main__":
    unittest.main()
