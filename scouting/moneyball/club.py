"""Your club: tactics, finances, contracts, stars and replacements."""

from __future__ import annotations

import bisect
import math
import statistics
from collections import defaultdict
from datetime import date
from typing import Any, Iterable, Mapping

from .catalog import _VISIBLE_ATTRS, _VISIBLE_GK_ATTRS

_FIT_GROUPS = {"GK": ("GK",), "DC": ("DC",), "LAT": ("DL", "DR", "WBL", "WBR"), "DM": ("DM",), "MC": ("MC",),
               "MEIA": ("ML", "MR", "AML", "AMR"), "AMC": ("AMC",), "STC": ("STC",)}


def _fit_ruler(players: Iterable[Any], managed_uid: str, managed_rep: float) -> dict[str, dict[str, list[float]]]:
    """Media e desvio de cada atributo visivel por posicao, em clubes de reputacao parecida com a minha."""
    if not managed_rep:
        return {}
    code_group = {c: g for g, codes in _FIT_GROUPS.items() for c in codes}
    acc: dict[str, dict[str, list[float]]] = {g: defaultdict(lambda: [0, 0.0, 0.0]) for g in _FIT_GROUPS}
    for pl in players:
        rep = getattr(pl, "club_reputation", None)  # registro incompleto nao entra na regua
        if not rep or abs(rep - managed_rep) > managed_rep * 0.15 or str(pl.club_uid) == managed_uid or getattr(pl, "team_slot", 0):
            continue
        groups = {code_group[c] for c in (pl.natural_positions or ()) if c in code_group}
        if not groups or getattr(pl, "attributes", None) is None:
            continue
        for g in groups:
            for name in (*_VISIBLE_ATTRS, *(_VISIBLE_GK_ATTRS if g == "GK" else ())):
                v = getattr(pl.attributes, name, None)
                if v is not None:
                    cell = acc[g][name]
                    cell[0] += 1
                    cell[1] += v
                    cell[2] += v * v
    out: dict[str, dict[str, list[float]]] = {}
    for g, cells in acc.items():
        out[g] = {name: [round(s / n, 2), round(max(max(q / n - (s / n) ** 2, 0) ** 0.5, 1.0), 2)]
                  for name, (n, s, q) in cells.items() if n >= 30}
    return out


def _fit_profile(pl: Any) -> dict[str, Any]:
    """O que a analise de encaixe usa de um jogador do meu elenco: so o que o FM mostra na tela."""
    attrs, pos = pl.attributes, pl.positions
    gk = "GK" in (pl.natural_positions or ())
    codes = [c for codes in _FIT_GROUPS.values() for c in codes]
    level = lambda v: 3 if v >= 18 else 2 if v >= 14 else 1 if v >= 9 else 0
    cond = getattr(pl, "raw_condition", None)
    return {
        "attrs": {n: getattr(attrs, n) for n in (*_VISIBLE_ATTRS, *(_VISIBLE_GK_ATTRS if gk else ()))} if attrs else {},
        "pos": {c: level(getattr(pos, c.lower(), 0) or 0) for c in codes} if pos else {},
        "tracos": [t.label.name for t in (pl.traits or ()) if getattr(t.label, "raw", 0) != -1 and t.label.name != "UNKNOWN"],
        "pe_esq": pl.left_foot, "pe_dir": pl.right_foot,
        "condicao": round(cond / 100) if isinstance(cond, (int, float)) else None,
        "suspenso": bool(getattr(pl, "suspensions", None)),
        "intensidade": getattr(pl, "individual_training_intensity", None),
        "prof": getattr(getattr(pl, "personality", None), "professionalism", None),
        "moral": getattr(pl, "raw_morale", None),
        "pe_fraco": bool(getattr(pl, "weaker_foot_training", False)),
        "ritmo": round(pl.raw_match_sharpness / 100) if isinstance(getattr(pl, "raw_match_sharpness", None), (int, float)) else None,
    }


def _own_bans(players: Iterable[Any], club: Any, fixtures: Iterable[Any], comps: Mapping[int, Any],
              today: date) -> dict[str, dict[str, Any]]:
    """Suspensoes do elenco: em qual competicao valem e se atingem o proximo jogo do time principal."""
    team = next(t.team_id for t in club.teams)
    games = sorted((f for f in fixtures if not f.played and f.date and f.date >= today
                    and team in (f.home_team_id, f.away_team_id)), key=lambda f: f.date)
    out: dict[str, dict[str, Any]] = {}
    for pl in players:
        bans = getattr(pl, "suspensions", None)
        if not bans or pl.club_uid != club.uid:
            continue
        rows = []
        for ban in bans:
            cid = ban.competition_id
            game = next((g for g in games if cid is None or g.competition_id == cid), None)
            home = game is not None and game.home_team_id == team
            comp = comps.get(cid) if cid is not None else None
            rows.append({
                "desde": ban.issued_date.isoformat(), "todas": cid is None,
                "competicao": getattr(comp, "name", None),
                "jogo": game.date.isoformat() if game else None,
                "rival": ((game.away_club_short_name or game.away_club_name) if home
                          else (game.home_club_short_name or game.home_club_name)) if game else None,
                "agora": bool(cid is None or (games and games[0].competition_id == cid)),
            })
        out[str(pl.uid)] = {"suspensoes": rows, "suspenso": any(row["agora"] for row in rows)}
    return out


def _own_finances(career_save: Any, managed_uid: str) -> dict[str, Any]:
    """Teto e gasto semanal com salarios no ultimo mes fechado, em libras."""
    try:
        months = [m for m in career_save.finances() if str(m.club_uid) == managed_uid]
        last = max(months, key=lambda m: m.month)
    except Exception:
        return {}
    return {"mes": last.month.isoformat(), "teto": last.wage_budget_weekly, "folha": last.wage_payroll_weekly, "caixa": last.balance,
            "verba": last.transfer_budget_remaining}


def _contract_months(end: str | None, today: str) -> float | None:
    return (date.fromisoformat(end) - date.fromisoformat(today)).days / 30.4 if end and today else None


def _next_move(pl: Any, today: str) -> Any:
    """Contrato ja assinado com outro clube que ainda vai comecar, ou None."""
    contract = getattr(pl, "contract", None)
    later = [e for e in (getattr(contract, "chain", None) or ()) if e.start and e.start.isoformat() > today
             and e.club_uid is not None and e.club_uid != getattr(pl, "club_uid", None)]
    return min(later, key=lambda e: e.start, default=None)


# Os dois perfis de cada posicao, com as mesmas estatisticas que a busca usa.
# Estatisticas de cada posicao: as principais entram sempre; das outras, entram as duas em que o jogador e melhor.
# Sao as mesmas da busca. Quando nao ha dado do jogador, valem as duas primeiras do segundo grupo.
_TRAITS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "GK": (("save_pct", "xg_prevented_p90", "goals_allowed_p90"), ("pass_pct", "clean_sheet_pct", "passes_cmp_p90")),
    "CB": (("headers_won_pct", "tackle_pct", "interceptions_p90"),
           ("clearances_p90", "pass_pct", "blocks_p90", "prog_passes_p90", "poss_won_p90")),
    "FB_WB": (("tackle_pct", "interceptions_p90", "op_crosses_cmp_p90"),
              ("xa_p90", "poss_won_p90", "op_key_passes_p90", "dribbles_p90", "prog_passes_p90", "pressures_cmp_p90")),
    "DM": (("tackle_pct", "interceptions_p90", "poss_won_p90"),
           ("pass_pct", "tackles_cmp_p90", "prog_passes_p90", "headers_won_pct", "pressures_cmp_p90", "op_key_passes_p90")),
    "CM": (("pass_pct", "prog_passes_p90", "op_key_passes_p90"),
           ("xa_p90", "poss_won_p90", "npxg_p90", "tackles_cmp_p90", "pressures_cmp_p90", "dribbles_p90")),
    "AM": (("xa_p90", "op_key_passes_p90", "npxg_p90"),
           ("npg_p90", "dribbles_p90", "sot_p90", "prog_passes_p90", "conversion_pct")),
    "W": (("dribbles_p90", "xa_p90", "npxg_p90"),
          ("npg_p90", "op_crosses_cmp_p90", "op_key_passes_p90", "sot_p90", "conversion_pct", "sprints_p90")),
    "ST": (("goals_p90", "npg_p90", "conversion_pct"),
           ("npxg_p90", "xa_p90", "sot_p90", "headers_won_p90", "op_key_passes_p90", "dribbles_p90")),
}
_LOWER_IS_BETTER = {"goals_allowed_p90"}


def _stat(r: Mapping[str, Any], key: str) -> float | None:
    if key != "npg_p90":
        return r.get(key)
    goals = r.get("goals_p90")  # a busca faz a mesma conta
    return None if goals is None else round(goals - (r.get("penalties_scored_p90") or 0), 3)


class _Ruler:
    """Coloca cada estatistica de 0 a 100 entre os jogadores da posicao: 100 e o melhor."""

    def __init__(self, pool: Iterable[Mapping[str, Any]], group: str) -> None:
        rows = [r for r in pool if (r.get("minutes") or 0) >= 450]
        core, extra = _TRAITS[group]
        self.sorted = {k: sorted(v for r in rows if (v := _stat(r, k)) is not None) for k in core + extra}

    def place(self, r: Mapping[str, Any], key: str) -> float | None:
        v, ordered = _stat(r, key), self.sorted[key]
        if v is None or not ordered:
            return None
        pct = 50 * (bisect.bisect_left(ordered, v) + bisect.bisect_right(ordered, v)) / len(ordered)
        pct = 100 - pct if key in _LOWER_IS_BETTER else pct
        minutes = r.get("minutes") or 0
        return 45 + (pct - 45) * minutes / (minutes + 200)  # poucos jogos puxam para o meio

    def floor(self, key: str, pct: float) -> float | None:
        """Valor que separa quem esta acima de pct, arredondado para o lado que aceita mais gente."""
        ordered = self.sorted[key]
        if pct <= 5 or not ordered:
            return None
        low = key in _LOWER_IS_BETTER
        v = ordered[min(len(ordered) - 1, int(len(ordered) * (100 - pct if low else pct) / 100))]
        step = 1 if key.endswith("_pct") else 100
        return (math.ceil if low else math.floor)(v * step) / step


def _league_weight(theirs: float | None, mine: float) -> float:
    """Pontos tirados de quem vem de liga mais fraca (ou dados a quem vem de mais forte)."""
    if not mine or not theirs:
        return 0.0
    gap = theirs / mine - 1
    return min(8.0, gap * 20) if gap > 0 else gap * 60


def _replacements(mine: Mapping[str, Any], group: str, pool: Iterable[Mapping[str, Any]], club_rep: float, spare: float, fee: float,
                  today: str, home: str = "", league_rep: float = 0, club_max: float = 0, ruler: _Ruler | None = None) -> dict[str, Any]:
    """Ate 3 substitutos com as caracteristicas do jogador, mais 2 jovens com futuro.

    Primeiro um minimo em cada estatistica dele, depois o dinheiro. A liga so da ou tira pontos.
    club_max e o maior clube da minha liga: acima dele, a chance de o jogador aceitar vir e pequena."""
    pool = list(pool)
    ruler = ruler or _Ruler(pool, group)
    core, extra = _TRAITS[group]
    place = {k: ruler.place(mine, k) for k in core + extra}
    keys = core + tuple(sorted(extra, key=lambda k: -(place[k] if place[k] is not None else -1))[:2])
    # Quem rende pouco (ou nao jogou) e trocado por alguem pelo menos no meio da posicao.
    # Se ele fez os numeros em liga mais fraca, a regua desce junto, como para quem vem de fora.
    own = _league_weight(mine.get("stats_league_rep"), league_rep)
    target = {k: max(50.0, (place[k] or 0) + own) for k in keys}
    weight = sum(target.values())
    limit = (mine.get("wage") or 0) + max(0.0, spare) * 0.5
    # Promessa: pode render menos hoje, mas precisa ter futuro para passar do jogador que sai.
    future = max(4.0, math.floor((mine.get("nivel") or 0) * 2) / 2)
    # Titular bom aceita alguem um pouco abaixo; quem ja esta abaixo da liga nao se troca por pior.
    least = 0 if mine.get("nivel") is None else mine["nivel"] - (1 if mine["nivel"] >= 3 else 0)
    reachable, young = [], []
    for r in pool:
        left = _contract_months(r.get("contract_end"), today)
        free = left is not None and left <= 8
        if (r.get("is_hull") or not (free or (not r.get("on_loan") and r.get("value") and r["value"] <= fee)) or (r.get("minutes") or 0) < 450
                or (r.get("age") or 99) > 31 or (r.get("avg_rating") or 0) < 6.5 or not r.get("wage") or r["wage"] > limit * 3
                or not r.get("club_rep") or r["club_rep"] > (club_max or club_rep * 1.15)):
            continue
        ready = r["avg_rating"] >= 6.6 and (r.get("nivel") or 0) >= least
        promise = r["age"] <= 21 and (r.get("potencial") or 0) >= future and r["wage"] <= limit
        if not ready and not promise:
            continue
        league = _league_weight(r.get("stats_league_rep") or r.get("league_rep_proxy"), league_rep)
        got = {k: None if (p := ruler.place(r, k)) is None else min(100.0, max(0.0, p + league)) for k in keys}
        match = max(0.0, 100 * sum(min(target[k], got[k] or 0) for k in keys) / weight - (0 if r.get("tracking_reliable") else 6))
        # So desempata quem combina igual: o quanto rende nessas estatisticas e o nivel.
        spare_quality = 0.3 * sum(v or 0 for v in got.values()) / len(keys) + 2 * min(5, r.get("nivel") or 0)
        if ready:
            reachable.append((round(spare_quality, 1), round(match), r))
        if promise:
            young.append((round(match + 6 * min(6, r["potencial"]), 1), round(match), r))
    reachable.sort(key=lambda x: (-x[1], -x[0]))
    young.sort(key=lambda x: -x[0])

    def loosen(found: list[Any], enough: int, fits: Any) -> tuple[dict[str, float], list[Any]]:
        """Comeca exigindo quase o que ele faz e afrouxa por igual ate sobrar gente para escolher."""
        floors: dict[str, float] = {}
        passed: list[Any] = []
        for slack in (15, 25, 35, 45, 60, 100):
            floors = {k: v for k in keys if (v := ruler.floor(k, target[k] - slack)) is not None}
            passed = [x for x in found if all(
                (v := _stat(x[2], k)) is not None and (v <= m if k in _LOWER_IS_BETTER else v >= m) for k, m in floors.items())]
            if sum(map(fits, passed)) >= enough:
                break
        return floors, passed

    def as_filter(floors: Mapping[str, float]) -> list[dict[str, Any]]:
        return [{"key": k, "op": "max" if k in _LOWER_IS_BETTER else "min", "value": v} for k, v in floors.items()]

    floors, passed = loosen(reachable, 8, lambda x: x[2]["wage"] <= limit)
    inside, above = [x for x in passed if x[2]["wage"] <= limit], [x for x in passed if x[2]["wage"] > limit]
    chosen = {str(r["uid"]) for _, _, r in inside[:3]}
    young_floors, promises = loosen([x for x in young if str(x[2]["uid"]) not in chosen], 8, lambda x: True)
    best = max((match for _, match, _ in inside[:3]), default=0)
    show = ("uid", "name", "age", "club", "league", "minutes", "avg_rating", "goals", "assists", "wage", "value", "contract_end", "nivel",
            "potencial", "proj_league_score", "tracking_reliable", "last_season", "vinda")
    year, month = int(today[:4]), int(today[5:7]) + 8
    until = f"{year + (month - 1) // 12}-{(month - 1) % 12 + 1:02d}-31"

    def strength(r: Mapping[str, Any]) -> int:
        theirs = r.get("stats_league_rep") or r.get("league_rep_proxy")
        gap = theirs / league_rep - 1 if league_rep and theirs else 0
        return 1 if gap > 0.1 else -1 if gap < -0.1 else 0

    def card(match: int, r: Mapping[str, Any]) -> dict[str, Any]:
        return {**{k: r.get(k) for k in show}, "s": [_stat(r, k) for k in keys], "combina": match,
                "forca": strength(r), "emprestado": bool(r.get("on_loan")), "maior": r["club_rep"] > club_rep * 1.5,
                "fora": bool(home) and home not in (r.get("nation") or "", *(r.get("second_nations") or "").split(";"))}
    return {"chaves": list(keys), "sem_dado": all(v is None for v in place.values()),
            "eu": {"proj": mine.get("proj_league_score"), "s": [_stat(mine, k) for k in keys]},
            "l": [card(match, r) for _, match, r in inside[:3]],
            "jovens": [card(match, r) for _, match, r in promises[:2]],
            "acima": [{**{k: r.get(k) for k in ("uid", "name", "club", "wage")}, "combina": match}
                      for _, match, r in above if match >= best + 3][:2],
            "cabem": len(inside),
            "filtro": {"sal": limit, "ate": None if fee > 0 else until, "idade": 31, "min": 450,
                       "estat": as_filter(floors)},
            "filtro_jovens": {"sal": limit, "ate": None if fee > 0 else until, "idade": 21, "min": 450,
                              "estat": [{"key": "potencial", "op": "min", "value": future}, *as_filter(young_floors)]}}


def _own_deals(career_save: Any, managed_uid: str, players: dict[int, Any]) -> list[dict[str, Any]]:
    """Propostas do meu clube que ainda nao viraram contratacao."""
    out: list[dict[str, Any]] = []
    try:
        for o in career_save.transfer_offers():
            if str(o.buyer_club_uid) != managed_uid:
                continue
            pl = players.get(o.player_uid)
            out.append({"uid": str(o.player_uid), "nome": o.player_name, "clube": o.seller_club_name,
                        "natural": list(getattr(pl, "natural_positions", None) or ()),
                        "fase": "contrato" if getattr(o.status, "raw", None) == 5 else "proposta"})
    except Exception:
        return []  # save sem essa tabela: a pagina so nao mostra as negociacoes
    return out


def _own_tactics(career_save: Any, managed_uid: str) -> dict[str, Any]:
    """Taticas e escalacao do time principal, para a pagina "Meu time"."""
    out: dict[str, Any] = {"taticas": [], "escalacao": [], "reservas": []}
    side = {1: "L", 2: "R"}
    code = {0: "GK", 2: "DR", 3: "DL", 4: "DC", 5: "WBR", 6: "WBL", 7: "DM", 8: "MR", 9: "ML",
            10: "MC", 11: "AMR", 12: "AML", 13: "AMC", 14: "STC"}

    def spot(positions: Any, mask: int, role: str | None) -> dict[str, Any]:
        return {"pos": next((code[p.raw] for p in positions if p.raw in code), ""), "lado": side.get(mask >> 20, ""), "funcao": role or ""}

    try:
        for t in career_save.tactics():
            if str(t.club_uid) != managed_uid or t.team_slot != 0:
                continue
            slots = []
            for s in t.slots:
                idx = s.out_of_possession_position_index
                d = t.slots[idx] if idx is not None and 0 <= idx < len(t.slots) else s
                slots.append({"n": s.number,
                              "com": spot(s.in_possession_positions, s.in_possession_mask, s.in_possession_role),
                              "sem": spot(d.out_of_possession_positions, d.out_of_possession_mask, d.out_of_possession_role)})
            sinal = "-".join(str(v) for k, v in sorted(t.unknown.items()) if k.startswith("team_instruction_"))
            out["taticas"].append({"nome": t.name, "vagas": slots, "mentalidade": t.mentality.raw, "sinal": sinal})
        for s in career_save.selections():
            if str(s.club_uid) == managed_uid and s.team_slot == 0 and s.player_uid is not None:
                out["reservas" if s.substitute else "escalacao"].append({"n": s.slot, "uid": str(s.player_uid)})
    except Exception as exc:
        out["erro"] = str(exc)
    return out


def _ability(pl: Any) -> dict[str, int | None]:
    """Nivel e potencial do save. A partir dos 29 anos quase ninguem cresce: vale o nivel de hoje."""
    ability = getattr(pl, "ability", None)
    now, peak = getattr(ability, "current", None), getattr(ability, "potential", None)
    return {"nivel": now, "potencial": now if (pl.age or 0) >= 29 else peak}


def _star_scale(values: list[int]) -> Any:
    """Regua de estrelas: o jogador do meio da liga vale 3 e cada estrela e um desvio padrao."""
    if len(values) < 20:
        return lambda v: None
    middle = statistics.median(values)
    spread = max(4.0, statistics.pstdev(values))
    return lambda v: None if v is None else round(3 + (v - middle) / spread, 1)


def _to_stars(groups: Iterable[list[dict[str, Any]]], league: str, managed_uid: str) -> Any:
    """Troca nivel e potencial por estrelas relativas a liga do clube, sem gravar o numero do FM."""
    unique = {id(r): r for recs in groups for r in recs}.values()
    by_uid = {r["uid"]: r for r in unique if r.get("nivel") is not None}
    # So quem joga de verdade define o jogador tipico; no comeco da temporada, vale todo mundo.
    peers = [r for r in by_uid.values() if league and r.get("league") == league]
    regulars = [r["nivel"] for r in peers if (r.get("minutes") or 0) >= 450]
    same = regulars if len(regulars) >= 100 else [r["nivel"] for r in peers]
    if len(same) < 20:
        same = [r["nivel"] for r in by_uid.values() if str(r.get("club_uid")) == str(managed_uid)]
    stars = _star_scale(same)
    for r in unique:
        r["nivel"], r["potencial"] = stars(r.get("nivel")), stars(r.get("potencial"))
    return stars


def _own_reputation_limits(players: Iterable[Any], managed_uid: str) -> tuple[float, float] | None:
    """(boa, media): ate onde vai a reputacao de quem ja joga no meu time principal."""
    mine = sorted(rep for pl in players
                  if str(pl.club_uid) == str(managed_uid) and not getattr(pl, "team_slot", 0) and not getattr(pl, "on_loan", False)
                  and (rep := getattr(getattr(pl, "reputation", None), "current", None)))
    if len(mine) < 11:
        return None
    return mine[int((len(mine) - 1) * 0.75)], mine[int((len(mine) - 1) * 0.9)]


def _chance(rep: float | None, club_rep: float | None, limits: tuple[float, float] | None, my_rep: float) -> int | None:
    """Chance de o jogador aceitar vir: 3 boa, 2 media, 1 baixa. So informa e filtra; nao entra em nota nenhuma."""
    if not rep or not limits:
        return None
    level = 3 if rep <= limits[0] else 2 if rep <= limits[1] else 1
    # Quem ja esta em clube bem maior que o meu costuma nao querer descer.
    if my_rep and club_rep and club_rep > my_rep * 1.3:
        level -= 1
    return max(1, level)
