"""Numeros de um jogo tirados da diferenca entre duas leituras do save."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scouting"))
import build_moneyball as bm


def total(games, minutes, passes, shots, goals=0):
    row = dict.fromkeys(bm._TOTAL_FIELDS, 0) | {"minutes": minutes, "passes_attempted": passes, "shots": shots, "goals": goals}
    return [games, *row.values()]


def game(day, minutes, passes, goals=0):
    return [day, 6.5, goals, 0, minutes, "Rival", {"passes": [passes, passes]}]


def read(day, **kinds):
    return {"data": day, "jogadores": {"1": kinds}}


class MatchDetails(unittest.TestCase):
    games = [game("2027-05-01", 90, 20), game("2027-05-08", 60, 12), game("2027-05-12", 90, 30)]

    def test_one_match_between_readings(self):
        got = bm._match_details([read("2027-05-02", league=total(1, 90, 20, 2)), read("2027-05-09", league=total(2, 150, 32, 5))], "1", self.games)
        self.assertEqual({d: s["shots"] for d, s in got.items()}, {"2027-05-01": 2, "2027-05-08": 3})

    def test_two_matches_are_not_split(self):
        got = bm._match_details([read("2027-05-02", league=total(1, 90, 20, 2)), read("2027-05-13", league=total(3, 240, 62, 9))], "1", self.games)
        self.assertEqual(list(got), ["2027-05-01"])

    def test_league_and_cup_in_the_same_gap(self):
        got = bm._match_details([read("2027-05-02", league=total(1, 90, 20, 2)),
                                 read("2027-05-13", league=total(2, 150, 32, 3), cup=total(1, 90, 30, 4))], "1", self.games)
        self.assertEqual({d: s["shots"] for d, s in got.items()}, {"2027-05-01": 2, "2027-05-08": 1, "2027-05-12": 4})

    def test_numbers_that_do_not_match_are_ignored(self):
        self.assertEqual(bm._match_details([read("2027-05-02", league=total(1, 90, 21, 2))], "1", self.games), {})

    def test_new_season_starts_from_zero(self):
        got = bm._match_details([read("2027-04-01", league=total(9, 800, 200, 9)), read("2027-05-02", league=total(1, 90, 20, 2))], "1", self.games)
        self.assertEqual(got["2027-05-01"]["shots"], 2)

    def test_store_keeps_readings_once_and_hides_the_future(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = Path(tmp) / "h.json"

            def row(n, minutes, passes, shots):
                return {"1": {"nome": "A", "attrs": {"pace": 50}, "temporadas": [], "jogos": [g[:6] + [dict(g[6])] for g in self.games[:n]],
                              "totais": {"league": total(n, minutes, passes, shots)}}}
            for _ in range(2):
                bm._save_growth(store, "2027-05-02", row(1, 90, 20, 2))
            got = bm._save_growth(store, "2027-05-09", row(2, 150, 32, 5))
            self.assertEqual([g[6]["stats"]["shots"] for g in got["jogadores"]["1"]["jogos"]], [2, 3])
            self.assertEqual(len(bm.json.loads(store.read_text())["leituras"]), 2)
            self.assertEqual(bm._save_growth(store, "2027-05-02", row(1, 90, 20, 2))["datas"], ["2027-05-02"])


class MentoringSince(unittest.TestCase):
    def test_counts_only_the_current_group(self):
        g = {"2027-05-01": {"1": ["2", "3"]}, "2027-06-01": {"1": ["4", "5"]}, "2027-06-10": {"1": ["5", "4"]}, "2027-07-01": {}}
        self.assertEqual(bm._group_since(g, "1", "2027-06-10"), "2027-06-01")
        self.assertIsNone(bm._group_since(g, "1", "2027-07-01"))
        self.assertIsNone(bm._group_since(g, "9", "2027-06-10"))


if __name__ == "__main__":
    unittest.main()
