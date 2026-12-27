"""Build progressive season Moneyball CSVs and JSON datasets directly from FM27 .fm saves.

This is the entry point. Each step lives in its own file in `moneyball/`.
"""

from __future__ import annotations

import argparse
import fcntl
import gc
import json
import os
import shutil
import subprocess
import time
import warnings
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

if __package__:
    from .moneyball import (
        archive, catalog, club, common, growth, leagues, metrics, names, paths, player_stats,
        projection, records, scoring, snapshot, training,
    )
else:
    from moneyball import (
        archive, catalog, club, common, growth, leagues, metrics, names, paths, player_stats,
        projection, records, scoring, snapshot, training,
    )

# The server, the in-game tab and the tests reach every step through this file.
for _step in (archive, catalog, club, common, growth, leagues, metrics, names, paths, player_stats,
              projection, records, scoring, snapshot, training):
    globals().update({name: value for name, value in vars(_step).items() if not name.startswith("__")})


def list_fm_saves(games_dir: Path = DEFAULT_GAMES_DIR) -> list[dict[str, Any]]:
    """Return non-backup .fm saves sorted newest-first."""
    if not games_dir.exists():
        return []
    saves: list[dict[str, Any]] = []
    for path in games_dir.glob("*.fm"):
        name_lower = path.name.lower()
        if "last save overwrite backup" in name_lower or name_lower.startswith(".") or path.is_symlink():
            continue
        try:
            if not path.is_file():
                continue
            stat = path.stat()
        except OSError:
            # FM replaces the file while saving.
            continue
        saves.append(
            {
                "name": path.name,
                "path": str(path),
                "mtime": stat.st_mtime,
                "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
                "size_mb": round(stat.st_size / (1024 * 1024), 1),
            }
        )
    saves.sort(key=lambda item: float(item["mtime"]), reverse=True)
    return saves


def pick_latest_save(games_dir: Path = DEFAULT_GAMES_DIR) -> Path:
    saves = list_fm_saves(games_dir)
    if not saves:
        raise FileNotFoundError(f"No .fm save files found in {games_dir}")
    return Path(saves[0]["path"])


def _load_seasons_index() -> dict[str, Any]:
    idx_path = SEASONS_DIR / "index.json"
    if not idx_path.exists():
        return {"latest_season": None, "seasons": []}
    try:
        return json.loads(idx_path.read_text(encoding="utf-8"))
    except Exception:
        return {"latest_season": None, "seasons": []}


def _update_seasons_index(
    save_path: Path,
    save_stat: os.stat_result,
    snapshot: dict[str, Any],
) -> None:
    season_key = snapshot["season_key"]
    index = _load_seasons_index()
    entries: list[dict[str, Any]] = [
        e for e in index.get("seasons", []) if e.get("season") != season_key
    ]
    entries.append(
        {
            "season": season_key,
            "in_game_date": snapshot["game_date_str"],
            "save_file": save_path.name,
            "save_path": str(save_path),
            "save_mtime": save_stat.st_mtime,
            "club_name": snapshot["managed_name"],
            "club_short_name": snapshot["managed_short"],
            "club_uid": snapshot["managed_uid"],
            "updated_at": datetime.now().isoformat(timespec="seconds"),
        }
    )
    entries.sort(key=lambda e: str(e.get("season", "")), reverse=True)
    _write_json_atomic(SEASONS_DIR / "index.json", {"latest_season": season_key, "seasons": entries}, indent=2)


@contextmanager
def archive_lock(*, wait=True):
    """Serialize the in-game worker, command line and dashboard importers."""
    SEASONS_DIR.mkdir(parents=True, exist_ok=True)
    with (SEASONS_DIR / ".import.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        yield


def _settled_stat(path: Path, quiet: float = 2.0, limit: float = 60.0) -> os.stat_result:
    """Espera o FM terminar de gravar: o arquivo precisa ficar parado por alguns segundos."""
    end = time.monotonic() + limit
    stat = path.stat()
    while time.time() - stat.st_mtime < quiet and time.monotonic() < end:
        time.sleep(0.5)
        stat = path.stat()
    return stat


@contextmanager
def _frozen_copy(save_path: Path) -> Any:
    """Copia instantanea do save (clone do APFS), para o jogo poder salvar durante a leitura.

    Sem clone possivel, le o proprio save, como antes.
    """
    stat = _settled_stat(save_path)
    folder = SEASONS_DIR / ".leitura"
    shutil.rmtree(folder, ignore_errors=True)
    copy = folder / save_path.name
    try:
        folder.mkdir()
        done = subprocess.run(["/bin/cp", "-c", str(save_path), str(copy)], capture_output=True, check=False).returncode == 0
        after = save_path.stat()
        same = (after.st_mtime_ns, after.st_size, after.st_ino) == (stat.st_mtime_ns, stat.st_size, stat.st_ino)
    except OSError:
        done = same = False
    try:
        yield (copy if done and same else save_path), stat
    finally:
        shutil.rmtree(folder, ignore_errors=True)


def build_from_save(save_path: Path) -> dict[str, Any]:
    """Read a .fm save directly, archive its season snapshot, and update latest app data."""
    save_path = Path(save_path).expanduser().resolve()
    if not save_path.exists():
        raise FileNotFoundError(f"Save file not found: {save_path}")

    collecting = gc.isenabled()
    with archive_lock():
        warnings.simplefilter("ignore")
        # Milhoes de objetos ficam vivos ate o fim: procurar lixo no meio so gasta tempo.
        gc.disable()
        try:
            with _frozen_copy(save_path) as (copy, save_stat):
                snapshot = _load_save_snapshot(copy, *load_fm27_names())
            meta = write_archive(save_path, save_stat, snapshot,
                                 SEASONS_DIR / snapshot["season_key"], APP_DATA_DIR)
        finally:
            if collecting:
                gc.enable()
        _update_seasons_index(save_path, save_stat, snapshot)
        return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Moneyball scouting data from FM27 .fm save.")
    parser.add_argument("--save", help="Path to a .fm save file (defaults to newest FM27 save)")
    parser.add_argument("--pick", action="store_true", help="Interactively choose from local .fm saves")
    parser.add_argument("--meta-out", help=argparse.SUPPRESS)
    args = parser.parse_args()
    meta_out = Path(args.meta_out) if args.meta_out else None

    try:
        if args.save:
            save_path = Path(args.save)
        elif args.pick:
            saves = list_fm_saves()
            if not saves:
                raise SystemExit(f"No .fm saves found in {DEFAULT_GAMES_DIR}")
            for idx, s in enumerate(saves, start=1):
                print(f"[{idx}] {s['name']} ({s['modified']}, {s['size_mb']} MB)")
            choice = input("Select save number [1]: ").strip() or "1"
            save_path = Path(saves[int(choice) - 1]["path"])
        else:
            save_path = pick_latest_save()

        meta = build_from_save(save_path)
    except Exception as exc:
        if meta_out is not None:
            _write_json_atomic(meta_out, {"ok": False, "error": f"{type(exc).__name__}: {exc}"})
        raise

    if meta_out is not None:
        _write_json_atomic(
            meta_out,
            {
                "ok": True,
                "meta": {
                    "season": meta["season"],
                    "in_game_date": meta["in_game_date"],
                    "save_file": meta["save_file"],
                    "club_name": meta["club_name"],
                },
            },
        )
    print(f"Built season {meta['season']} ({meta['in_game_date']}) for {meta['club_name']} from {meta['save_file']}")
    for pos, counts in meta["positions"].items():
        print(f"  {pos:6s}: {counts['total_450']:5d} (>=450m), {counts['baseline_900']:5d} (>=900m), Club={counts['hull_count']}")


if __name__ == "__main__":
    main()
