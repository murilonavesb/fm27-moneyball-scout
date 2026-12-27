"""Training weeks, coaches and individual focus."""

from __future__ import annotations

import re
import struct
from datetime import date, timedelta
from typing import Any, Mapping

# Nesta versao do FM a intensidade individual fica no mesmo lugar das anteriores,
# mas o fmsave so a entrega nas versoes que ele ja conferiu.
try:
    from fmsave.readers import players as _fm_players

    _fm_individual = _fm_players._individual_training
    _fm_players._individual_training = lambda db, start, person, *, has_verified_intensity: _fm_individual(
        db, start, person, has_verified_intensity=True)
except (ImportError, AttributeError):
    pass
_WEEK_RE = re.compile(rb"\x0c(....)\x01((?:\x04.{6}\x00){7})(....)", re.S)
_COACH_AREAS = ("FISICO", "GOLEIROS", "DEF_TATICO", "DEF_TECNICO", "POSSE_TATICO", "POSSE_TECNICO",
                "ATQ_TATICO", "ATQ_TECNICO", "BOLA_PARADA")


def _parse_training(data: bytes, team_id: int, today: date) -> dict[str, Any] | None:
    """Semanas e treinadores de um time, lidos da secao de treino do save."""
    at, coaches, start, total = -1, [], None, 0
    while (at := data.find(struct.pack("<IB", team_id, 2), at + 1)) >= 0:
        n = struct.unpack_from("<I", data, at + 5)[0]
        end = at + 9 + 14 * n
        if n > 60 or end + 5 > len(data) or any(data[at + 9 + 14 * i] != 5 for i in range(n)):
            continue
        total = struct.unpack_from("<I", data, end)[0]
        if 0 < total < 400 and data[end + 4] == 0x0C:
            coaches = [struct.unpack_from("<I9B", data, at + 10 + 14 * i) for i in range(n)]
            start = end + 4
            break
    if start is None:
        return None
    weeks, last = [], None
    for m in _WEEK_RE.finditer(data, start):
        if len(weeks) >= total:
            break
        day, year = struct.unpack("<HH", m[1])
        try:
            monday = date(year, 1, 1) + timedelta(days=(day & 511) - 1)
        except ValueError:
            continue
        if last is not None and monday - last != timedelta(days=7):
            if weeks:
                break
            continue
        last = monday
        size = struct.unpack("<I", m[3])[0]
        name = data[m.end():m.end() + size].decode("utf-8", "replace") if size < 200 else ""
        weeks.append({"inicio": monday.isoformat(), "nome": name,
                      "dias": [list(struct.unpack_from("<3H", m[2], 8 * i + 1)) for i in range(7)]})
    lo, hi = (today - timedelta(days=42)).isoformat(), (today + timedelta(days=35)).isoformat()
    return {"semanas": [w for w in weeks if lo <= w["inicio"] <= hi],
            "treinadores": [{"sel": c[0], "areas": [_COACH_AREAS[i] for i, v in enumerate(c[1:]) if v]} for c in coaches]}


def _parse_player_training(data: bytes, index_by_uid: Mapping[str, int]) -> dict[str, dict[str, Any]]:
    """Ficha de treino de cada jogador meu: notas das ultimas semanas, vaga da tatica que treina e grupo de mentoria.

    O save aponta o jogador pelo indice dele mais um. O foco individual de atributo nao foi localizado.
    """
    uid_by_ref = {i + 1: uid for uid, i in index_by_uid.items()}
    out: dict[str, dict[str, Any]] = {uid: {} for uid in index_by_uid}
    word = struct.Struct("<I").unpack_from
    for ref, uid in uid_by_ref.items():
        key, at = struct.pack("<I", ref), -1
        while (at := data.find(key, at + 1)) >= 0:
            if at + 8 > len(data):
                break
            n = word(data, at + 5)[0] if at + 9 <= len(data) else 0
            if data[at + 4] == 1 and 0 < n <= 8 and at + 9 + 4 * n <= len(data):
                marks = struct.unpack_from(f"<{n}f", data, at + 9)
                if all(v == 0 or 1 <= v <= 10 for v in marks) and any(marks):
                    out[uid]["notas"] = [round(v, 1) or None for v in marks]
            n = word(data, at + 4)[0]
            if 0 < n <= 60 and at + 8 + 23 * n <= len(data):
                rows = [struct.unpack_from("<4H", data, at + 8 + 23 * i) for i in range(n)]
                if all(2000 < r[1] < 2200 and 1 <= r[0] & 511 <= 366 for r in rows) and rows[-1][3] & 255 < 11:
                    out[uid]["vaga"] = rows[-1][3] & 255
            # Grupo de mentoria: a quantidade seguida dos jogadores, um atras do outro.
            if at >= 4 and 2 <= (n := word(data, at - 4)[0]) <= 20 and at + 4 * n <= len(data):
                members = struct.unpack_from(f"<{n}I", data, at)
                if len(set(members)) == n and all(m in uid_by_ref for m in members):
                    for m in members:
                        out[uid_by_ref[m]]["mentoria"] = [uid_by_ref[x] for x in members if x != m]
    return out


def _own_training(career_save: Any, club: Any, today: date, staff_job: Any = None) -> dict[str, Any]:
    """Calendario de treino do time principal e quem treina cada area."""
    try:
        team_id = next(t.team_id for t in club.teams)
        ctx = career_save._context
        with ctx.section("training_man") as raw:
            data = bytes(raw)
        out = _parse_training(data, team_id, today)
        if out is None:
            return {}
        try:
            records = ctx.player_records()
            own = [p.uid for p in career_save.players() if club.uid in (p.club_uid, getattr(p, "team_club_uid", None))]
            out["jogadores"] = _parse_player_training(data, {
                str(u): records.pindexes[records.position_by_uid[u]] for u in own if u in records.position_by_uid})
        except Exception:
            out["jogadores"] = {}
    except Exception as exc:  # o painel segue sem a parte de treino
        return {"erro": f"{type(exc).__name__}: {exc}"}
    try:
        from fmsave._layouts import StaffLayout, find_layout
        from fmsave.readers.staff import resolve_staff_uids

        info = career_save.info
        human = next(iter(career_save.managed_clubs()), None)
        staff = {s.uid: s for s in (staff_job() if staff_job else career_save.staff()) if s.club_uid == club.uid}
        try:
            from fmsave._save import MANAGED_HUMAN_SELECTOR_CACHE_KEY

            me = ctx.cached_value(MANAGED_HUMAN_SELECTOR_CACHE_KEY)
        except Exception:
            me = None
        with ctx.section("game_db") as db:
            layout = find_layout(StaffLayout, "game_db", info.section_schemas.get("game_db"), info.build).layout
            uids = resolve_staff_uids(db, {c["sel"] for c in out["treinadores"]}, ctx.player_records(), layout)
        for c in out["treinadores"]:
            sel = c.pop("sel")
            person = staff.get(human.manager_staff_uid if human and sel == me else uids.get(sel))
            c["nome"] = person.name if person else None
            c["cargo"] = person.job.label.name if person and person.job else None
            at = person.attributes if person else None
            c["attrs"] = {k: round(v / 5) for k in ("fitness", "goalkeeping", "attacking", "defending", "possession", "tactical", "technical", "set_pieces")
                          if (v := getattr(at, k, None)) is not None}
            c["voce"] = bool(person and human and person.uid == human.manager_staff_uid)
    except Exception:
        for c in out["treinadores"]:
            c.pop("sel", None)
    return out
