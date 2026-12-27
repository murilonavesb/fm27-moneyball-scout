"""Small helpers shared by every step."""

from __future__ import annotations

import bisect
import json
import os
import pickle
import re
import statistics
import tempfile
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping

from .catalog import POSITION_GROUPS


def _clamp(val: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, val))


def _robust_rep(reps: Iterable[int | float]) -> tuple[float | None, str]:
    """Compute 10% trimmed mean (n>=10) or median (1<=n<10) of positive club reputations."""
    pos = sorted(float(r) for r in reps if r is not None and float(r) > 0)
    n = len(pos)
    if n == 0:
        return None, "none"
    if n >= 10:
        k = max(1, int(round(0.10 * n)))
        if 2 * k < n:
            return round(statistics.mean(pos[k : n - k]), 1), "trimmed_mean"
    return round(statistics.median(pos), 1), "median"


def season_key_for_date(game_date: Any, calendar_year: bool = False) -> str:
    """Nome da pasta da temporada: "2027" onde ela cabe no ano civil (Brasil), "2027-28" onde comeca no meio do ano."""
    if game_date is None:
        return "unknown"
    year = int(game_date.year)
    if calendar_year:
        return str(year)
    month = int(game_date.month)
    start_year = year if month >= 7 else year - 1
    end_short = str((start_year + 1) % 100).zfill(2)
    return f"{start_year}-{end_short}"


def season_end_year_for(game_date: Any, season_key: str) -> int:
    if game_date is not None:
        year = int(game_date.year)
        month = int(game_date.month)
        start_year = year if month >= 7 else year - 1
        return start_year + 1
    if m := re.match(r"^(\d{4})-(\d{2})$", season_key):
        return int(m.group(1)) + 1
    if m := re.match(r"^(\d{4})-(\d{4})$", season_key):
        return int(m.group(2))
    if m := re.match(r"^(\d{4})$", season_key):
        return int(m.group(1))
    return datetime.now().year


def _is_women_club(club: Any) -> bool:
    gender = getattr(club, "gender", None) if club is not None else None
    if gender is None:
        return False
    return getattr(gender, "raw", 0) == 1


_CUP_COMP_RE = re.compile(
    r"\b(?:cup|cupen|cups|trophy|coppa|ta[cç]a|coupe|pokal|pokalen|copa|beker|puchar|"
    r"kupa|kupas[iı]|cupa|poh[áa]r|kypello|kubok|supercoppa|supercopa|supercup|"
    r"supercupen|superpokal|shield|schaal|troph[ée]e|vase)\b",
    re.IGNORECASE,
)


def _raw_num(raw: Mapping[str, float | None], key: str) -> float | None:
    val = raw.get(key)
    return None if val is None else float(val)


def _safe_pct(num: float | None, den: float | None) -> float | None:
    if num is None or den is None or den <= 0:
        return None
    return round((num / den) * 100.0, 2)


def _player_groups(natural_positions: tuple[str, ...]) -> list[str]:
    tokens = set(natural_positions)
    return [group for group, group_tokens in POSITION_GROUPS.items() if tokens.intersection(group_tokens)]


def _percentile_score(sorted_vals: list[float], val: float, higher_is_better: bool) -> int:
    if not sorted_vals:
        return 50
    idx_left = bisect.bisect_left(sorted_vals, val)
    idx_right = bisect.bisect_right(sorted_vals, val)
    mid_rank = (idx_left + idx_right) / 2.0
    pct = (mid_rank / len(sorted_vals)) * 100.0
    if not higher_is_better:
        pct = 100.0 - pct
    return max(0, min(100, int(round(pct))))


def _write_text_atomic(path: Path, payload: str) -> None:
    """Write text to a temporary file in the same directory and atomically replace target."""
    path.parent.mkdir(parents=True, exist_ok=True)
    file = tempfile.NamedTemporaryFile(mode="w", dir=path.parent, encoding="utf-8", delete=False)
    temporary = Path(file.name)
    try:
        with file:
            file.write(payload)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def _write_json_atomic(path: Path, data: Any, *, indent: int | None = None) -> None:
    kwargs: dict[str, Any] = {"ensure_ascii": False}
    if indent is None:
        kwargs["separators"] = (",", ":")
    else:
        kwargs["indent"] = indent
    _write_text_atomic(path, json.dumps(data, **kwargs))


def _player_effective_club_uid(pl: Any) -> int | None:
    team_club_uid = getattr(pl, "team_club_uid", None)
    return team_club_uid if team_club_uid is not None else getattr(pl, "club_uid", None)


def _season_name(year: int, club: Any, calendar_nations: set[int]) -> str:
    whole_year = club is not None and getattr(club, "nation_id", None) in calendar_nations
    return str(year) if whole_year else f"{year}-{(year + 1) % 100:02d}"


def _side_job(fn: Any) -> Any:
    """Roda fn em um processo ao lado e devolve quem busca o resultado. Se algo falhar, roda aqui mesmo."""
    if threading.active_count() > 1:  # dividir um programa com varias tarefas abertas pode travar
        return fn
    try:
        read_fd, write_fd = os.pipe()
        pid = os.fork()
    except OSError:
        return fn
    if pid == 0:
        code = 1
        try:
            os.close(read_fd)
            with os.fdopen(write_fd, "wb") as out:
                pickle.dump(fn(), out, pickle.HIGHEST_PROTOCOL)
            code = 0
        except BaseException:
            pass
        finally:
            os._exit(code)
    os.close(write_fd)

    def result() -> Any:
        try:
            with os.fdopen(read_fd, "rb") as src:
                value = pickle.load(src)
        except Exception:
            os.waitpid(pid, 0)
            return fn()
        os.waitpid(pid, 0)
        return value
    return result


def _optional_table(career_save: Any, name: str) -> list[Any] | None:
    """Tabela que alguns saves nao tem: None quando falta ou nao abre."""
    fn = getattr(career_save, name, None)
    if not callable(fn):
        return None
    try:
        return list(fn())
    except Exception:
        return None
