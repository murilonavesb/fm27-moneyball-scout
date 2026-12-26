"""Regras gerais medidas no save e refeitas a cada leitura."""
import random
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scouting"))
import build_moneyball as bm


def world(n, level, minutes=0, age=22, prof=10, peak=120):
    return {str(i): [age, level, peak, minutes, 0, prof, 10, 10] for i in range(n)}


class Rules(unittest.TestCase):
    def run_days(self, *steps):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "r.json.gz"
            for day, w in steps:
                got = bm._update_rules(store, day, w, {})
            return got

    def test_first_reading_has_no_rules_yet(self):
        got = self.run_days(("2027-05-01", world(400, 80)))
        self.assertEqual((got["cresce"], got.get("periodo")), ({}, None))

    def test_short_gap_waits_and_does_not_lose_the_start(self):
        got = self.run_days(("2027-05-01", world(400, 80)), ("2027-05-08", world(400, 81)), ("2027-05-31", world(400, 83)))
        self.assertEqual(got["cresce"]["linha:22"], [400, 3.0])
        self.assertEqual(got["periodo"]["dias"], 30)

    def test_periods_add_up(self):
        got = self.run_days(("2027-05-01", world(400, 80)), ("2027-05-31", world(400, 83)), ("2027-06-30", world(400, 84)))
        self.assertEqual(got["cresce"]["linha:22"], [800, 2.0])
        self.assertEqual((got["periodo"]["de"], got["periodo"]["ate"]), ("2027-05-01", "2027-06-30"))

    def test_older_save_does_not_see_the_future(self):
        got = self.run_days(("2027-05-01", world(400, 80)), ("2027-05-31", world(400, 83)), ("2027-05-10", world(400, 80)))
        self.assertEqual(got["cresce"], {})

    def test_players_at_their_ceiling_are_ignored(self):
        self.assertEqual(bm._growth_sums(world(5, 80, peak=85), world(5, 81, peak=85), 30), {})

    def test_minutes_restart_in_a_new_season(self):
        sums = bm._growth_sums(world(1, 80, 2000), world(1, 80, 200), 30)
        self.assertIn("min21:3", sums)

    def test_weights_recover_what_moved_the_rating(self):
        rnd, rows = random.Random(1), []
        for _ in range(400):
            g, a, gf, ga, ok, bad = rnd.randint(0, 2), rnd.randint(0, 1), rnd.randint(0, 3), rnd.randint(0, 3), rnd.randint(5, 50), rnd.randint(0, 15)
            rows.append(["O", 6.4 + .8 * g + .7 * a - .01 * bad, g, a, gf + g, ga, ok, bad, rnd.randint(0, 1)])
        w = bm._rating_weights(rows + [["GK", 6.5, 0, 0, 1, 1, 9, 1, 0]] * 20)
        self.assertAlmostEqual(w["O"]["gol"], .8, 2)
        self.assertAlmostEqual(w["O"]["errado"], -.01, 3)
        self.assertNotIn("GK", w)


if __name__ == "__main__":
    unittest.main()
