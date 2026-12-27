"""Player history read from the save: seasons, splits, injuries, traits and contracts."""

from __future__ import annotations

import statistics
import struct
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from typing import Any, Iterable, Mapping

from .catalog import (
    MIN_CLUB_SQUAD_MINUTES, MIN_CLUB_SQUAD_PLAYERS, MIN_LEAGUE_CLUBS_FOR_POSS, MIN_MATCHES_BIG_GAME,
    MIN_MATCHES_CONSISTENCY, STANDARD_RELEASE_CLAUSE_LABELS, SUM_COUNT_FIELDS, TRAIT_LABELS,
)
from .common import _is_women_club, _player_effective_club_uid, _raw_num, _season_name
from .leagues import _compute_loaded_leagues
from .metrics import _compute_metrics


def _recover_league_pressures(
    career_save: Any,
    info: Any,
) -> dict[tuple[int, int | None], list[tuple[int, float, float]]]:
    """Recover FM27 pressures counts directly when fmsave omits them as unsupported_fields."""
    container_index = getattr(career_save, "_container_index", None)
    context = getattr(career_save, "_context", None)
    build = getattr(info, "build", "") or ""
    if container_index is None or context is None or not build:
        return {}

    try:
        from fmsave.readers.season_stats import find_season_stats_layout, read_season_stats_section

        layout = find_season_stats_layout(build)
        unsupported = frozenset(getattr(layout, "unsupported_fields", ()) or ())
        if "pressures_attempted" not in unsupported and "pressures_completed" not in unsupported:
            return {}
        if "league" not in layout.slot_kinds:
            return {}
        league_slot = layout.slot_kinds.index("league")
        field_specs = {name: (offset, code, unit) for name, offset, code, unit in layout.fields}
        if not {"minutes", "pressures_attempted", "pressures_completed"}.issubset(field_specs):
            return {}

        min_off, min_code, min_unit = field_specs["minutes"]
        pa_off, pa_code, pa_unit = field_specs["pressures_attempted"]
        pc_off, pc_code, pc_unit = field_specs["pressures_completed"]

        body, walk = read_season_stats_section(container_index, layout)
        player_records = context.player_records()
        players = career_save.players()
        pindex_to_player = {
            player_records.pindexes[player_records.position_by_uid[pl.uid]]: (pl.uid, getattr(pl, "team_id", None))
            for pl in players
        }

        recovered: dict[tuple[int, int | None], list[tuple[int, float, float]]] = {}
        keys_seen: set[int] = set()
        for rec in walk.records:
            if rec.key in keys_seen:
                continue
            keys_seen.add(rec.key)
            player_info = pindex_to_player.get(rec.key - 1)
            if player_info is None:
                continue
            uid, own_team_id = player_info
            for team_id, team_lines in ((own_team_id, rec.own_lines), *rec.other_teams):
                if league_slot >= len(team_lines):
                    continue
                line_offset = team_lines[league_slot]
                if line_offset is None:
                    continue
                mins_raw = struct.unpack_from(f"<{min_code}", body, line_offset + min_off)[0]
                pa_raw = struct.unpack_from(f"<{pa_code}", body, line_offset + pa_off)[0]
                pc_raw = struct.unpack_from(f"<{pc_code}", body, line_offset + pc_off)[0]
                mins = int(round(mins_raw / min_unit)) if min_unit != 1 else int(mins_raw)
                pa = float(pa_raw) / pa_unit if pa_unit != 1 else float(pa_raw)
                pc = float(pc_raw) / pc_unit if pc_unit != 1 else float(pc_raw)
                recovered.setdefault((uid, team_id), []).append((mins, pa, pc))
        return recovered
    except Exception:
        return {}


def _is_filtered_reserve_row(pl: Any, row: Any, row_club: Any) -> bool:
    if pl is None:
        return False
    pl_is_first_team = (
        getattr(pl, "team_club_uid", None) is None
        and getattr(pl, "team_slot", None) in (None, 0)
    )
    if not pl_is_first_team:
        return False
    row_slot = getattr(row, "team_slot", None)
    is_reserve_slot = row_slot is not None and row_slot > 0
    is_child_affiliate = (
        pl.club_uid is not None
        and row_club is not None
        and getattr(row_club, "parent_club_uid", None) == pl.club_uid
    )
    return is_reserve_slot or is_child_affiliate


def _accumulate_stat_row(
    bucket: dict[str, float | None],
    row: Any,
    recovered_pair: tuple[float, float] | None = None,
) -> None:
    for field in SUM_COUNT_FIELDS:
        val = getattr(row, field, None)
        if val is None and recovered_pair is not None:
            if field == "pressures_attempted":
                val = recovered_pair[0]
            elif field == "pressures_completed":
                val = recovered_pair[1]
        if val is None:
            bucket[field] = None
        elif field not in bucket:
            bucket[field] = float(val)
        elif bucket[field] is not None:
            bucket[field] += float(val)
    rated = float(getattr(row, "rated_appearances", None) or 0)
    avg = float(getattr(row, "average_rating", None) or 0)
    if rated > 0 and avg > 0:
        bucket["_rating_sum"] = (bucket["_rating_sum"] or 0.0) + avg * rated
        bucket["_rating_apps"] = (bucket["_rating_apps"] or 0.0) + rated


# Nations whose calendar-year season has already completed archive same-club rows
# for non-transferred players (~40%-100% same-club ratio vs <2% for ongoing leagues).
_COMPLETED_NATION_MIN_SAME_CLUB_ROWS = 2
_COMPLETED_NATION_MIN_SAME_CLUB_RATIO = 0.20
# No comeco da temporada, quem ainda tem menos que isso usa os numeros da temporada passada.
_FRESH_MINUTES = 450
# Depois de uns dez jogos do time, jogar pouco ja e informacao: valem os numeros atuais.
_EARLY_CLUB_MINUTES = 900


def _last_season_stats(
    stats_agg: Mapping[int, Mapping[str, float | None]],
    season_history: Iterable[Any],
    players_by_uid: Mapping[int, Any],
    clubs_by_uid: Mapping[int, Any],
    season_start_year: int,
    calendar_nations: Iterable[int] = (),
    where: dict[int, tuple[int, int]] | None = None,
) -> dict[int, tuple[int, str, dict[str, float | None]]]:
    """Para quem esta em comeco de temporada: {jogador: (ano, nome da temporada, estatisticas dela)}.

    where, se vier, recebe a competicao em que cada um jogou mais: {jogador: (competicao, ano)}."""
    calendar_nations = set(calendar_nations)
    club_max: dict[int, float] = {}
    for uid, raw in stats_agg.items():
        pl = players_by_uid.get(uid)
        club = _player_effective_club_uid(pl) if pl is not None else None
        if club is not None:
            club_max[club] = max(club_max.get(club, 0.0), float(raw.get("minutes") or 0))
    wanted = set()
    for uid, pl in players_by_uid.items():
        club = _player_effective_club_uid(pl)
        if float((stats_agg.get(uid) or {}).get("minutes") or 0) < _FRESH_MINUTES and (
                club is None or club_max.get(club, 0.0) < _EARLY_CLUB_MINUTES):
            wanted.add(uid)
    years = (season_start_year, season_start_year - 1)
    buckets: dict[tuple[int, int], dict[str, float | None]] = {}
    names: dict[tuple[int, int], Counter[str]] = defaultdict(Counter)
    comps: dict[tuple[int, int], Counter[int]] = defaultdict(Counter)
    for hist in season_history:
        if hist.player_uid not in wanted or getattr(hist, "season_year", None) not in years:
            continue
        if str(getattr(hist.kind, "value", hist.kind)) != "league" or float(getattr(hist, "minutes", None) or 0) <= 0:
            continue
        club = clubs_by_uid.get(hist.club_uid)
        if _is_women_club(club) or _is_filtered_reserve_row(players_by_uid[hist.player_uid], hist, club):
            continue
        key = (hist.player_uid, int(hist.season_year))
        _accumulate_stat_row(buckets.setdefault(key, {"_rating_sum": 0.0, "_rating_apps": 0.0}), hist)
        names[key][_season_name(key[1], club, calendar_nations)] += float(hist.minutes)
        if (ref := getattr(hist, "competition_reference", None)) is not None:
            comps[key][int(ref)] += float(hist.minutes)
    out: dict[int, tuple[int, str, dict[str, float | None]]] = {}
    for year in years:  # a mais recente primeiro
        for uid in wanted:
            bucket = buckets.get((uid, year))
            if uid not in out and bucket and float(bucket.get("minutes") or 0) >= _FRESH_MINUTES:
                out[uid] = (year, names[(uid, year)].most_common(1)[0][0], bucket)
                if where is not None and comps[(uid, year)]:
                    where[uid] = (comps[(uid, year)].most_common(1)[0][0], year)
    return out


def _stats_league(
    where: tuple[int, int] | None,
    league: str | None,
    inferred: str | None,
    comp_id_to_league: Mapping[int, str],
    comps_by_id: Mapping[int, Any],
    hist_comp_rep: Mapping[tuple[int, int], float],
) -> tuple[str | None, float | None]:
    """Liga em que os numeros da temporada passada foram feitos, so quando nao e a liga atual dele."""
    if where is None:
        return None, None
    name = (getattr(comps_by_id.get(where[0]), "name", None) or "").strip()
    rep = hist_comp_rep.get(where)
    if not name or not rep or name in (league, inferred) or comp_id_to_league.get(where[0]) == league:
        return None, None
    return name, float(rep)


def _aggregate_league_stats(
    season_stats: Iterable[Any],
    season_history: Iterable[Any],
    players_by_uid: Mapping[int, Any],
    clubs_by_uid: Mapping[int, Any],
    season_start_year: int,
    recovered_pressures: Mapping[tuple[int, int | None], list[tuple[int, float, float]]] | None = None,
) -> dict[int, dict[str, float | None]]:
    recovered_map = recovered_pressures or {}
    pressure_cursor: Counter[tuple[int, int | None]] = Counter()
    stats_agg: dict[int, dict[str, float | None]] = {}
    seen_clubs_by_uid: dict[int, set[int]] = defaultdict(set)
    seen_teams_by_uid: dict[int, set[int]] = defaultdict(set)

    for st in season_stats:
        kind_str = str(getattr(st.kind, "value", st.kind))
        if kind_str != "league":
            continue
        rec_key = (st.player_uid, getattr(st, "team_id", None))
        rec_entries = recovered_map.get(rec_key)
        rec_idx = pressure_cursor[rec_key]
        recovered_pair: tuple[float, float] | None = None
        if rec_entries and rec_idx < len(rec_entries):
            pressure_cursor[rec_key] = rec_idx + 1
            rec_mins, rec_pa, rec_pc = rec_entries[rec_idx]
            if rec_mins == int(st.minutes or 0):
                recovered_pair = (rec_pa, rec_pc)
        st_club = clubs_by_uid.get(st.club_uid)
        if _is_women_club(st_club):
            continue
        mins = float(st.minutes or 0)
        if mins <= 0:
            continue
        pl = players_by_uid.get(st.player_uid)
        if _is_filtered_reserve_row(pl, st, st_club):
            continue
        if st.club_uid is not None:
            seen_clubs_by_uid[st.player_uid].add(st.club_uid)
        st_team_id = getattr(st, "team_id", None)
        if st_team_id is not None:
            seen_teams_by_uid[st.player_uid].add(st_team_id)
        bucket = stats_agg.setdefault(st.player_uid, {"_rating_sum": 0.0, "_rating_apps": 0.0})
        _accumulate_stat_row(bucket, st, recovered_pair)

    history_candidates: list[Any] = []
    same_by_nation: Counter[int] = Counter()
    total_by_nation: Counter[int] = Counter()
    for hist in season_history:
        if getattr(hist, "season_year", None) != season_start_year:
            continue
        kind_str = str(getattr(hist.kind, "value", hist.kind))
        if kind_str != "league":
            continue
        if float(getattr(hist, "minutes", None) or 0) <= 0:
            continue
        hist_club = clubs_by_uid.get(hist.club_uid)
        if _is_women_club(hist_club):
            continue
        history_candidates.append(hist)
        if hist_club is not None and hist_club.nation_id is not None:
            total_by_nation[hist_club.nation_id] += 1
            pl = players_by_uid.get(hist.player_uid)
            if pl is not None and hist.club_uid is not None and hist.club_uid == _player_effective_club_uid(pl):
                same_by_nation[hist_club.nation_id] += 1

    completed_nations = {
        nat_id
        for nat_id, total in total_by_nation.items()
        if same_by_nation[nat_id] >= _COMPLETED_NATION_MIN_SAME_CLUB_ROWS
        and (same_by_nation[nat_id] / total) >= _COMPLETED_NATION_MIN_SAME_CLUB_RATIO
    }

    for hist in history_candidates:
        hist_club = clubs_by_uid.get(hist.club_uid)
        if hist_club is not None and hist_club.nation_id in completed_nations:
            continue
        pl = players_by_uid.get(hist.player_uid)
        if pl is None:
            continue
        eff_club_uid = _player_effective_club_uid(pl)
        if hist.club_uid is not None and hist.club_uid == eff_club_uid:
            continue
        if hist.club_uid is not None and hist.club_uid in seen_clubs_by_uid.get(hist.player_uid, ()):
            continue
        hist_team_id = getattr(hist, "team_id", None)
        if hist_team_id is not None and hist_team_id in seen_teams_by_uid.get(hist.player_uid, ()):
            continue
        if _is_filtered_reserve_row(pl, hist, hist_club):
            continue
        bucket = stats_agg.setdefault(hist.player_uid, {"_rating_sum": 0.0, "_rating_apps": 0.0})
        _accumulate_stat_row(bucket, hist)

    return stats_agg


def _aggregate_split_stats(
    season_stats: Iterable[Any],
    clubs_by_uid: Mapping[int, Any],
    kind_target: str,
) -> dict[int, dict[str, Any]]:
    """Aggregate continental or international season stats per player."""
    buckets: dict[int, dict[str, float | None]] = {}
    for st in season_stats:
        kind_str = str(getattr(st.kind, "value", st.kind))
        if kind_str != kind_target:
            continue
        st_club = clubs_by_uid.get(getattr(st, "club_uid", None))
        if _is_women_club(st_club):
            continue
        mins = float(getattr(st, "minutes", None) or 0)
        if mins <= 0:
            continue
        b = buckets.setdefault(
            st.player_uid,
            {
                "minutes": 0.0,
                "starts": 0.0,
                "subs": 0.0,
                "goals": 0.0,
                "assists": 0.0,
                "npxg": 0.0,
                "xa": 0.0,
                "rating_sum": 0.0,
                "rating_apps": 0.0,
            },
        )
        b["minutes"] = float(b["minutes"] or 0.0) + mins
        for dst, src in (
            ("starts", "starts"),
            ("subs", "substitute_appearances"),
            ("goals", "goals"),
            ("assists", "assists"),
            ("npxg", "non_penalty_expected_goals"),
            ("xa", "expected_assists"),
        ):
            val = getattr(st, src, None)
            if val is None:
                b[dst] = None
            elif b[dst] is not None:
                b[dst] = float(b[dst]) + float(val)
        rated = float(getattr(st, "rated_appearances", None) or 0)
        avg = float(getattr(st, "average_rating", None) or 0)
        if rated > 0 and avg > 0:
            b["rating_sum"] = float(b["rating_sum"] or 0.0) + avg * rated
            b["rating_apps"] = float(b["rating_apps"] or 0.0) + rated

    out: dict[int, dict[str, Any]] = {}
    for uid, b in buckets.items():
        mins = float(b["minutes"] or 0.0)
        if mins <= 0:
            continue
        nineties = mins / 90.0
        npxg = b["npxg"]
        xa = b["xa"]
        r_apps = float(b["rating_apps"] or 0.0)
        r_sum = float(b["rating_sum"] or 0.0)
        starts = b["starts"]
        subs = b["subs"]
        out[uid] = {
            "minutes": int(round(mins)),
            "apps": int(round(starts + subs)) if (starts is not None and subs is not None) else None,
            "goals": int(round(b["goals"])) if b["goals"] is not None else None,
            "assists": int(round(b["assists"])) if b["assists"] is not None else None,
            "avg_rating": round(r_sum / r_apps, 2) if r_apps > 0 else None,
            "npxg_xa_p90": round((npxg + xa) / nineties, 3) if (npxg is not None and xa is not None) else None,
        }
    return out


def _aggregate_career_history(
    season_history: Iterable[Any],
    clubs_by_uid: Mapping[int, Any],
    season_start_year: int,
    *,
    comps_by_id: Mapping[int, Any] | None = None,
    hist_comp_rep: Mapping[tuple[int, int], float] | None = None,
    calendar_nations: Iterable[int] = (),
    finished: Iterable[int] = (),
) -> dict[int, list[dict[str, Any]]]:
    """Aggregate prior-season league stats from FM27 player_season_history.

    `finished` traz os jogadores cuja temporada do ano corrente ja acabou (Brasil, de janeiro a junho).
    """
    calendar_nations, finished = set(calendar_nations), set(finished)
    grouped: dict[tuple[int, int], dict[str, Any]] = {}
    for hist in season_history:
        yr = getattr(hist, "season_year", None)
        if yr is None or int(yr) > season_start_year or (int(yr) == season_start_year and hist.player_uid not in finished):
            continue
        kind_str = str(getattr(hist.kind, "value", hist.kind))
        if kind_str != "league":
            continue
        mins = float(getattr(hist, "minutes", None) or 0)
        if mins <= 0:
            continue
        hist_club = clubs_by_uid.get(getattr(hist, "club_uid", None))
        if _is_women_club(hist_club):
            continue
        key = (hist.player_uid, int(yr))
        b = grouped.get(key)
        if b is None:
            b = {
                "raw": {"_rating_sum": 0.0, "_rating_apps": 0.0},
                "club_mins": Counter(),
                "comp_mins": Counter(),
                "slot_mins": Counter(),
            }
            grouped[key] = b
        _accumulate_stat_row(b["raw"], hist)
        h_club_uid = getattr(hist, "club_uid", None)
        cname = (
            (hist_club.short_name or hist_club.name)
            if hist_club is not None
            else (getattr(hist, "club_short_name", None) or getattr(hist, "club_name", None) or "")
        )
        if cname:
            b["club_mins"][(cname, h_club_uid)] += mins
        comp_ref = getattr(hist, "competition_reference", None)
        if comp_ref is not None and int(comp_ref) != 65535:
            b["comp_mins"][int(comp_ref)] += mins
        tslot = getattr(hist, "team_slot", None)
        b["slot_mins"][int(tslot) if tslot is not None else 0] += mins

    by_uid: dict[int, list[dict[str, Any]]] = defaultdict(list)
    for (uid, yr), entry in grouped.items():
        raw = entry["raw"]
        mins = _raw_num(raw, "minutes")
        if mins is None or mins <= 0:
            continue
        m = _compute_metrics(raw)
        top_club, top_club_uid = (
            entry["club_mins"].most_common(1)[0][0] if entry["club_mins"] else ("", None)
        )
        top_comp_ref = entry["comp_mins"].most_common(1)[0][0] if entry["comp_mins"] else None
        top_team_slot = entry["slot_mins"].most_common(1)[0][0] if entry["slot_mins"] else 0
        comp_obj = comps_by_id.get(top_comp_ref) if (comps_by_id and top_comp_ref is not None) else None
        comp_name = (getattr(comp_obj, "name", None) or "").strip() if comp_obj is not None else ""
        comp_rep: float | None = None
        if hist_comp_rep and top_comp_ref is not None:
            comp_rep = hist_comp_rep.get((top_comp_ref, yr))
            if comp_rep is None:
                cands = [
                    (abs(y - yr), -y, rep)
                    for (cref, y), rep in hist_comp_rep.items()
                    if cref == top_comp_ref and y < season_start_year and rep is not None
                ]
                if cands:
                    comp_rep = min(cands)[2]

        by_uid[uid].append(
            {
                "season": _season_name(yr, clubs_by_uid.get(top_club_uid), calendar_nations),
                "year": yr,
                "club": top_club,
                "club_uid": top_club_uid,
                "team_slot": top_team_slot,
                "competition_reference": top_comp_ref,
                "competition_name": comp_name,
                "competition_rep": comp_rep,
                "minutes": m.get("minutes"),
                "apps": m.get("apps"),
                "goals": m.get("goals"),
                "assists": m.get("assists"),
                "avg_rating": m.get("avg_rating"),
                "npxg_p90": m.get("npxg_p90"),
                "xa_p90": m.get("xa_p90"),
                "npxg_xa_p90": m.get("npxg_xa_p90"),
                "prog_passes_p90": m.get("prog_passes_p90"),
                "tackles_cmp_p90": m.get("tackles_cmp_p90"),
                "headers_won_p90": m.get("headers_won_p90"),
                "xg_prevented_p90": m.get("xg_prevented_p90"),
                "goals_allowed_p90": m.get("goals_allowed_p90"),
            }
        )
    for rows in by_uid.values():
        rows.sort(key=lambda item: int(item["year"]))
    return dict(by_uid)


def _aggregate_injuries(
    injuries: Iterable[Any],
    game_date: Any,
) -> dict[int, dict[str, Any]]:
    """Aggregate career & recent injury risk metrics per player."""
    cutoff_12m: date | None = None
    if isinstance(game_date, datetime):
        cutoff_12m = game_date.date() - timedelta(days=365)
    elif isinstance(game_date, date):
        cutoff_12m = game_date - timedelta(days=365)

    buckets: dict[int, dict[str, Any]] = {}
    for rec in injuries:
        uid = getattr(rec, "player_uid", None)
        if uid is None:
            continue
        b = buckets.setdefault(
            uid,
            {
                "total": 0,
                "major": 0,
                "last_12m": 0,
                "in_match": 0,
                "in_training": 0,
                "latest_date": None,
                "latest_desc": "",
            },
        )
        b["total"] += 1
        sev_obj = getattr(rec, "severity", None)
        sev_label = getattr(sev_obj, "label", sev_obj)
        sev_name = getattr(sev_label, "name", str(sev_label or "")).upper()
        if sev_name in ("MODERATE", "MAJOR"):
            b["major"] += 1
        cause_obj = getattr(rec, "cause", None)
        cause_label = getattr(cause_obj, "label", cause_obj)
        cause_name = getattr(cause_label, "name", str(cause_label or "")).upper()
        if cause_name == "IN_MATCH":
            b["in_match"] += 1
        elif cause_name == "IN_TRAINING":
            b["in_training"] += 1

        rec_date = getattr(rec, "date", None)
        if isinstance(rec_date, datetime):
            rec_date = rec_date.date()
        if rec_date is not None and cutoff_12m is not None and rec_date >= cutoff_12m:
            b["last_12m"] += 1

        type_name = str(getattr(rec, "type_name", None) or "").strip()
        sev_pretty = sev_name.title() if sev_name and sev_name != "UNKNOWN" and sev_name != "NONE" else ""
        desc = type_name or sev_pretty
        prev_date = b["latest_date"]
        if rec_date is not None and (
            prev_date is None or rec_date > prev_date or (rec_date == prev_date and type_name and not b["latest_desc"])
        ):
            b["latest_date"] = rec_date
            b["latest_desc"] = desc

    out: dict[int, dict[str, Any]] = {}
    for uid, b in buckets.items():
        total = int(b["total"])
        major = int(b["major"])
        last_12m = int(b["last_12m"])
        if major >= 3 or last_12m >= 3 or total >= 6:
            risk = "High"
        elif major >= 1 or last_12m >= 2 or total >= 3:
            risk = "Moderate"
        else:
            risk = "Low"
        latest_date = b["latest_date"]
        latest_desc = b["latest_desc"]
        if latest_date is not None:
            last_str = f"{latest_date.isoformat()} · {latest_desc}" if latest_desc else latest_date.isoformat()
        else:
            last_str = latest_desc
        out[uid] = {
            "total": total,
            "major": major,
            "last_12m": last_12m,
            "in_match": int(b["in_match"]),
            "in_training": int(b["in_training"]),
            "last_injury": last_str,
            "risk": risk,
        }
    return out


def _aggregate_match_consistency(
    match_stats: Iterable[Any],
    players_by_uid: Mapping[int, Any],
    club_reps: Mapping[int, int],
    club_table_ctx: Mapping[int, dict[str, Any]],
    fixtures: Iterable[Any] = (),
) -> dict[int, dict[str, float | None]]:
    """Compute rating volatility, big-game avg rating, and Home/Away splits from match logs."""
    # Map (date, competition_id, opponent_team_id) -> "home" | "away" for non-neutral fixtures
    side_by_team_opp: dict[tuple[Any, int, int], str] = {}
    side_by_club_opp: dict[tuple[Any, int, int], str] = {}
    for fx in fixtures:
        if getattr(fx, "is_neutral_venue", False):
            continue
        f_date = getattr(fx, "date", None)
        comp_id = getattr(fx, "competition_id", None)
        if f_date is None or comp_id is None:
            continue
        if isinstance(f_date, datetime):
            f_date = f_date.date()
        h_tid = getattr(fx, "home_team_id", None)
        a_tid = getattr(fx, "away_team_id", None)
        if h_tid is not None and a_tid is not None:
            side_by_team_opp[(f_date, int(comp_id), int(a_tid))] = "home"
            side_by_team_opp[(f_date, int(comp_id), int(h_tid))] = "away"
        h_cid = getattr(fx, "home_club_uid", None)
        a_cid = getattr(fx, "away_club_uid", None)
        if h_cid is not None and a_cid is not None:
            side_by_club_opp[(f_date, int(comp_id), int(a_cid))] = "home"
            side_by_club_opp[(f_date, int(comp_id), int(h_cid))] = "away"

    ratings_by_uid: dict[int, list[float]] = defaultdict(list)
    big_ratings_by_uid: dict[int, list[float]] = defaultdict(list)
    home_ratings_by_uid: dict[int, list[float]] = defaultdict(list)
    away_ratings_by_uid: dict[int, list[float]] = defaultdict(list)

    for row in match_stats:
        uid = getattr(row, "player_uid", None)
        if uid is None:
            continue
        rating = getattr(row, "rating", None)
        mins = getattr(row, "minutes", None)
        if rating is None or mins is None or float(mins) <= 0 or float(rating) <= 0:
            continue
        r_val = float(rating)
        ratings_by_uid[uid].append(r_val)

        # Home vs Away venue join via fixtures
        r_date = getattr(row, "date", None)
        if isinstance(r_date, datetime):
            r_date = r_date.date()
        r_comp = getattr(row, "competition_id", None)
        opp_tid = getattr(row, "opponent_team_id", None)
        opp_club_uid = getattr(row, "opponent_club_uid", None)
        venue: str | None = None
        if r_date is not None and r_comp is not None:
            if opp_tid is not None:
                venue = side_by_team_opp.get((r_date, int(r_comp), int(opp_tid)))
            if venue is None and opp_club_uid is not None:
                venue = side_by_club_opp.get((r_date, int(r_comp), int(opp_club_uid)))
        if venue == "home":
            home_ratings_by_uid[uid].append(r_val)
        elif venue == "away":
            away_ratings_by_uid[uid].append(r_val)

        if opp_club_uid is None:
            continue
        opp_rep = club_reps.get(opp_club_uid, 0)
        opp_pos = (club_table_ctx.get(opp_club_uid) or {}).get("pos")
        pl = players_by_uid.get(uid)
        pl_club = _player_effective_club_uid(pl) if pl is not None else None
        pl_rep = club_reps.get(pl_club, 0) if pl_club is not None else 0
        is_big_game = (
            opp_rep >= 6500
            or (opp_pos is not None and opp_pos <= 6)
            or (pl_rep > 0 and opp_rep >= pl_rep)
        )
        if is_big_game:
            big_ratings_by_uid[uid].append(r_val)

    out: dict[int, dict[str, float | None]] = {}
    for uid, ratings in ratings_by_uid.items():
        r_std = round(statistics.pstdev(ratings), 3) if len(ratings) >= MIN_MATCHES_CONSISTENCY else None
        bg = big_ratings_by_uid.get(uid) or []
        bg_avg = round(sum(bg) / len(bg), 2) if len(bg) >= MIN_MATCHES_BIG_GAME else None
        h_vals = home_ratings_by_uid.get(uid) or []
        a_vals = away_ratings_by_uid.get(uid) or []
        h_avg = round(sum(h_vals) / len(h_vals), 2) if len(h_vals) >= MIN_MATCHES_BIG_GAME else None
        a_avg = round(sum(a_vals) / len(a_vals), 2) if len(a_vals) >= MIN_MATCHES_BIG_GAME else None
        ha_diff = round(a_avg - h_avg, 2) if (h_avg is not None and a_avg is not None) else None
        if any(v is not None for v in (r_std, bg_avg, h_avg, a_avg)):
            out[uid] = {
                "rating_std": r_std,
                "big_game_rating": bg_avg,
                "home_rating": h_avg,
                "away_rating": a_avg,
                "home_away_diff": ha_diff,
            }
    return out


def _extract_team_match_possession(team_match_stats: Iterable[Any]) -> dict[int, float]:
    """Average real match possession_percent per team_id when supported by fmsave."""
    by_team: dict[int, list[float]] = defaultdict(list)
    for row in team_match_stats:
        tid = getattr(row, "team_id", None)
        poss = getattr(row, "possession_percent", None)
        if tid is not None and poss is not None and 0 < float(poss) < 100:
            by_team[tid].append(float(poss))
    return {
        tid: round(sum(vals) / len(vals), 1)
        for tid, vals in by_team.items()
        if len(vals) >= 3
    }


def _extract_player_traits(pl: Any) -> str:
    """Return semicolon-joined named player traits (spoiler-free, skips UNKNOWN)."""
    raw_traits = getattr(pl, "traits", None) or ()
    labels: set[str] = set()
    for t in raw_traits:
        lbl = getattr(t, "label", t)
        name = getattr(lbl, "name", str(lbl or ""))
        if name in TRAIT_LABELS:
            labels.add(TRAIT_LABELS[name])
    return ";".join(sorted(labels))


def _extract_contract_clauses(
    contract: Any,
    table_ctx: Mapping[str, Any] | None,
    transfer_value: Any,
) -> dict[str, Any]:
    """Extract release clauses, active table triggers, and bargain discount %."""
    release_clause: int | None = None
    release_clause_type = ""
    relegation_clause: int | None = None
    non_promotion_clause: int | None = None
    club_option_ext = False

    if contract is not None:
        for cl in getattr(contract, "clauses", None) or ():
            kind_obj = getattr(cl, "kind", None)
            kind_label = getattr(kind_obj, "label", kind_obj)
            kind_name = getattr(kind_label, "name", str(kind_label or ""))
            val = getattr(cl, "value", None)
            num_val = int(round(float(val))) if (val is not None and float(val) > 0) else None
            if kind_name in STANDARD_RELEASE_CLAUSE_LABELS and num_val is not None:
                if release_clause is None or num_val < release_clause:
                    release_clause = num_val
                    release_clause_type = STANDARD_RELEASE_CLAUSE_LABELS[kind_name]
            elif kind_name == "RELEGATION_RELEASE" and num_val is not None:
                if relegation_clause is None or num_val < relegation_clause:
                    relegation_clause = num_val
            elif kind_name == "NON_PROMOTION_RELEASE" and num_val is not None:
                if non_promotion_clause is None or num_val < non_promotion_clause:
                    non_promotion_clause = num_val
            elif kind_name == "OPTIONAL_EXTENSION_BY_CLUB":
                club_option_ext = True

    active_trigger = ""
    triggered_fee: int | None = None
    if table_ctx:
        pos = table_ctx.get("pos")
        size = table_ctx.get("size")
        rel_places = table_ctx.get("rel_places")
        prom_places = table_ctx.get("prom_places")
        playoff_places = table_ctx.get("playoff_places") or 0
        if (
            relegation_clause is not None
            and pos is not None
            and size is not None
            and rel_places is not None
            and rel_places > 0
            and pos > (size - rel_places)
        ):
            active_trigger = "Relegation Zone"
            triggered_fee = relegation_clause
        elif (
            non_promotion_clause is not None
            and pos is not None
            and prom_places is not None
            and prom_places > 0
            and pos > (prom_places + playoff_places)
        ):
            active_trigger = "Outside Promotion"
            triggered_fee = non_promotion_clause

    eff_clause: int | None = release_clause
    eff_type = release_clause_type
    if triggered_fee is not None and (eff_clause is None or triggered_fee < eff_clause):
        eff_clause = triggered_fee
        eff_type = "Relegation" if active_trigger == "Relegation Zone" else "Non-Promotion"

    val_num = float(transfer_value) if (transfer_value is not None and float(transfer_value) > 0) else None
    bargain_clause = bool(eff_clause is not None and val_num is not None and eff_clause < val_num)
    clause_discount_pct: float | None = (
        round((1.0 - (float(eff_clause) / val_num)) * 100.0, 1)
        if (eff_clause is not None and val_num is not None)
        else None
    )
    return {
        "release_clause": eff_clause,
        "release_clause_type": eff_type,
        "relegation_clause": relegation_clause,
        "non_promotion_clause": non_promotion_clause,
        "club_option_ext": club_option_ext,
        "clause_active_trigger": active_trigger,
        "bargain_clause": bargain_clause,
        "clause_discount_pct": clause_discount_pct,
    }


def _compute_club_squad_context(
    stats_agg: Mapping[int, Mapping[str, float | None]],
    players_by_uid: Mapping[int, Any],
    clubs_by_uid: Mapping[int, Any],
    nations_by_id: Mapping[int, str],
    resolved_leagues: Mapping[int, tuple[str, str]],
    resolved_team_leagues: Mapping[int, tuple[str, str]],
    club_reps: Mapping[int, int],
    team_match_poss: Mapping[int, float],
) -> tuple[dict[str, dict[str, Any]], dict[str, float]]:
    """Aggregate squad totals, estimated possession %, and robust league avg club reputation."""
    squad_totals: dict[str, dict[str, Any]] = {}
    loaded_leagues, _, _ = _compute_loaded_leagues(
        clubs_by_uid, club_reps, resolved_leagues
    )

    for uid, raw in stats_agg.items():
        pl = players_by_uid.get(uid)
        if pl is None:
            continue
        mins = _raw_num(raw, "minutes")
        if mins is None or mins <= 0:
            continue
        parent_club_uid = pl.club_uid
        team_club_uid = getattr(pl, "team_club_uid", None)
        team_id = getattr(pl, "team_id", None)
        team_slot = getattr(pl, "team_slot", None)
        is_own_reserve = (
            team_club_uid is None
            and parent_club_uid is not None
            and team_slot is not None
            and team_slot > 0
        )
        eff_club_uid = team_club_uid if team_club_uid is not None else parent_club_uid
        if eff_club_uid is None:
            continue
        base_str = str(eff_club_uid)
        club_key = f"{base_str}:t{team_slot}" if is_own_reserve else base_str

        club_obj = clubs_by_uid.get(eff_club_uid)
        club_nation = (
            nations_by_id.get(club_obj.nation_id, "")
            if (club_obj and club_obj.nation_id is not None)
            else ""
        )
        if is_own_reserve:
            league = resolved_team_leagues[team_id][0] if (team_id is not None and team_id in resolved_team_leagues) else ""
        elif team_id is not None and team_id in resolved_team_leagues:
            league = resolved_team_leagues[team_id][0]
        elif eff_club_uid in resolved_leagues:
            league = resolved_leagues[eff_club_uid][0]
        else:
            league = f"{club_nation} (Other)" if club_nation else "Other"

        b = squad_totals.setdefault(
            club_key,
            {
                "league": league,
                "team_id": team_id,
                "players": 0,
                "minutes": 0.0,
                "goals": 0.0,
                "goals_valid": True,
                "npxg": 0.0,
                "npxg_valid": True,
                "xa": 0.0,
                "xa_valid": True,
                "passes_cmp": 0.0,
                "passes_valid": True,
                "est_poss_pct": None,
            },
        )
        b["players"] += 1
        b["minutes"] += mins
        g = _raw_num(raw, "goals")
        if g is None:
            b["goals_valid"] = False
        else:
            b["goals"] += g
        npxg = _raw_num(raw, "non_penalty_expected_goals")
        if npxg is None:
            b["npxg_valid"] = False
        elif b["npxg_valid"]:
            b["npxg"] += npxg
        xa = _raw_num(raw, "expected_assists")
        if xa is None:
            b["xa_valid"] = False
        elif b["xa_valid"]:
            b["xa"] += xa
        pcmp = _raw_num(raw, "passes_completed")
        if pcmp is None:
            b["passes_valid"] = False
        elif b["passes_valid"]:
            b["passes_cmp"] += pcmp

    league_passes_per_match: dict[str, list[float]] = defaultdict(list)
    club_passes_per_match: dict[str, float] = {}
    for club_key, b in squad_totals.items():
        if (
            b["players"] >= MIN_CLUB_SQUAD_PLAYERS
            and b["minutes"] >= MIN_CLUB_SQUAD_MINUTES
            and b["passes_valid"]
            and b["passes_cmp"] > 0
            and b["league"]
        ):
            ppm = float(b["passes_cmp"]) / (float(b["minutes"]) / 990.0)
            club_passes_per_match[club_key] = ppm
            league_passes_per_match[b["league"]].append(ppm)

    league_median_ppm: dict[str, float] = {
        lg: statistics.median(vals)
        for lg, vals in league_passes_per_match.items()
        if len(vals) >= MIN_LEAGUE_CLUBS_FOR_POSS
    }

    for club_key, b in squad_totals.items():
        tid = b.get("team_id")
        if tid is not None and tid in team_match_poss:
            b["est_poss_pct"] = team_match_poss[tid]
        elif club_key in club_passes_per_match and b["league"] in league_median_ppm:
            med = league_median_ppm[b["league"]]
            ppm = club_passes_per_match[club_key]
            if med > 0:
                est = 100.0 * (ppm / (ppm + med))
                b["est_poss_pct"] = round(max(30.0, min(70.0, est)), 1)

    league_avg_rep = {
        lg: float(info["rep"])
        for lg, info in loaded_leagues.items()
    }
    return squad_totals, league_avg_rep


def _live_context(players, clubs, stats, tables, team_tables, consistency, possession):
    """Keep dated facts even for players outside the 450-minute league export."""
    images = Counter(str(p.unique_id) for p in players.values() if getattr(p, "unique_id", None))
    keepers = {}
    league_minutes = defaultdict(int)
    for item in stats:
        player = players.get(item.player_uid)
        if not player or not item.minutes or item.club_uid != _player_effective_club_uid(player):
            continue
        if getattr(player, "team_id", None) is not None and getattr(item, "team_id", None) != player.team_id:
            continue
        kind = getattr(item.kind, "value", item.kind)
        if kind == "league":
            league_minutes[item.player_uid] += item.minutes
        if kind == "overall" and getattr(item, "shots_on_target_faced", None) is not None:
            keeper = _compute_metrics({key: getattr(item, key, None) for key in SUM_COUNT_FIELDS})
            keepers[item.player_uid] = {key: keeper[key] for key in
                ("minutes", "saves_p90", "goals_allowed_p90", "sot_faced_p90", "xg_prev_per_sot")}
    result = {}
    for uid, player in players.items():
        image = str(getattr(player, "unique_id", None))
        if images[image] != 1:
            continue
        club = _player_effective_club_uid(player)
        team = getattr(player, "team_id", None)
        table = team_tables.get(team)
        if table is None and not getattr(player, "team_slot", None):
            table = tables.get(club)
        fields = dict(consistency.get(uid, {}))
        if table and table["played"]:
            fields["club_ppg"] = table["ppg"]
            if uid in league_minutes:
                fields["avail_mins_pct"] = round(min(100, league_minutes[uid] / (90 * table["played"]) * 100), 1)
        if team in possession:
            fields["club_est_poss_pct"] = possession[team]
        if uid in keepers:
            fields["keeper"] = keepers[uid]
        club_image = getattr(clubs.get(club), "unique_id", None)
        if fields and club_image:
            result[image] = dict(fields, club_img_id=str(club_image))
    return result
