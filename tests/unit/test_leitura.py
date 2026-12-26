"""Leitura em paralelo e copia do save."""
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path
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
            with mock.patch.object(bm, "DEFAULT_FM27_INSTALL_DIR", home):
                self.assertEqual(bm._steam_fm27_dir(), home)
                (home.parent.parent / "libraryfolders.vdf").write_text(f'"libraryfolders" {{ "1" {{ "path"\t\t"{other}" }} }}')
                self.assertEqual(bm._steam_fm27_dir(), home)
                game = other / "steamapps/common/Football Manager 27"
                game.mkdir(parents=True)
                self.assertEqual(bm._steam_fm27_dir(), game)


if __name__ == "__main__":
    unittest.main()
