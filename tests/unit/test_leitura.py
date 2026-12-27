"""Leitura em paralelo e copia do save."""
import os
import sys
import tempfile
import time
import types
import unittest
from datetime import date
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scouting"))
import build_moneyball as bm


class SideJob(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.object(bm.threading, "active_count", return_value=1)
        patch.start()
        self.addCleanup(patch.stop)

    def test_runs_in_another_process(self):
        job = bm._side_job(lambda: (os.getpid(), list(range(200_000))))
        pid, rows = job()
        self.assertNotEqual(pid, os.getpid())
        self.assertEqual(len(rows), 200_000)

    def test_falls_back_when_the_helper_fails(self):
        me = os.getpid()

        def only_here():
            if os.getpid() != me:
                raise RuntimeError("falhou ao lado")
            return "aqui"
        self.assertEqual(bm._side_job(only_here)(), "aqui")

    def test_real_errors_still_show_up(self):
        def broken():
            raise ValueError("save ruim")
        with self.assertRaisesRegex(ValueError, "save ruim"):
            bm._side_job(broken)()


class FrozenCopy(unittest.TestCase):
    def test_game_can_save_during_the_reading(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.object(bm, "SEASONS_DIR", Path(tmp)):
            save = Path(tmp) / "jogo.fm"
            save.write_bytes(b"antes")
            os.utime(save, (time.time() - 60,) * 2)
            with bm._frozen_copy(save) as (copy, stat):
                if copy == save:
                    self.skipTest("disco sem clone")
                save.write_bytes(b"depois!")
                self.assertEqual((copy.name, copy.read_bytes(), stat.st_size), ("jogo.fm", b"antes", 5))
            self.assertEqual(sorted(p.name for p in Path(tmp).iterdir()), ["jogo.fm"])


class SteamLibrary(unittest.TestCase):
    def test_finds_the_game_in_another_library(self):
        with tempfile.TemporaryDirectory() as tmp:
            home, other = Path(tmp) / "Steam/steamapps/common/Football Manager 27", Path(tmp) / "Games"
            home.parent.parent.mkdir(parents=True)
            with mock.patch.object(bm.names, "DEFAULT_FM27_INSTALL_DIR", home):
                self.assertEqual(bm._steam_fm27_dir(), home)
                (home.parent.parent / "libraryfolders.vdf").write_text(f'"libraryfolders" {{ "1" {{ "path"\t\t"{other}" }} }}')
                self.assertEqual(bm._steam_fm27_dir(), home)
                game = other / "steamapps/common/Football Manager 27"
                game.mkdir(parents=True)
                self.assertEqual(bm._steam_fm27_dir(), game)


class Atributos(unittest.TestCase):
    def test_uma_letra_por_atributo(self):
        names = bm._SEARCH_ATTRS
        attrs = types.SimpleNamespace(**{n: 10 for n in names})
        attrs.heading, attrs.finishing, attrs.pace = 20, 1, None
        table = bm._attribute_table(["7", "7", "8", "9", "x"], {
            7: types.SimpleNamespace(attributes=attrs), 8: types.SimpleNamespace(attributes=None)})
        self.assertEqual(list(table["by_uid"]), ["7"])
        read = dict(zip(table["fields"], table["by_uid"]["7"], strict=True))
        self.assertEqual([read[n] for n in ("heading", "finishing", "pace", "passing")], ["T", "A", "-", "J"])


class DivisaoDoAno(unittest.TestCase):
    def _liga(self, nome, ids, ano):
        return [SimpleNamespace(season_start_year=ano, stage_id=ano * 10 + len(nome), competition_name=nome, competition_id=None,
                                round=None, round_index=1, home_team_id=a, away_team_id=b, home_club_uid=a, away_club_uid=b,
                                home_team_slot=0, away_team_slot=0) for a in ids for b in ids if a != b]

    def test_quem_subiu_ja_esta_na_divisao_nova_em_janeiro(self):
        clubs = {n: SimpleNamespace(uid=n, nation_id=1 if n < 20 else 2, gender=None) for n in range(1, 30)}
        jogos = (self._liga("Serie B", range(1, 7), 2027) + self._liga("Serie B", range(2, 8), 2028)
                 + self._liga("League", range(20, 26), 2027) + self._liga("League", range(21, 27), 2028))
        antes, _ = bm._current_schedule(jogos, clubs, {}, 2027, 2027, {1})
        depois, _ = bm._current_schedule(jogos, clubs, {}, 2027, 2028, {1})
        self.assertEqual([k for k in antes if k < 20], [1, 2, 3, 4, 5, 6])
        self.assertEqual(sorted(k for k in depois if k < 20), [2, 3, 4, 5, 6, 7])  # subiu o 7, caiu o 1
        self.assertEqual(sorted(k for k in depois if k >= 20), list(range(20, 26)))  # na Europa ainda vale 2027


class ViradaDeTemporada(unittest.TestCase):
    CLUBES = {u: SimpleNamespace(uid=u, nation_id=n, gender=None, parent_club_uid=None) for u, n in ((1, 55), (2, 55), (3, 44), (4, 44))}

    @staticmethod
    def linha(uid, clube, ano, minutos, **k):
        return SimpleNamespace(player_uid=uid, club_uid=clube, season_year=ano, kind="league", minutes=minutos, team_slot=0,
                               rated_appearances=10, average_rating=7.0, **k)

    @staticmethod
    def jogador(uid, clube):
        return SimpleNamespace(uid=uid, club_uid=clube, team_club_uid=None, team_slot=0)

    def test_calendario_de_cada_pais(self):
        jogo = lambda a, b, ano, dia: SimpleNamespace(date=dia, season_start_year=ano, competition_name="Liga", home_club_uid=a, away_club_uid=b)
        jogos = [jogo(1, 2, 2027, date(2027, m, 1)) for m in range(4, 11)] + [jogo(3, 4, 2027, date(2027, m, 1)) for m in range(8, 13)] + [jogo(3, 4, 2027, date(2028, m, 1)) for m in range(1, 6)] + [jogo(1, 2, 2027, date(2026, 12, 20))]
        self.assertEqual(bm._calendar_nations(jogos, self.CLUBES), {55})
        self.assertEqual(bm.season_key_for_date(date(2027, 12, 26), True), "2027")
        self.assertEqual(bm.season_key_for_date(date(2028, 1, 2), True), "2028")
        self.assertEqual(bm.season_key_for_date(date(2028, 1, 2)), "2027-28")

    def test_usa_a_temporada_passada_so_no_comeco(self):
        J = {u: self.jogador(u, c) for u, c in ((10, 1), (11, 1), (20, 3), (21, 3), (30, None), (31, 2))}
        agg = {10: {"minutes": 90.0}, 20: {"minutes": 1500.0}, 21: {"minutes": 200.0}}
        H = [self.linha(10, 1, 2027, 2700), self.linha(10, 1, 2026, 3000), self.linha(11, 1, 2027, 300), self.linha(11, 1, 2026, 900),
             self.linha(21, 3, 2026, 2000), self.linha(30, 2, 2027, 1200), self.linha(31, 2, 2025, 2000)]
        r = bm._last_season_stats(agg, H, J, self.CLUBES, 2027, {55})
        # 21 fica com os numeros atuais (o time ja jogou bastante); 31 so tem historico velho demais.
        self.assertEqual({u: (a, n, b["minutes"]) for u, (a, n, b) in r.items()},
                         {10: (2027, "2027", 2700.0), 11: (2026, "2026", 900.0), 30: (2027, "2027", 1200.0)})

    def test_liga_em_que_os_numeros_foram_feitos(self):
        J = {10: self.jogador(10, 1)}
        onde = {}
        H = [self.linha(10, 1, 2027, 1500, competition_reference=7), self.linha(10, 1, 2027, 100, competition_reference=8)]
        bm._last_season_stats({}, H, J, self.CLUBES, 2027, {55}, onde)
        self.assertEqual(onde, {10: (7, 2027)})
        comps, rep = {7: SimpleNamespace(name="Série C")}, {(7, 2027): 3500.0}
        self.assertEqual(bm._stats_league((7, 2027), "Série B", None, {}, comps, rep), ("Série C", 3500.0))
        self.assertEqual(bm._stats_league((7, 2027), "Série C", None, {}, comps, rep), (None, None))
        self.assertEqual(bm._stats_league((7, 2027), "Outra", None, {7: "Outra"}, comps, rep), (None, None))
        self.assertEqual(bm._stats_league(None, "Série B", None, {}, comps, rep), (None, None))

    def test_quem_subiu_de_divisao_nao_leva_a_nota_inteira(self):
        modelo = {"target_rep": 5100.0, "target_league": "Série B", "target_club_rep": 3500}
        reguas = {"pool": (45.0, 12.0), "by_league": {"Série B": (45.0, 12.0)}, "other": (45.0, 12.0)}
        base = {"positions": "AMR", "league": "Série B", "league_tier": "loaded", "league_avg_rep": 5100.0, "club_rep": 3500,
                "minutes": 1500, "score_overall": 70.0, "avg_rating": 6.8, "npxg_xa_p90": 0.3}
        mesma, subiu = dict(base), {**base, "stats_league": "Série C", "stats_league_rep": 3700.0}
        for r in (mesma, subiu):
            bm._project_record_to_league(r, modelo, pos_group="W", score_anchors=reguas)
        self.assertEqual(mesma["proj_league_score"], 70.0)
        self.assertLess(subiu["proj_league_score"], 65.0)


class ChanceDeVir(unittest.TestCase):
    def test_compara_com_o_meu_elenco(self):
        def j(rep, clube=1, slot=0):
            return SimpleNamespace(club_uid=clube, team_slot=slot, on_loan=False, reputation=SimpleNamespace(current=rep))
        elenco = [j(4000 + 100 * n) for n in range(11)]
        lim = bm._own_reputation_limits([*elenco, j(9000, clube=2), j(1000, slot=1)], "1")
        self.assertEqual(lim, (4700, 4900))
        self.assertIsNone(bm._own_reputation_limits(elenco[:5], "1"))
        self.assertEqual([bm._chance(r, 0, lim, 3500) for r in (4700, 4900, 5000)], [3, 2, 1])
        self.assertEqual([bm._chance(r, 5000, lim, 3500) for r in (4700, 4900, 5000)], [2, 1, 1])  # clube bem maior
        self.assertIsNone(bm._chance(None, 0, lim, 3500))


if __name__ == "__main__":
    unittest.main()
