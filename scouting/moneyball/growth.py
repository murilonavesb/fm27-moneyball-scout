"""Player development between saves, and the rules measured from it."""

from __future__ import annotations

import gzip
import json
import os
from datetime import date
from pathlib import Path
from typing import Any, Iterable, Mapping

from .catalog import _VISIBLE_ATTRS, _VISIBLE_GK_ATTRS
from .common import _write_json_atomic


def _scores_by_rival(fixtures: Iterable[Any], since: date) -> dict[tuple[Any, Any], list[int]]:
    """Placar de cada jogo pela data e pelo time adversario: [gols de quem o enfrentou, gols dele]."""
    out: dict[tuple[Any, Any], list[int]] = {}
    for f in fixtures:
        if f.played and f.date and f.date >= since and None not in (f.home_goals, f.away_goals):
            out[f.date, f.home_team_id] = [f.away_goals, f.home_goals]
            out[f.date, f.away_team_id] = [f.home_goals, f.away_goals]
    return out


# Regras gerais de evolucao e de nota: medidas no save e refeitas sozinhas conforme o jogo avanca.
_RULE_MIN_DAYS = 14
_RULE_MIN_PLAYERS = 300
_RULE_MIN_RATINGS = 150
_MINUTE_BANDS = (0, 90, 180, 300, 450)  # minutos por 30 dias; a ultima faixa e aberta


def _world_reading(players: Iterable[Any], season_stats: Iterable[Any]) -> dict[str, list[Any]]:
    """Um numero por jogador do save: [idade, nivel, potencial, minutos, goleiro, profissionalismo, determinacao, moral]."""
    minutes: dict[Any, int] = {}
    for r in season_stats:
        if str(getattr(r.kind, "value", r.kind)) == "overall":
            minutes[r.player_uid] = minutes.get(r.player_uid, 0) + (r.minutes or 0)
    out = {}
    for p in players:
        ability = getattr(p, "ability", None)
        now, peak = getattr(ability, "current", None), getattr(ability, "potential", None)
        if now and peak and p.age and p.club_uid:
            out[str(p.uid)] = [p.age, now, peak, minutes.get(p.uid, 0), int("GK" in (p.natural_positions or ())),
                               getattr(getattr(p, "personality", None), "professionalism", None),
                               getattr(getattr(p, "attributes", None), "determination", None), getattr(p, "raw_morale", None)]
    return out


def _growth_sums(old: Mapping[str, list[Any]], new: Mapping[str, list[Any]], days: int) -> dict[str, list[int]]:
    """Soma por grupo, [jogadores, quanto cresceram], de quem ainda tinha espaco para crescer."""
    sums: dict[str, list[int]] = {}
    for uid, (age, now, peak, mins, gk, prof, det, morale) in old.items():
        after = new.get(uid)
        if after is None or peak - now < 10:
            continue
        played = after[3] - mins if after[3] >= mins else after[3]  # temporada nova zera os minutos
        keys = [f"{'gol' if gk else 'linha'}:{age}"]
        if 19 <= age <= 24:
            for name, v, low, high in (("prof", prof, 7, 15), ("det", det, 5, 15), ("moral", morale, 6, 16)):
                if v is not None and (v <= low or v >= high):
                    keys.append(f"{name}:{'pouco' if v <= low else 'muito'}")
        if 19 <= age <= 26:
            rate = played * 30 / days
            band = sum(rate >= b for b in _MINUTE_BANDS[1:]) + 1 if played else 0
            keys.append(f"min{'19' if age <= 20 else '21' if age <= 23 else '24'}:{band}")
        for k in keys:
            row = sums.setdefault(k, [0, 0])
            row[0] += 1
            row[1] += after[1] - now
    return sums


def _least_squares(rows: list[list[float]], ys: list[float]) -> list[float]:
    n = len(rows[0])
    m = [[sum(a[i] * a[j] for a in rows) + (1e-6 if i == j else 0) for j in range(n)] + [sum(a[i] * y for a, y in zip(rows, ys))]
         for i in range(n)]
    for i in range(n):
        p = max(range(i, n), key=lambda k: abs(m[k][i]))
        m[i], m[p] = m[p], m[i]
        for k in range(n):
            if k != i:
                q = m[k][i] / m[i][i]
                m[k] = [u - q * v for u, v in zip(m[k], m[i])]
    return [m[i][n] / m[i][i] for i in range(n)]


def _rating_rows(match_rows: Iterable[Any], scores: Mapping[tuple[Any, Any], list[int]], since: date) -> dict[str, list[Any]]:
    """Atuacoes com nota e placar: setor, nota, gols, assistencias, gols do time, sofridos, passes certos e errados, veio do banco."""
    out = {}
    for m in match_rows:
        if not m.date or m.date < since or not m.rating or (m.minutes or 0) < 20 or not getattr(m, "position", None):
            continue
        score = scores.get((m.date, m.opponent_team_id))
        if not score:
            continue
        pos = m.position.label.name
        sector = "GK" if pos == "GOALKEEPER" else "D" if pos.startswith(("DEFENDER", "WING")) else "O"
        done = m.passes_completed or 0
        out[f"{m.player_uid}|{m.date.isoformat()}"] = [sector, m.rating, m.goals or 0, m.assists or 0, *score, done,
                                                       (m.passes_attempted or 0) - done, int(m.entered_at_minute is not None)]
    return out


def _rating_weights(rows: Iterable[list[Any]]) -> dict[str, dict[str, float]]:
    """Quanto cada coisa move a nota do jogo, por setor. Setor com poucas atuacoes fica de fora."""
    out = {}
    by_sector: dict[str, list[list[Any]]] = {}
    for r in rows:
        by_sector.setdefault(r[0], []).append(r)
    for sector, group in by_sector.items():
        if len(group) < _RULE_MIN_RATINGS:
            continue
        b = _least_squares([[1, g, a, gf > ga, gf < ga, ga, gf - g, ok, bad, sub] for _, _, g, a, gf, ga, ok, bad, sub in group],
                           [r[1] for r in group])
        clamp = lambda v, lo, hi: round(max(lo, min(hi, v)), 4)
        out[sector] = {"gol": clamp(b[1], 0, 1.5), "ast": clamp(b[2], 0, 1.5), "sofrido": clamp(b[5], -0.6, 0),
                       "certo": clamp(b[7], 0, 0.03), "errado": clamp(b[8], -0.05, 0), "n": len(group)}
    return out


def _update_rules(store: Path, today: str, world: Mapping[str, list[Any]], ratings: Mapping[str, list[Any]]) -> dict[str, Any]:
    """Soma o periodo novo ao que ja foi medido. So a ultima leitura do mundo fica guardada; as antigas viram somas."""
    try:
        with gzip.open(store, "rt", encoding="utf-8") as f:
            saved = json.load(f)
    except (OSError, ValueError, EOFError):
        saved = {}
    periods = saved.setdefault("periodos", [])
    saved["atuacoes"] = {**(saved.get("atuacoes") or {}), **ratings}
    base = saved.get("base")
    if world:
        if not base:
            saved["base"] = {"data": today, "jogadores": world}
        else:
            days = (date.fromisoformat(today) - date.fromisoformat(base["data"])).days
            if days >= _RULE_MIN_DAYS:
                periods.append({"de": base["data"], "ate": today, "dias": days, "somas": _growth_sums(base["jogadores"], world, days),
                                "jogadores": sum(u in world for u in base["jogadores"])})
                saved["base"] = {"data": today, "jogadores": world}
    store.parent.mkdir(parents=True, exist_ok=True)
    tmp = store.with_suffix(".tmp")
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=5) as f:
        json.dump(saved, f, separators=(",", ":"))
    os.replace(tmp, store)
    return _rules_summary([p for p in periods if p["ate"] <= today], saved["atuacoes"].values())


def _rules_summary(periods: list[dict[str, Any]], ratings: Iterable[list[Any]]) -> dict[str, Any]:
    total: dict[str, list[float]] = {}
    for p in periods:
        for k, (n, grown) in p["somas"].items():
            row = total.setdefault(k, [0, 0, 0])
            row[0] += n
            row[1] += grown
            row[2] += n * p["dias"]
    out: dict[str, Any] = {"cresce": {k: [n, round(g / d * 30, 3)] for k, (n, g, d) in total.items() if n >= (_RULE_MIN_PLAYERS if k.startswith(("gol", "linha")) else 80)},
                           "pesos": _rating_weights(ratings), "faixas": list(_MINUTE_BANDS)}
    if periods:
        out["periodo"] = {"de": periods[0]["de"], "ate": periods[-1]["ate"], "dias": sum(p["dias"] for p in periods),
                          "jogadores": max(p["jogadores"] for p in periods)}
    return out


def _own_growth(players: Iterable[Any], managed_uid: str, match_rows: Iterable[Any], clubs: Mapping[int, Any],
                history: Mapping[int, Any], season_start: date, fixtures: Iterable[Any] = (),
                season_stats: Iterable[Any] = ()) -> dict[str, dict[str, Any]]:
    """Retrato de hoje de cada jogador meu: atributos com casas decimais, jogos desta temporada e temporadas passadas."""
    own = {p.uid: p for p in players if managed_uid in (str(p.club_uid), str(getattr(p, "team_club_uid", None)))}
    out: dict[str, dict[str, Any]] = {}
    for uid, pl in own.items():
        raw = getattr(pl, "raw_attributes", None)
        names = (*_VISIBLE_ATTRS, *(_VISIBLE_GK_ATTRS if "GK" in (pl.natural_positions or ()) else ()))
        out[str(uid)] = {
            "nome": pl.name,
            "attrs": {n: getattr(raw, n) for n in names if getattr(raw, n, None) is not None} if raw else {},
            "jogos": [],
            "temporadas": [{k: h.get(k) for k in ("season", "club", "competition_name", "minutes", "apps", "goals", "assists", "avg_rating")}
                           for h in history.get(uid, ())][-6:],
        }
    scores = _scores_by_rival(fixtures, season_start)
    for m in match_rows:
        if m.player_uid in own and m.date and m.date >= season_start and (m.minutes or 0) > 0:
            rival = clubs.get(m.opponent_club_uid)
            label = getattr(getattr(m, "position", None), "label", None)
            out[str(m.player_uid)]["jogos"].append([m.date.isoformat(), m.rating, m.goals or 0, m.assists or 0, m.minutes,
                                                   (rival.short_name or rival.name) if rival else None,
                                                   {"passes": [getattr(m, "passes_completed", None), getattr(m, "passes_attempted", None)],
                                                    "entrou": getattr(m, "entered_at_minute", None),
                                                    "placar": scores.get((m.date, getattr(m, "opponent_team_id", None))),
                                                    "pos": getattr(label, "name", None)}])
    for row in out.values():
        row["jogos"].sort(key=lambda j: j[0])
    for uid, kinds in _own_totals(season_stats, set(own)).items():
        out[uid]["totais"] = kinds
    return out


# Totais que o FM so guarda por temporada. A diferenca entre duas leituras revela o jogo que houve no meio.
_TOTAL_FIELDS = (
    "minutes", "goals", "assists", "passes_attempted", "passes_completed", "shots", "shots_on_target", "expected_goals",
    "key_passes", "crosses_attempted", "crosses_completed", "dribbles", "offsides", "aerial_challenges_attempted", "headers_won",
    "tackles_attempted", "tackles_completed", "interceptions", "possession_won", "possession_lost", "fouls_made",
    "yellow_cards", "red_cards", "mistakes_leading_to_goal",
)


def _own_totals(season_stats: Iterable[Any], own: set[int]) -> dict[str, dict[str, list[float]]]:
    """Totais da temporada de cada jogador meu, por tipo de competicao e time: [jogos, *_TOTAL_FIELDS]."""
    out: dict[str, dict[str, list[float]]] = {}
    for r in season_stats:
        kind = str(getattr(r.kind, "value", r.kind))
        if r.player_uid not in own or "overall" in kind or "calendar" in kind:
            continue
        games = (r.starts or 0) + (r.substitute_appearances or 0)
        if games:
            out.setdefault(str(r.player_uid), {})[f"{kind}:{r.team_id}"] = [
                games, *(round(getattr(r, f, None) or 0, 2) for f in _TOTAL_FIELDS)]
    return out


def _match_details(readings: list[dict[str, Any]], uid: str, games: list[list[Any]]) -> dict[str, dict[str, float]]:
    """Numeros de um jogo so, quando entre duas leituras seguidas houve exatamente um naquela competicao."""
    out: dict[str, dict[str, float]] = {}
    before: dict[str, list[float]] = {}
    since = ""
    for reading in readings:
        now = reading["jogadores"].get(uid)
        if now is None:
            continue
        for key, total in now.items():
            prev = before.get(key) or [0] * len(total)
            if total[0] < prev[0]:  # temporada nova: a conta recomeca do zero
                prev = [0] * len(total)
            if total[0] - prev[0] != 1:
                continue
            diff = dict(zip(_TOTAL_FIELDS, (round(b - a, 2) for a, b in zip(prev[1:], total[1:]))))
            same = [g for g in games if since <= g[0] <= reading["data"] and (g[4], g[2], g[3]) == (
                diff["minutes"], diff["goals"], diff["assists"]) and (g[6].get("passes") or [None, None])[1] == diff["passes_attempted"]]
            if len(same) == 1:
                out[same[0][0]] = diff
        before, since = now, reading["data"]
    return out


def _group_since(groups: Mapping[str, Mapping[str, list[str]]], uid: str, today: str) -> str | None:
    """Primeira leitura seguida em que o jogador ja estava com os mesmos colegas de mentoria."""
    since, mates = None, None
    for day in sorted((d for d in groups if d <= today), reverse=True):
        now = set(groups[day].get(uid) or ())
        if not now or (mates is not None and now != mates):
            break
        since, mates = day, now
    return since


def _save_growth(store: Path, today: str, growth: Mapping[str, Any], mentoring: Mapping[str, list[str]] | None = None) -> dict[str, Any]:
    """Guarda um retrato dos atributos por data de jogo e devolve o historico inteiro do elenco atual."""
    try:
        hist = json.loads(store.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        hist = {}
    snaps = hist.setdefault("retratos", {})
    snaps[today] = {uid: row["attrs"] for uid, row in growth.items() if row["attrs"]}
    groups = hist.setdefault("mentoria", {})
    if mentoring is not None:
        groups[today] = dict(mentoring)
    totals = {uid: row["totais"] for uid, row in growth.items() if row.get("totais")}
    readings = hist.setdefault("leituras", [])
    if totals and not any(x["data"] == today and x["jogadores"] == totals for x in readings):
        readings.append({"data": today, "jogadores": totals})
        # No mesmo dia do jogo pode haver uma leitura antes e outra depois da partida.
        readings.sort(key=lambda x: (x["data"], sum(k[0] for j in x["jogadores"].values() for k in j.values())))
    store.parent.mkdir(parents=True, exist_ok=True)
    _write_json_atomic(store, hist)
    past = [x for x in readings if x["data"] <= today]
    for uid, row in growth.items():
        details = _match_details(past, uid, row["jogos"])
        for game in row["jogos"]:
            if game[0] in details:
                game[6]["stats"] = details[game[0]]
    # Um save mais antigo aberto de novo nao pode mostrar o futuro.
    dates = sorted(d for d in snaps if d <= today)
    return {"datas": dates, "campos": ["games", *_TOTAL_FIELDS], "jogadores": {
        uid: {**{k: row[k] for k in ("nome", "jogos", "temporadas")}, "totais": row.get("totais") or {},
              "mentoria_desde": _group_since(groups, uid, today),
              "attrs": {n: [snaps[d].get(uid, {}).get(n) for d in dates] for n in row["attrs"]}}
        for uid, row in growth.items()}}
