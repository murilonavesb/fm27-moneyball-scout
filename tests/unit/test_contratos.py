"""Substitutos sugeridos para quem fica sem contrato."""
import sys
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scouting"))
import build_moneyball as bm


GOOD = {"tackle_pct": 80, "interceptions_p90": 3, "poss_won_p90": 10, "pass_pct": 85, "tackles_cmp_p90": 1.5}


def man(uid, **k):
    return {"uid": uid, "name": uid, "age": 25, "club_rep": 2500, "minutes": 900, "avg_rating": 7.0, "wage": 300, "nivel": 2.2,
            "tracking_reliable": True, "contract_end": "2027-12-31", **GOOD, **k}


def level(x):
    """Todas as estatisticas do volante em um ponto da escala do elenco de fundo."""
    return {k: v * x for k, v in GOOD.items()}


# Elenco de fundo que forma a regua: caro demais para ser sugerido.
WORLD = [man(f"m{i}", wage=99999, **level(0.5 + i / 50)) for i in range(51)]


class Replacements(unittest.TestCase):
    def find(self, *pool, group="DM", mine=None, spare=100, fee=0, **k):
        me = {"wage": 321, "nivel": 2.2, "minutes": 2000, **GOOD, **(mine or {})}
        return bm._replacements(me, group, [*WORLD, *pool], 2700, spare, fee, "2027-06-19", **k)

    def pick(self, *pool, **k):
        return [r["uid"] for r in self.find(*pool, **k)["l"]]

    def test_best_three_first(self):
        self.assertEqual(self.pick(*(man(str(i), **level(0.8 + i / 20)) for i in range(5))), ["4", "3", "2"])

    def test_out_of_reach_is_ignored(self):
        self.assertEqual(self.pick(man("caro", wage=400), man("grande", club_rep=5000), man("longo", contract_end="2029-12-31"), man("sem", contract_end=None),
                                   man("velho", age=34), man("fraco", nivel=1.0), man("meu", is_hull=True), man("pouco", minutes=100)), [])

    def test_league_weighs_but_never_filters(self):
        pool = [man("fraca", league_rep_proxy=2500), man("igual", league_rep_proxy=4300), man("forte", league_rep_proxy=6000)]
        got = self.find(*pool, league_rep=4300)
        self.assertEqual([(r["uid"], r["forca"]) for r in got["l"]], [("forte", 1), ("igual", 0), ("fraca", -1)])
        self.assertNotIn("ligas", got["filtro"])

    def test_search_gets_a_minimum_per_stat_that_the_three_pass(self):
        got = self.find(*(man(str(i), **level(1 + i / 50)) for i in range(10)))
        self.assertEqual([f["key"] for f in got["filtro"]["estat"]], got["chaves"])
        self.assertEqual((got["filtro"]["sal"], got["filtro"]["min"]), (371, 450))
        for r in got["l"]:
            for f, v in zip(got["filtro"]["estat"], r["s"]):
                self.assertGreaterEqual(v, f["value"])

    def test_better_match_but_dearer_is_shown_apart(self):
        got = self.find(man("cabe", **level(0.85)), man("caro", wage=900), man("igual", wage=900, **level(0.85)), spare=0)
        self.assertEqual(([r["uid"] for r in got["l"]], [r["uid"] for r in got["acima"]]), (["cabe"], ["caro"]))

    def test_follows_what_my_player_is_good_at(self):
        got = self.find(mine={"pass_pct": 120, "tackles_cmp_p90": 0.5})
        self.assertEqual(got["chaves"][:4], ["tackle_pct", "interceptions_p90", "poss_won_p90", "pass_pct"])
        a, b = man("ladrao", pass_pct=60, tackles_cmp_p90=2.2), man("passador", pass_pct=125, tackles_cmp_p90=0.8)
        self.assertEqual(self.pick(a, b, mine={"pass_pct": 120, "tackles_cmp_p90": 0.5})[0], "passador")
        self.assertEqual(self.pick(a, b, mine={"pass_pct": 50, "tackles_cmp_p90": 2.2})[0], "ladrao")

    def test_player_without_stats_asks_for_the_middle_of_the_position(self):
        got = bm._replacements({"wage": 321}, "DM", [*WORLD, man("a")], 2700, 0, 0, "2027-06-19")
        self.assertTrue(got["sem_dado"])
        self.assertEqual([r["uid"] for r in got["l"]], ["a"])

    def test_few_minutes_and_poor_data_weigh_less(self):
        up = level(1.2)
        best = {"mine": up}
        self.assertEqual(self.pick(man("curto", minutes=460, **up), man("longo", minutes=2500, **up), **best), ["longo", "curto"])
        self.assertEqual(self.pick(man("sem_dado", tracking_reliable=False), man("com_dado")), ["com_dado", "sem_dado"])

    def test_striker_counts_goals_without_penalties(self):
        self.assertEqual(bm._stat({"goals_p90": 0.8, "penalties_scored_p90": 0.3}, "npg_p90"), 0.5)
        self.assertEqual(bm._TRAITS["ST"][0], ("goals_p90", "npg_p90", "conversion_pct"))

    def test_fewer_goals_conceded_is_better(self):
        pool = [{"minutes": 5000, "goals_allowed_p90": i / 10} for i in range(1, 21)]
        ruler = bm._Ruler(pool, "GK")
        self.assertGreater(ruler.place(pool[0], "goals_allowed_p90"), ruler.place(pool[-1], "goals_allowed_p90"))
        self.assertLess(ruler.floor("goals_allowed_p90", 80), ruler.floor("goals_allowed_p90", 30))

    def test_two_wonderkids_besides_the_three(self):
        kid = {"age": 19, "nivel": 0.8, "potencial": 5.0, **level(0.85)}
        got = self.find(man("pronto"), man("a", **kid), man("b", **kid), man("c", **{**kid, "potencial": 4.0}), man("velho", **{**kid, "age": 23}),
                        man("comum", **{**kid, "potencial": 3.0}), man("caro", **{**kid, "wage": 900}))
        self.assertEqual([r["uid"] for r in got["l"]], ["pronto"])
        self.assertEqual([r["uid"] for r in got["jovens"]], ["a", "b"])
        self.assertEqual((got["filtro_jovens"]["idade"], got["filtro_jovens"]["estat"][0]), (21, {"key": "potencial", "op": "min", "value": 4.0}))

    def test_wonderkid_must_be_able_to_overtake_my_player(self):
        kid = man("a", age=19, nivel=0.8, potencial=4.2)
        self.assertEqual(self.find(kid, mine={"nivel": 4.6})["jovens"], [])

    def test_nobody_is_suggested_twice(self):
        got = self.find(man("a", age=20, potencial=5.0))
        self.assertEqual(([r["uid"] for r in got["l"]], got["jovens"]), (["a"], []))

    def test_fee_opens_long_contracts(self):
        self.assertEqual(self.pick(man("a", contract_end="2030-12-31", value=5000), fee=6000), ["a"])


class NextMove(unittest.TestCase):
    def test_only_signed_moves_still_to_start(self):
        def e(club, start):
            return SimpleNamespace(club_uid=club, start=date.fromisoformat(start))

        def pl(*chain):
            return SimpleNamespace(club_uid=1, contract=SimpleNamespace(chain=chain))
        self.assertEqual(bm._next_move(pl(e(1, "2026-01-01"), e(9, "2027-07-09")), "2027-06-30").club_uid, 9)
        self.assertIsNone(bm._next_move(pl(e(9, "2025-01-01"), e(1, "2026-01-01")), "2027-06-30"))
        self.assertIsNone(bm._next_move(pl(e(1, "2027-08-01")), "2027-06-30"))
        self.assertIsNone(bm._next_move(SimpleNamespace(club_uid=1, contract=None), "2027-06-30"))


if __name__ == "__main__":
    unittest.main()
