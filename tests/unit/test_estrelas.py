import sys
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scouting"))
import build_moneyball as bm  # noqa: E402


class EstrelasTest(unittest.TestCase):
    def test_regua_da_liga(self):
        recs = [{"uid": str(i), "nivel": 90 + i % 11, "potencial": 100, "league": "C", "minutes": 900} for i in range(110)]
        novo = {"uid": "x", "nivel": 200, "potencial": None, "league": "A", "minutes": 900}
        stars = bm._to_stars([recs, [novo, recs[0]]], "C", "1")
        self.assertEqual(stars(95), 3.0)
        self.assertGreater(novo["nivel"], 5)
        self.assertIsNone(novo["potencial"])
        self.assertLess(recs[0]["nivel"], 3)

    def test_liga_pequena_nao_inventa(self):
        rec = {"uid": "1", "nivel": 90, "potencial": 95, "league": "C", "minutes": 0}
        bm._to_stars([[rec]], "C", "1")
        self.assertIsNone(rec["nivel"])

    def test_veterano_nao_cresce(self):
        ab = NS(current=98, potential=119)
        self.assertEqual(bm._ability(NS(age=39, ability=ab))["potencial"], 98)
        self.assertEqual(bm._ability(NS(age=22, ability=ab))["potencial"], 119)
        self.assertEqual(bm._ability(NS(age=22)), {"nivel": None, "potencial": None})


if __name__ == "__main__":
    unittest.main()
