"""Everything read from one save, in one pass."""

from __future__ import annotations

from collections import Counter
from datetime import timedelta
from pathlib import Path
from typing import Any

import fmsave

from .club import _fit_ruler, _own_bans, _own_deals, _own_finances, _own_tactics
from .common import (
    _CUP_COMP_RE, _is_women_club, _optional_table, _side_job, season_end_year_for, season_key_for_date,
)
from .growth import _own_growth, _rating_rows, _scores_by_rival, _world_reading
from .leagues import (
    _build_comp_rules_map, _calendar_nations, _club_reputation_map, _compute_hist_comp_context,
    _current_schedule, _extract_league_table_context, _is_short_state_table, _resolve_leagues_from_tables,
)
from .player_stats import (
    _aggregate_career_history, _aggregate_injuries, _aggregate_league_stats, _aggregate_match_consistency,
    _aggregate_split_stats, _extract_team_match_possession, _last_season_stats, _live_context,
    _recover_league_pressures,
)
from .training import _own_training


def _calendar_tables(career_save: Any) -> tuple[list[Any], list[Any], list[Any], dict[int, float]]:
    """Regras, tabelas, jogos e posse de bola: nao dependem dos jogadores."""
    rules = _optional_table(career_save, "competition_rules") or []
    tables, fixtures = list(career_save.league_tables()), list(career_save.fixtures())
    possession: dict[int, float] = {}
    try:
        if callable(getattr(career_save, "team_match_stats", None)):
            possession = _extract_team_match_possession(career_save.team_match_stats())
    except Exception:
        possession = {}
    return rules, tables, fixtures, possession


def _load_save_snapshot(
    save_path: Path,
    comp_names: dict[int, str],
    nation_names: dict[int, str],
    *, include_splits: bool = False,
) -> dict[str, Any]:
    with fmsave.open(save_path, competition_names=comp_names or None) as career_save:
        info = career_save.info
        game_date = info.game_date
        game_date_str = game_date.isoformat() if game_date else ""
        season_key = season_key_for_date(game_date)
        season_end_year = season_end_year_for(game_date, season_key)
        season_start_year = season_end_year - 1

        managed_list = list(career_save.managed_clubs())
        managed = managed_list[0] if managed_list else None
        managed_uid = str(managed.club_uid) if managed else ""
        managed_name = managed.club_name if managed else "Unknown Club"
        managed_short = managed.club_short_name if managed else managed_name

        clubs_in_order = list(career_save.clubs())
        # Duas partes independentes do save sao lidas ao lado, enquanto esta le os jogadores.
        calendar_job = _side_job(lambda: _calendar_tables(career_save))
        staff_job = _side_job(lambda: [s for s in career_save.staff() if str(s.club_uid) == managed_uid])
        all_players = {pl.uid: pl for pl in career_save.players()}
        match_job = _side_job(lambda: _optional_table(career_save, "player_match_stats"))
        season_stats = list(career_save.player_season_stats())
        comp_rules, league_tables, fixtures_list, team_match_poss = calendar_job()
        clubs_by_uid = {c.uid: c for c in clubs_in_order}
        calendar_nations = _calendar_nations(fixtures_list, clubs_by_uid)
        club_reps = _club_reputation_map(save_path, info, clubs_in_order)
        managed_club_obj = clubs_by_uid.get(managed.club_uid) if managed else None
        managed_nation_id = managed_club_obj.nation_id if managed_club_obj else None
        season_key = season_key_for_date(game_date, managed_nation_id in calendar_nations)
        managed_rep = club_reps.get(managed.club_uid, 0) if managed else 0
        managed_club_img_id = (
            str(
                managed_club_obj.unique_id
                if (managed_club_obj and managed_club_obj.unique_id is not None)
                else managed_uid
            )
            if managed_uid
            else ""
        )

        nations_by_id = {
            n.nation_id: nation_names.get(n.database_id, "")
            for n in career_save.nations()
        }
        comps_by_id = {c.id: c for c in career_save.competitions()}
        rules_by_cid = _build_comp_rules_map(comp_rules)

        table_club_leagues, table_team_leagues = _resolve_leagues_from_tables(
            league_tables, clubs_by_uid, comps_by_id, rules_by_cid=rules_by_cid
        )
        scheduled_club_leagues, scheduled_team_leagues = _current_schedule(
            fixtures_list, clubs_by_uid, comps_by_id, season_start_year,
            game_date.year if game_date else season_start_year, calendar_nations,
        )
        resolved_leagues = {**scheduled_club_leagues, **table_club_leagues}
        resolved_team_leagues = {**scheduled_team_leagues, **table_team_leagues}

        resolved_name_ids = set(resolved_leagues.values())
        resolved_by_db_id: dict[str, str] = {}
        resolved_names_no_db: set[str] = set()
        for lg_name, lid_str in resolved_name_ids:
            if not lg_name:
                continue
            if lid_str:
                resolved_by_db_id.setdefault(lid_str, lg_name)
            else:
                resolved_names_no_db.add(lg_name)

        comp_id_to_league: dict[int, str] = {}
        for cid, comp in comps_by_id.items():
            db_id = getattr(comp, "database_id", None)
            if db_id is not None and str(db_id) in resolved_by_db_id:
                comp_id_to_league[int(cid)] = resolved_by_db_id[str(db_id)]
            elif getattr(comp, "name", None) in resolved_names_no_db:
                comp_id_to_league[int(cid)] = str(comp.name)
        for table in league_tables:
            if (
                table.competition_id is not None
                and table.competition_name
                and not _CUP_COMP_RE.search(table.competition_name)
                and not _is_short_state_table(table, rules_by_cid)
            ):
                comp = comps_by_id.get(table.competition_id)
                lid_str = str(comp.database_id) if (comp and comp.database_id is not None) else ""
                if (table.competition_name, lid_str) in resolved_name_ids:
                    comp_id_to_league.setdefault(int(table.competition_id), table.competition_name)

        club_table_ctx, team_table_ctx = _extract_league_table_context(
            league_tables, clubs_by_uid, comp_rules
        )

        women_tables, women_teams = _extract_league_table_context(
            league_tables, clubs_by_uid, comp_rules, women=True
        )
        players_by_uid: dict[int, Any] = {}
        for pl in all_players.values():
            team_club_uid = getattr(pl, "team_club_uid", None)
            if _is_women_club(clubs_by_uid.get(pl.club_uid)) or (
                team_club_uid is not None and _is_women_club(clubs_by_uid.get(team_club_uid))
            ):
                continue
            players_by_uid[pl.uid] = pl

        own_tactics = _own_tactics(career_save, managed_uid)
        own_tactics["regua"] = _fit_ruler(players_by_uid.values(), managed_uid, managed_rep)
        own_tactics["negociando"] = _own_deals(career_save, managed_uid, all_players)
        own_club = clubs_by_uid.get(int(managed_uid)) if str(managed_uid).isdigit() else None
        own_finances = _own_finances(career_save, managed_uid)
        own_tactics["treino"] = _own_training(career_save, own_club, game_date, staff_job) if own_club and game_date else {}
        try:
            own_bans = _own_bans(all_players.values(), own_club, fixtures_list, comps_by_id, game_date) if own_club and game_date else {}
        except Exception:
            own_bans = {}
        history_fn = getattr(career_save, "player_season_history", None)
        if callable(history_fn):
            try:
                season_history = list(history_fn())
            except Exception:
                season_history = []
        else:
            season_history = []
        recovered_pressures = _recover_league_pressures(career_save, info)
        stats_agg = _aggregate_league_stats(
            season_stats,
            season_history,
            players_by_uid,
            clubs_by_uid,
            season_start_year,
            recovered_pressures,
        )
        stats_comp: dict[int, tuple[int, int]] = {}
        last_season = _last_season_stats(stats_agg, season_history, players_by_uid, clubs_by_uid, season_start_year, calendar_nations, stats_comp)
        stats_year = {uid: year for uid, (year, _, _) in last_season.items()}
        stats_season = {uid: name for uid, (_, name, _) in last_season.items()}
        stats_agg.update({uid: raw for uid, (_, _, raw) in last_season.items()})
        cont_stats = _aggregate_split_stats(season_stats, clubs_by_uid, "continental")
        intl_stats = _aggregate_split_stats(season_stats, clubs_by_uid, "international")
        hist_club_comp, hist_comp_rep = _compute_hist_comp_context(
            season_history, clubs_by_uid, comps_by_id, club_reps
        )
        career_history = _aggregate_career_history(
            season_history,
            clubs_by_uid,
            season_start_year,
            comps_by_id=comps_by_id,
            hist_comp_rep=hist_comp_rep,
            calendar_nations=calendar_nations,
            finished={uid for uid, year in stats_year.items() if year == season_start_year},
        )

        injuries_fn = getattr(career_save, "injuries", None)
        has_injuries_data = False
        training_injuries: dict[str, Any] = {"lista": []}
        own_major: dict[str, str] = {}
        injuries_by_uid: dict[int, dict[str, Any]] = {}
        if callable(injuries_fn):
            try:
                injuries_rows = list(injuries_fn())
                has_injuries_data = True
                injuries_by_uid = _aggregate_injuries(injuries_rows, game_date)
                causes = Counter()
                for row in injuries_rows:
                    cause = getattr(getattr(getattr(row, "cause", None), "label", None), "name", None)
                    causes[cause] += 1
                    who = all_players.get(row.player_uid)
                    if who is not None and row.date and str(who.club_uid) == managed_uid:
                        training_injuries["lista"].append({
                            "uid": str(row.player_uid), "nome": row.player_name, "data": row.date.isoformat(),
                            "treino": cause == "IN_TRAINING", "grau": getattr(row.severity, "raw", None)})
                known = causes["IN_TRAINING"] + causes["IN_MATCH"]
                training_injuries["mundo"] = round(causes["IN_TRAINING"] / known, 2) if known else None
                for row in injuries_rows:
                    row_date = getattr(row, "date", None)
                    if str(getattr(row, "club_uid", "")) == managed_uid and row_date and str(getattr(row.kind, "value", row.kind)) == "history" and getattr(row.severity, "raw", None) == 3:
                        own_major[str(row.player_uid)] = max(own_major.get(str(row.player_uid), ""), row_date.isoformat())
            except Exception:
                has_injuries_data = False
                injuries_by_uid = {}

        match_consistency: dict[int, dict[str, float | None]] = {}
        match_rows = match_job()
        if match_rows is not None:
            try:
                match_consistency = _aggregate_match_consistency(
                    match_rows, all_players, club_reps, club_table_ctx | women_tables, fixtures_list
                )
            except Exception:
                match_consistency = {}
        match_rows = match_rows or []

        if own_tactics.get("treino"):
            own_tactics["treino"]["lesoes"] = training_injuries
        own_growth: dict[str, dict[str, Any]] = {}
        try:
            own_growth = _own_growth(all_players.values(), managed_uid, match_rows, clubs_by_uid, career_history,
                                     game_date - timedelta(days=365), fixtures_list, season_stats)
        except Exception:
            own_growth = {}
        world: dict[str, list[Any]] = {}
        rating_rows: dict[str, list[Any]] = {}
        try:
            world = _world_reading(all_players.values(), season_stats)
            since = game_date - timedelta(days=365)
            rating_rows = _rating_rows(match_rows, _scores_by_rival(fixtures_list, since), since)
        except Exception:
            pass  # sem isso o painel usa a ultima medicao guardada

    return {
        "game_date": game_date,
        "game_date_str": game_date_str,
        "season_key": season_key,
        "season_end_year": season_end_year,
        "season_start_year": season_start_year,
        "managed_uid": managed_uid,
        "managed_name": managed_name,
        "managed_short": managed_short,
        "managed_nation_id": managed_nation_id,
        "managed_rep": managed_rep,
        "managed_club_img_id": managed_club_img_id,
        "manager_name": managed.manager_name if managed else "",
        "clubs_by_uid": clubs_by_uid,
        "club_reps": club_reps,
        "nations_by_id": nations_by_id,
        "comps_by_id": comps_by_id,
        "resolved_leagues": resolved_leagues,
        "resolved_team_leagues": resolved_team_leagues,
        "comp_id_to_league": comp_id_to_league,
        "hist_club_comp": hist_club_comp,
        "hist_comp_rep": hist_comp_rep,
        "club_table_ctx": club_table_ctx,
        "team_table_ctx": team_table_ctx,
        "players_by_uid": players_by_uid,
        "stats_agg": stats_agg,
        "stats_year": stats_year,
        "stats_season": stats_season,
        "stats_comp": stats_comp,
        "cont_stats": cont_stats,
        "intl_stats": intl_stats,
        "career_history": career_history,
        "has_injuries_data": has_injuries_data,
        "injuries_by_uid": injuries_by_uid,
        "split_sources": (clubs_by_uid, all_players, season_stats) if include_splits else None,
        "live_context": _live_context(all_players, clubs_by_uid, season_stats, club_table_ctx | women_tables,
                                      team_table_ctx | women_teams, match_consistency, team_match_poss),
        "match_consistency": match_consistency,
        "team_match_poss": team_match_poss,
        "own_tactics": own_tactics,
        "own_growth": own_growth,
        "own_finances": own_finances,
        "world": world,
        "rating_rows": rating_rows,
        "own_bans": own_bans,
        "career_name": getattr(info, "save_name", "") or "",
        "own_major": own_major,
    }
