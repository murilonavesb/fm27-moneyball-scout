"""Which league each club plays in, and how strong it is."""

from __future__ import annotations

import re
import statistics
import struct
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping

from .common import _CUP_COMP_RE, _is_women_club, _robust_rep

_RESERVE_LEAGUE_SUFFIX_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\b(?:u-?17|under[- ]?17|sub[- ]?17)\b", re.IGNORECASE), "U17"),
    (re.compile(r"\b(?:u-?18|under[- ]?18|sub[- ]?18)\b", re.IGNORECASE), "U18"),
    (re.compile(r"\b(?:u-?19|under[- ]?19|sub[- ]?19|a-junioren|juvenil)\b", re.IGNORECASE), "U19"),
    (re.compile(r"\b(?:u-?20|under[- ]?20|sub[- ]?20|primavera)\b", re.IGNORECASE), "U20"),
    (re.compile(r"\b(?:u-?21|under[- ]?21|premier league 2)\b", re.IGNORECASE), "U21"),
    (re.compile(r"\b(?:u-?23|under[- ]?23|liga revela[cç][aã]o)\b", re.IGNORECASE), "U23"),
    (re.compile(r"\breserves?\b", re.IGNORECASE), "Reserves"),
)


def _reserve_team_suffix(team_slot: int, league_name: str, nation: str) -> str:
    for pattern, suffix in _RESERVE_LEAGUE_SUFFIX_PATTERNS:
        if league_name and pattern.search(league_name):
            return suffix
    if team_slot == 1:
        return "2" if nation == "France" else "II"
    return "Youth"


def _build_comp_rules_map(comp_rules: Iterable[Any]) -> dict[int, dict[str, int | None]]:
    """Index competition rule metadata by competition_id."""
    rules_by_comp: dict[int, dict[str, int | None]] = {}
    for rule in comp_rules:
        comp_id = getattr(rule, "competition_id", None)
        if comp_id is None:
            continue
        rel = getattr(rule, "relegation_places", None)
        prom = getattr(rule, "promotion_places", None)
        playoff = getattr(rule, "playoff_places", None)
        fpc = getattr(rule, "fixtures_per_club", None)
        prev = rules_by_comp.get(comp_id)
        if prev is None:
            rules_by_comp[comp_id] = {
                "rel_places": int(rel) if rel is not None else None,
                "prom_places": int(prom) if prom is not None else None,
                "playoff_places": int(playoff) if playoff is not None else None,
                "fixtures_per_club": int(fpc) if fpc is not None else None,
            }
        else:
            if ((rel or 0) > (prev["rel_places"] or 0)) or ((prom or 0) > (prev["prom_places"] or 0)):
                prev["rel_places"] = int(rel) if rel is not None else None
                prev["prom_places"] = int(prom) if prom is not None else None
                prev["playoff_places"] = int(playoff) if playoff is not None else None
            if fpc is not None:
                fpc_i = int(fpc)
                if prev["fixtures_per_club"] is None or fpc_i > prev["fixtures_per_club"]:
                    prev["fixtures_per_club"] = fpc_i
    return rules_by_comp


def _is_short_state_table(table: Any, rules_by_cid: Mapping[int, Any] | None) -> bool:
    """Return True for short regional/state sub-tournaments (1..12 played and <=14 fixtures)."""
    if not rules_by_cid:
        return False
    max_played = max((int(getattr(row, "played", None) or 0) for row in table.rows), default=0)
    if not (0 < max_played <= 12):
        return False
    rule = rules_by_cid.get(table.competition_id)
    if isinstance(rule, Mapping):
        fpc = rule.get("fixtures_per_club")
    else:
        fpc = getattr(rule, "fixtures_per_club", None) if rule is not None else None
    return fpc is None or int(fpc) <= 14


def _resolve_leagues_from_tables(
    tables: Iterable[Any],
    clubs_by_uid: Mapping[int, Any],
    comps_by_id: Mapping[int, Any],
    rules_by_cid: Mapping[int, Any] | None = None,
) -> tuple[dict[int, tuple[str, str]], dict[int, tuple[str, str]]]:
    best_club_score: dict[int, tuple[int, int, int, int]] = {}
    resolved_clubs: dict[int, tuple[str, str]] = {}
    best_team_score: dict[int, tuple[int, int, int, int]] = {}
    resolved_teams: dict[int, tuple[str, str]] = {}
    for table in tables:
        if table.competition_id is None or not table.competition_name or not table.rows:
            continue
        if _CUP_COMP_RE.search(table.competition_name):
            continue
        if _is_short_state_table(table, rules_by_cid):
            continue
        nat_counts: Counter[int] = Counter()
        slot0_count = 0
        for row in table.rows:
            if row.team_slot == 0:
                slot0_count += 1
            club = clubs_by_uid.get(row.club_uid) if row.club_uid is not None else None
            if club is not None and not _is_women_club(club) and club.nation_id is not None:
                nat_counts[club.nation_id] += 1
        if not nat_counts:
            continue
        dom_nat, dom_cnt = nat_counts.most_common(1)[0]
        if dom_cnt <= len(table.rows) / 2.0:
            continue
        has_rounds = 1 if any(row.rounds_per_venue is not None for row in table.rows) else 0
        comp = comps_by_id.get(table.competition_id)
        league_id = str(comp.database_id) if (comp and comp.database_id is not None) else ""
        club_count = int(table.club_count or len(table.rows))
        is_cup = 0
        is_senior_table = slot0_count > len(table.rows) / 2.0
        for row in table.rows:
            if row.club_uid is None:
                continue
            club = clubs_by_uid.get(row.club_uid)
            if club is None or _is_women_club(club) or club.nation_id != dom_nat:
                continue
            played = int(row.played or 0)
            score = (1 - is_cup, club_count, has_rounds, played)
            if is_senior_table and row.team_slot == 0:
                if row.club_uid not in best_club_score or score > best_club_score[row.club_uid]:
                    best_club_score[row.club_uid] = score
                    resolved_clubs[row.club_uid] = (table.competition_name, league_id)
            row_team_id = getattr(row, "team_id", None)
            if row_team_id is not None:
                if row_team_id not in best_team_score or score > best_team_score[row_team_id]:
                    best_team_score[row_team_id] = score
                    resolved_teams[row_team_id] = (table.competition_name, league_id)
    return resolved_clubs, resolved_teams


def _resolve_club_leagues(
    tables: Iterable[Any],
    clubs_by_uid: Mapping[int, Any],
    comps_by_id: Mapping[int, Any],
) -> dict[int, tuple[str, str]]:
    resolved_clubs, _ = _resolve_leagues_from_tables(tables, clubs_by_uid, comps_by_id)
    return resolved_clubs


def _resolve_scheduled_leagues(
    fixtures: Iterable[Any],
    clubs_by_uid: Mapping[int, Any],
    comps_by_id: Mapping[int, Any],
    season_start_year: int,
) -> tuple[dict[int, tuple[str, str]], dict[int, tuple[str, str]]]:
    stages: dict[tuple[str, str, int], set[tuple[int, int]]] = defaultdict(set)
    team_meta: dict[int, tuple[int, int]] = {}
    for match in fixtures:
        home_tid = getattr(match, "home_team_id", None)
        away_tid = getattr(match, "away_team_id", None)
        if (
            match.season_start_year != season_start_year
            or match.stage_id is None
            or not match.competition_name
            or _CUP_COMP_RE.search(match.competition_name)
            or match.round is not None
            or match.round_index is None
            or home_tid is None
            or away_tid is None
            or home_tid == away_tid
        ):
            continue
        home = clubs_by_uid.get(match.home_club_uid)
        away = clubs_by_uid.get(match.away_club_uid)
        if (
            home is None or away is None
            or home.nation_id is None or home.nation_id != away.nation_id
            or _is_women_club(home) or _is_women_club(away)
        ):
            continue
        comp = comps_by_id.get(match.competition_id)
        league_id = str(comp.database_id) if comp and comp.database_id is not None else ""
        stages[(match.competition_name, league_id, match.stage_id)].add((home_tid, away_tid))
        team_meta[home_tid] = (home.uid, int(match.home_team_slot or 0))
        team_meta[away_tid] = (away.uid, int(match.away_team_slot or 0))

    resolved_clubs: dict[int, tuple[str, str]] = {}
    resolved_teams: dict[int, tuple[str, str]] = {}
    for (league, league_id, _), pairs in sorted(stages.items(), key=lambda item: -len(item[1])):
        teams = {tid for pair in pairs for tid in pair}
        # Require a complete domestic home-and-away schedule before using it as a league.
        if len(teams) >= 6 and len(pairs) == len(teams) * (len(teams) - 1):
            slot0_count = sum(1 for tid in teams if team_meta[tid][1] == 0)
            is_senior_stage = slot0_count > len(teams) / 2.0
            for tid in teams:
                resolved_teams.setdefault(tid, (league, league_id))
                club_uid, slot = team_meta[tid]
                if is_senior_stage and slot == 0:
                    resolved_clubs.setdefault(club_uid, (league, league_id))
    return resolved_clubs, resolved_teams


def _current_schedule(
    fixtures: list[Any],
    clubs_by_uid: Mapping[int, Any],
    comps_by_id: Mapping[int, Any],
    season_start_year: int,
    year: int,
    calendar_nations: set[int],
) -> tuple[dict[int, tuple[str, str]], dict[int, tuple[str, str]]]:
    """Divisao de cada clube pela tabela de jogos. De janeiro a junho, onde a temporada
    segue o ano civil, vale a tabela do ano novo, ja com quem subiu e quem caiu."""
    clubs, teams = _resolve_scheduled_leagues(fixtures, clubs_by_uid, comps_by_id, season_start_year)
    if year <= season_start_year or not calendar_nations:
        return clubs, teams
    own = [f for f in fixtures if f.season_start_year == year
           and getattr(clubs_by_uid.get(f.home_club_uid), "nation_id", None) in calendar_nations]
    new_clubs, new_teams = _resolve_scheduled_leagues(own, clubs_by_uid, comps_by_id, year)
    renewed = set(new_teams.values())
    return ({**{k: v for k, v in clubs.items() if v not in renewed}, **new_clubs},
            {**{k: v for k, v in teams.items() if v not in renewed}, **new_teams})


def _resolve_scheduled_club_leagues(
    fixtures: Iterable[Any],
    clubs_by_uid: Mapping[int, Any],
    comps_by_id: Mapping[int, Any],
    season_start_year: int,
) -> dict[int, tuple[str, str]]:
    resolved_clubs, _ = _resolve_scheduled_leagues(fixtures, clubs_by_uid, comps_by_id, season_start_year)
    return resolved_clubs


def _club_reputation_map(
    save_path: Path,
    info: Any,
    clubs_in_order: Iterable[Any],
) -> dict[int, int]:
    """Return {club_uid: reputation}, recovering from game_db if fmsave status walk missed the table."""
    clubs = list(clubs_in_order)
    reps = {c.uid: int(c.reputation) for c in clubs if c.reputation}
    if len(reps) >= max(10, len(clubs) // 4):
        return reps

    try:
        from fmsave._container import read_index, read_section
        from fmsave._layouts import ClubStatusLayout, find_layout

        game_db_schema = (getattr(info, "section_schemas", None) or {}).get("game_db")
        build = getattr(info, "build", "") or ""
        layout = find_layout(ClubStatusLayout, "game_db", game_db_schema, build).layout
        idx = read_index(save_path)
        gdb = read_section(idx, "game_db")
    except Exception:
        return reps

    buf_len = len(gdb)
    zero_prefix = b"\x00" * layout.confirmation_zero_bytes
    zero_rel_offset = layout.ordinal_offset - layout.confirmation_zero_bytes
    window_span = layout.search_window_bytes + 8
    recovered: dict[int, int] = {}
    cursor = 0
    prev_ordinal = -1
    started = False
    leading_misses = 0

    for club in clubs:
        if club.uid <= 0:
            continue
        stored_uid = club.uid - 1
        pat = struct.pack("<II", stored_uid, stored_uid)
        search_end = min(buf_len, cursor + window_span) if started else buf_len
        hit = gdb.find(pat, cursor, search_end)
        accepted = False
        while hit >= 0:
            ord_at = hit + layout.ordinal_offset
            kind_at = hit + layout.kind_offset
            zero_at = hit + zero_rel_offset
            if 0 <= ord_at and kind_at < buf_len and (started or (zero_at >= 0 and gdb.startswith(zero_prefix, zero_at))):
                ordinal = struct.unpack_from("<I", gdb, ord_at)[0]
                kind = gdb[kind_at]
                if prev_ordinal < ordinal < layout.ordinal_limit and kind in (layout.normal_kind, layout.stub_kind):
                    accepted = True
                    prev_ordinal = ordinal
                    cursor = kind_at
                    if kind == layout.normal_kind:
                        rep_at = hit + layout.reputation_offset
                        if rep_at + 2 <= buf_len:
                            rep = struct.unpack_from("<H", gdb, rep_at)[0]
                            lo_rep, hi_rep = layout.reputation_range
                            if lo_rep <= rep <= hi_rep:
                                recovered[club.uid] = rep
                    break
            hit = gdb.find(pat, hit + 1, search_end)
        if accepted:
            started = True
        elif not started:
            leading_misses += 1
            if leading_misses >= layout.maximum_leading_misses:
                break

    return recovered if len(recovered) > len(reps) else reps


def _calendar_nations(fixtures: Iterable[Any], clubs_by_uid: Mapping[int, Any]) -> set[int]:
    """Paises cuja temporada de clubes cabe em um ano civil, pelas datas dos jogos de liga."""
    games: dict[tuple[int, int], Counter[tuple[int, int]]] = defaultdict(Counter)
    for f in fixtures:
        if not f.date or f.season_start_year is None or not f.competition_name or _CUP_COMP_RE.search(f.competition_name):
            continue
        home, away = clubs_by_uid.get(f.home_club_uid), clubs_by_uid.get(f.away_club_uid)
        if home is None or away is None or home.nation_id is None or home.nation_id != away.nation_id:
            continue
        games[(home.nation_id, int(f.season_start_year))][(f.date.year, f.date.month)] += 1
    votes: Counter[int] = Counter()
    for (nation, year), months in games.items():
        if len(months) < 4:  # poucos meses nao mostram a temporada inteira
            continue
        # Amistosos de dezembro contam para a temporada seguinte: basta a grande maioria cair no ano.
        inside = sum(n for (y, _), n in months.items() if y == year) / months.total()
        whole_year = inside >= 0.85 and min(m for y, m in months if y == year) <= 5
        votes[nation] += months.total() if whole_year else -months.total()  # uma copa pequena pesa menos que a liga
    return {nation for nation, n in votes.items() if n > 0}


def _extract_league_table_context(
    tables: Iterable[Any],
    clubs_by_uid: Mapping[int, Any],
    comp_rules: Iterable[Any] = (),
    *, women: bool = False,
) -> tuple[dict[int, dict[str, Any]], dict[int, dict[str, Any]]]:
    """Return domestic league table context keyed by club_uid (senior) and team_id."""
    rules_by_comp = _build_comp_rules_map(comp_rules)

    best_club_score: dict[int, tuple[int, int, int, int]] = {}
    club_ctx: dict[int, dict[str, Any]] = {}
    best_team_score: dict[int, tuple[int, int, int, int]] = {}
    team_ctx: dict[int, dict[str, Any]] = {}

    for table in tables:
        if table.competition_id is None or not table.competition_name or not table.rows:
            continue
        if _CUP_COMP_RE.search(table.competition_name):
            continue
        if _is_short_state_table(table, rules_by_comp):
            continue
        nat_counts: Counter[int] = Counter()
        slot0_count = 0
        for row in table.rows:
            if row.team_slot == 0:
                slot0_count += 1
            club = clubs_by_uid.get(row.club_uid) if row.club_uid is not None else None
            if club is not None and _is_women_club(club) == women and club.nation_id is not None:
                nat_counts[club.nation_id] += 1
        if not nat_counts:
            continue
        dom_nat, dom_cnt = nat_counts.most_common(1)[0]
        if dom_cnt <= len(table.rows) / 2.0:
            continue
        has_rounds = 1 if any(getattr(row, "rounds_per_venue", None) is not None for row in table.rows) else 0
        club_count = int(table.club_count or len(table.rows))
        is_cup = 0
        is_senior_table = slot0_count > len(table.rows) / 2.0

        rule_entry = rules_by_comp.get(table.competition_id) or {}
        rel_places = rule_entry.get("rel_places")
        prom_places = rule_entry.get("prom_places")
        playoff_places = rule_entry.get("playoff_places")
        for row in table.rows:
            if row.club_uid is None:
                continue
            club = clubs_by_uid.get(row.club_uid)
            if club is None or _is_women_club(club) != women or club.nation_id != dom_nat:
                continue
            played = int(getattr(row, "played", None) or 0)
            points = getattr(row, "points", None)
            gf = getattr(row, "goals_for", None)
            ga = getattr(row, "goals_against", None)
            pos = getattr(row, "position", None)
            info_dict: dict[str, Any] = {
                "pos": int(pos) if pos is not None else None,
                "size": club_count,
                "played": played,
                "ppg": round(float(points) / played, 2) if (played > 0 and points is not None) else None,
                "gd_p90": round((float(gf) - float(ga)) / played, 2)
                if (played > 0 and gf is not None and ga is not None)
                else None,
                "gf": int(gf) if gf is not None else None,
                "ga": int(ga) if ga is not None else None,
                "comp_id": table.competition_id,
                "rel_places": rel_places,
                "prom_places": prom_places,
                "playoff_places": playoff_places,
            }
            score = (1 - is_cup, club_count, has_rounds, played)
            if is_senior_table and row.team_slot == 0:
                if row.club_uid not in best_club_score or score > best_club_score[row.club_uid]:
                    best_club_score[row.club_uid] = score
                    club_ctx[row.club_uid] = info_dict
            row_team_id = getattr(row, "team_id", None)
            if row_team_id is not None:
                if row_team_id not in best_team_score or score > best_team_score[row_team_id]:
                    best_team_score[row_team_id] = score
                    team_ctx[row_team_id] = info_dict
    return club_ctx, team_ctx


def _compute_hist_comp_context(
    season_history: Iterable[Any],
    clubs_by_uid: Mapping[int, Any],
    comps_by_id: Mapping[int, Any],
    club_reps: Mapping[int, int],
) -> tuple[dict[tuple[int, int], int], dict[tuple[int, int], float]]:
    """Resolve per-(club_uid, season_year) mode competition_reference and robust historical comp reps."""
    club_comp_counts: dict[tuple[int, int], Counter[int]] = defaultdict(Counter)
    club_comp_mins: dict[tuple[int, int], Counter[int]] = defaultdict(Counter)

    for hist in season_history:
        yr = getattr(hist, "season_year", None)
        if yr is None:
            continue
        kind_str = str(getattr(hist.kind, "value", hist.kind))
        if kind_str != "league":
            continue
        mins = float(getattr(hist, "minutes", None) or 0)
        if mins < 300:
            continue
        tslot = getattr(hist, "team_slot", None)
        if tslot not in (None, 0):
            continue
        c_uid = getattr(hist, "club_uid", None)
        if c_uid is None:
            continue
        club = clubs_by_uid.get(c_uid)
        if _is_women_club(club):
            continue
        comp_ref = getattr(hist, "competition_reference", None)
        if comp_ref is None or int(comp_ref) == 65535:
            continue
        comp_ref_i = int(comp_ref)
        comp = comps_by_id.get(comp_ref_i)
        comp_name = (getattr(comp, "name", None) or "").strip() if comp is not None else ""
        if not comp_name or _CUP_COMP_RE.search(comp_name):
            continue
        key = (int(c_uid), int(yr))
        club_comp_counts[key][comp_ref_i] += 1
        club_comp_mins[key][comp_ref_i] += mins

    hist_club_comp: dict[tuple[int, int], int] = {}
    comp_year_reps: dict[tuple[int, int], list[int]] = defaultdict(list)
    for (c_uid, yr), counts in club_comp_counts.items():
        mins_map = club_comp_mins[(c_uid, yr)]
        best_comp = max(counts, key=lambda cref: (counts[cref], mins_map[cref], -cref))
        hist_club_comp[(c_uid, yr)] = best_comp
        club = clubs_by_uid.get(c_uid)
        rep = club_reps.get(c_uid) or (int(club.reputation) if (club is not None and getattr(club, "reputation", None)) else 0)
        if rep > 0:
            comp_year_reps[(best_comp, yr)].append(int(rep))

    hist_comp_rep: dict[tuple[int, int], float] = {}
    for key, reps in comp_year_reps.items():
        if len(reps) >= 8:
            rep_val, _ = _robust_rep(reps)
            if rep_val is not None:
                hist_comp_rep[key] = rep_val

    return hist_club_comp, hist_comp_rep


def _compute_loaded_leagues(
    clubs_by_uid: Mapping[int, Any],
    club_reps: Mapping[int, int],
    resolved_leagues: Mapping[int, tuple[str, str]],
    club_table_ctx: Mapping[int, Mapping[str, Any]] | None = None,
) -> tuple[dict[str, dict[str, Any]], dict[str, int | None], float | None]:
    """Compute robust league reputations and metadata for loaded senior domestic leagues."""
    league_reps: dict[str, list[int]] = defaultdict(list)
    league_ppgs: dict[str, list[float]] = defaultdict(list)
    league_nats: dict[str, Counter[int]] = defaultdict(Counter)
    table_ctx = club_table_ctx or {}

    for uid, (lg_name, _) in resolved_leagues.items():
        if not lg_name:
            continue
        club = clubs_by_uid.get(uid)
        if _is_women_club(club):
            continue
        if club is not None and getattr(club, "nation_id", None) is not None:
            league_nats[lg_name][int(club.nation_id)] += 1
        rep = club_reps.get(uid) or (int(club.reputation) if (club is not None and getattr(club, "reputation", None)) else 0)
        if rep > 0:
            league_reps[lg_name].append(int(rep))
        ctx = table_ctx.get(uid)
        if ctx is not None and ctx.get("ppg") is not None:
            league_ppgs[lg_name].append(float(ctx["ppg"]))

    min_clubs = 8 if len(resolved_leagues) >= 20 else 1
    loaded_leagues: dict[str, dict[str, Any]] = {}
    loaded_league_nation: dict[str, int | None] = {}
    for lg_name, reps in league_reps.items():
        if len(reps) < min_clubs:
            continue
        rep_val, tier_source = _robust_rep(reps)
        if rep_val is None:
            continue
        ppgs = league_ppgs.get(lg_name) or []
        avg_ppg = round(sum(ppgs) / len(ppgs), 2) if ppgs else None
        loaded_leagues[lg_name] = {
            "rep": rep_val,
            "club_count": len(reps),
            "tier_source": tier_source,
            "avg_ppg": avg_ppg,
        }
        nat_ctr = league_nats.get(lg_name)
        loaded_league_nation[lg_name] = nat_ctr.most_common(1)[0][0] if nat_ctr else None

    loaded_median_rep = (
        round(statistics.median(v["rep"] for v in loaded_leagues.values()), 1)
        if loaded_leagues
        else None
    )
    return loaded_leagues, loaded_league_nation, loaded_median_rep


def _build_other_league_proxy_context(
    clubs_by_uid: Mapping[int, Any],
    club_reps: Mapping[int, int],
    loaded_leagues: Mapping[str, Mapping[str, Any]],
    loaded_league_nation: Mapping[str, int | None],
) -> tuple[dict[int, float], dict[int, list[int]]]:
    """Precompute nation 12+-club loaded min-rep caps and sorted per-nation club reputations."""
    nat_12plus_min_rep: dict[int, float] = {}
    for lg_name, info in loaded_leagues.items():
        if int(info.get("club_count") or 0) >= 12:
            nid = loaded_league_nation.get(lg_name)
            if nid is not None:
                rep_v = float(info["rep"])
                if nid not in nat_12plus_min_rep or rep_v < nat_12plus_min_rep[nid]:
                    nat_12plus_min_rep[nid] = rep_v

    nat_club_reps: dict[int, list[int]] = defaultdict(list)
    for club in clubs_by_uid.values():
        if _is_women_club(club) or getattr(club, "nation_id", None) is None:
            continue
        rep = club_reps.get(club.uid) or (int(club.reputation) if getattr(club, "reputation", None) else 0)
        if rep > 0:
            nat_club_reps[int(club.nation_id)].append(int(rep))
    for reps in nat_club_reps.values():
        reps.sort(reverse=True)

    return nat_12plus_min_rep, dict(nat_club_reps)


def _resolve_other_proxy(
    club_uid: int | None,
    club_obj: Any,
    club_rep: int | float,
    *,
    season_start_year: int | None,
    hist_club_comp: Mapping[tuple[int, int], int],
    hist_comp_rep: Mapping[tuple[int, int], float],
    loaded_comp_ids: set[int] | frozenset[int],
    comps_by_id: Mapping[int, Any],
    nat_12plus_min_rep: Mapping[int, float],
    nat_club_reps: Mapping[int, list[int]],
) -> tuple[float | None, str, str | None]:
    """Resolve 4-tier league_rep_proxy for unloaded '(Other)' clubs without leaking raw club_rep."""
    c_rep = float(club_rep or 0)
    if club_uid is not None and season_start_year is not None and hist_club_comp:
        for yr in (season_start_year, season_start_year - 1, season_start_year - 2):
            comp_ref = hist_club_comp.get((int(club_uid), yr))
            if comp_ref is None or comp_ref in loaded_comp_ids:
                continue
            rep = hist_comp_rep.get((comp_ref, yr))
            if rep is None and yr == season_start_year:
                rep = hist_comp_rep.get((comp_ref, season_start_year - 1))
            if rep is not None and rep > 0:
                comp_obj = comps_by_id.get(comp_ref)
                comp_name = (getattr(comp_obj, "name", None) or "").strip() if comp_obj is not None else ""
                if comp_name:
                    return float(rep), "hist_comp", comp_name

    nid = int(club_obj.nation_id) if (club_obj is not None and getattr(club_obj, "nation_id", None) is not None) else None
    if nid is not None and nid in nat_12plus_min_rep:
        cap_rep = float(nat_12plus_min_rep[nid]) - 250.0
        if cap_rep > 0:
            proxy = round(min(c_rep, cap_rep), 1) if c_rep > 0 else round(cap_rep, 1)
            return proxy, "loaded_nat_cap", None

    if nid is not None and nid in nat_club_reps and len(nat_club_reps[nid]) >= 2:
        reps_desc = nat_club_reps[nid]
        top18_slice = reps_desc[:18]
        top18_rep, _ = _robust_rep(top18_slice)
        if top18_rep is not None:
            if c_rep <= 0 or c_rep >= top18_slice[-1]:
                return top18_rep, "nat_top", None
            all_rep, _ = _robust_rep(reps_desc)
            if all_rep is not None:
                return round(min(top18_rep, 0.5 * c_rep + 0.5 * all_rep), 1), "nat_lower", None

    if c_rep > 0:
        return round(c_rep, 1), "club_fallback", None
    return None, "none", None
