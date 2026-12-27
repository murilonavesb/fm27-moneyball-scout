"""One record per player, joining the save tables."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any

from .catalog import (
    _SEARCH_FIELDS, MIN_CLUB_SQUAD_MINUTES, MIN_CLUB_SQUAD_PLAYERS, MIN_MINUTES_DATASET,
    MIN_MINUTES_OWN_CLUB, POSITION_GROUPS,
)
from .club import _ability, _chance, _own_reputation_limits
from .common import _player_groups, _raw_num, _safe_pct
from .leagues import (
    _build_other_league_proxy_context, _compute_loaded_leagues, _reserve_team_suffix, _resolve_other_proxy,
)
from .metrics import _compute_metrics, _mask_untracked_quick_me, _season_totals
from .player_stats import (
    _compute_club_squad_context, _extract_contract_clauses, _extract_player_traits, _stats_league,
)
from .projection import _fit_league_translation_model


def _build_player_records(
    snapshot: dict[str, Any],
) -> tuple[
    dict[str, list[dict[str, Any]]],
    list[dict[str, Any]],
    list[list[Any]],
    dict[str, dict[str, Any]],
]:
    pool_records: dict[str, list[dict[str, Any]]] = {group: [] for group in POSITION_GROUPS}
    squad_records: list[dict[str, Any]] = []
    # Quem jogou pouco ou nada vai para um arquivo a parte.
    extra_records: dict[str, list[dict[str, Any]]] = {group: [] for group in POSITION_GROUPS}
    club_fields = ("club_uid", "club_img_id", "club", "league")
    club_catalog: dict[str, dict[str, Any]] = {}
    search_rows: list[list[Any]] = []

    game_date = snapshot.get("game_date")
    if isinstance(game_date, datetime):
        game_date_only: date | None = game_date.date()
    elif isinstance(game_date, date):
        game_date_only = game_date
    else:
        game_date_only = None

    clubs_by_uid = snapshot["clubs_by_uid"]
    club_reps = snapshot["club_reps"]
    nations_by_id = snapshot["nations_by_id"]
    comps_by_id = snapshot.get("comps_by_id") or {}
    resolved_leagues = snapshot["resolved_leagues"]
    resolved_team_leagues = snapshot.get("resolved_team_leagues") or {}
    comp_id_to_league = snapshot.get("comp_id_to_league") or {}
    hist_club_comp = snapshot.get("hist_club_comp") or {}
    hist_comp_rep = snapshot.get("hist_comp_rep") or {}
    club_table_ctx = snapshot.get("club_table_ctx") or {}
    team_table_ctx = snapshot.get("team_table_ctx") or {}
    players_by_uid = snapshot["players_by_uid"]
    stats_agg = snapshot["stats_agg"]
    cont_stats = snapshot.get("cont_stats") or {}
    intl_stats = snapshot.get("intl_stats") or {}
    career_history = snapshot.get("career_history") or {}
    has_injuries_data = bool(snapshot.get("has_injuries_data", False))
    injuries_by_uid = snapshot.get("injuries_by_uid") or {}
    match_consistency = snapshot.get("match_consistency") or {}
    team_match_poss = snapshot.get("team_match_poss") or {}
    managed_uid = snapshot["managed_uid"]
    managed_uid_int = int(managed_uid) if str(managed_uid).isdigit() else None
    managed_nation_id = snapshot.get("managed_nation_id")
    current_start_year = snapshot.get("season_start_year")
    if current_start_year is None and snapshot.get("season_end_year"):
        current_start_year = int(snapshot["season_end_year"]) - 1

    squad_totals, _ = _compute_club_squad_context(
        stats_agg,
        players_by_uid,
        clubs_by_uid,
        nations_by_id,
        resolved_leagues,
        resolved_team_leagues,
        club_reps,
        team_match_poss,
    )
    loaded_leagues, loaded_league_nation, loaded_median_rep = _compute_loaded_leagues(
        clubs_by_uid, club_reps, resolved_leagues, club_table_ctx
    )
    loaded_comp_ids: set[int] = {
        int(cid)
        for cid, lg in comp_id_to_league.items()
        if lg in loaded_leagues
    }
    nat_12plus_min_rep, nat_club_reps = _build_other_league_proxy_context(
        clubs_by_uid, club_reps, loaded_leagues, loaded_league_nation
    )
    other_proxy_cache: dict[tuple[int | None, int], tuple[float | None, str, str | None]] = {}

    stats_year, stats_season = snapshot.get("stats_year") or {}, snapshot.get("stats_season") or {}
    stats_comp = snapshot.get("stats_comp") or {}
    rep_limits = _own_reputation_limits(players_by_uid.values(), managed_uid)
    my_club_rep = float(snapshot.get("managed_rep") or 0)
    for uid in dict.fromkeys((*stats_agg, *players_by_uid)):
        pl = players_by_uid.get(uid)
        if pl is None:
            continue
        raw_stats = stats_agg.get(uid)
        groups = _player_groups(pl.natural_positions or ())
        # O elenco do proprio clube entra com menos minutos.
        own_player = bool(managed_uid) and managed_uid in (str(pl.club_uid), str(getattr(pl, "team_club_uid", None)))
        min_minutes = MIN_MINUTES_OWN_CLUB if own_player else MIN_MINUTES_DATASET
        has_scouting_stats = bool(groups and raw_stats and (raw_stats.get("minutes") or 0) >= min_minutes)
        has_metrics = bool(groups and raw_stats and (raw_stats.get("minutes") or 0) > 0)
        contract = pl.contract
        squad_status = ""
        if contract and contract.squad_status:
            squad_status = str(getattr(contract.squad_status, "label", contract.squad_status))

        parent_club_uid = pl.club_uid
        team_club_uid = getattr(pl, "team_club_uid", None)
        team_id = getattr(pl, "team_id", None)
        team_slot = getattr(pl, "team_slot", None)
        is_own_reserve_team = (
            team_club_uid is None
            and parent_club_uid is not None
            and team_slot is not None
            and team_slot > 0
        )
        effective_club_uid = team_club_uid if team_club_uid is not None else parent_club_uid
        parent_club_uid_str = str(parent_club_uid) if parent_club_uid is not None else ""
        base_club_uid_str = str(effective_club_uid) if effective_club_uid is not None else ""
        club_uid_str = (
            f"{base_club_uid_str}:t{team_slot}" if is_own_reserve_team else base_club_uid_str
        )
        club_obj = clubs_by_uid.get(effective_club_uid) if effective_club_uid is not None else None
        is_managed = bool(managed_uid and managed_uid in (parent_club_uid_str, base_club_uid_str))

        img_id = str(pl.unique_id if pl.unique_id is not None else pl.uid)
        club_img_id = (
            str(
                club_obj.unique_id
                if (club_obj and club_obj.unique_id is not None)
                else base_club_uid_str
            )
            if base_club_uid_str
            else ""
        )
        nation = nations_by_id.get(pl.nation_id, "") if pl.nation_id is not None else ""
        left_foot = int(pl.left_foot) if pl.left_foot is not None else 10
        right_foot = int(pl.right_foot) if pl.right_foot is not None else 10
        foot = (
            "Both"
            if (left_foot >= 15 and right_foot >= 15)
            else ("Left" if left_foot > right_foot else "Right")
        )
        club_nation = (
            nations_by_id.get(club_obj.nation_id, "")
            if (club_obj and club_obj.nation_id is not None)
            else ""
        )

        resolved_reserve_league = ""
        if effective_club_uid is None:
            # Contrato em vigor sem clube no save quer dizer clube nao lido.
            contract_end = contract.end if contract else None
            if isinstance(contract_end, datetime):
                contract_end = contract_end.date()
            under_contract = bool(contract_end and (game_date_only is None or contract_end > game_date_only))
            league, league_id = ("Unknown Club" if under_contract else "Free Agent"), ""
        elif is_own_reserve_team:
            if team_id is not None and team_id in resolved_team_leagues:
                league, league_id = resolved_team_leagues[team_id]
                resolved_reserve_league = league
            else:
                tier_label = "Reserves" if team_slot == 1 else "Youth"
                league = f"{club_nation} ({tier_label})" if club_nation else tier_label
                league_id = ""
        elif team_id is not None and team_id in resolved_team_leagues:
            league, league_id = resolved_team_leagues[team_id]
        elif effective_club_uid in resolved_leagues:
            league, league_id = resolved_leagues[effective_club_uid]
        else:
            league = f"{club_nation} (Other)" if club_nation else "Other"
            league_id = ""

        if team_club_uid is not None:
            club_name = (
                (club_obj.short_name if club_obj else None)
                or (club_obj.name if club_obj else None)
                or getattr(pl, "team_club_name", None)
                or pl.club_short_name
                or pl.club_name
                or "Free Agent"
            )
        else:
            base_club_name = (
                pl.club_short_name
                or pl.club_name
                or (club_obj.short_name if club_obj else None)
                or (club_obj.name if club_obj else None)
                or (league if effective_club_uid is None else "Free Agent")
            )
            if is_own_reserve_team and base_club_name != "Free Agent":
                suffix = _reserve_team_suffix(int(team_slot), resolved_reserve_league, club_nation)
                club_name = f"{base_club_name} {suffix}"
            else:
                club_name = base_club_name

        if effective_club_uid is None or is_own_reserve_team:
            club_rep = 0
        elif effective_club_uid in club_reps:
            club_rep = club_reps[effective_club_uid]
        elif club_obj and club_obj.reputation is not None:
            club_rep = int(club_obj.reputation)
        elif team_club_uid is None:
            club_rep = pl.club_reputation or 0
        else:
            club_rep = 0

        if effective_club_uid is None:
            league_tier = "free_agent"
            league_avg_rep_val: float | None = None
            league_rep_proxy: float | None = None
            league_rep_source = "none"
            inferred_league: str | None = None
        elif is_own_reserve_team:
            if team_id is not None and team_id in resolved_team_leagues and league in loaded_leagues:
                league_tier = "loaded"
                league_avg_rep_val = float(loaded_leagues[league]["rep"])
                league_rep_proxy = league_avg_rep_val
                league_rep_source = "loaded"
                inferred_league = None
            else:
                league_tier = "reserves"
                league_avg_rep_val = None
                league_rep_proxy = None
                league_rep_source = "none"
                inferred_league = None
        elif league in loaded_leagues:
            league_tier = "loaded"
            league_avg_rep_val = float(loaded_leagues[league]["rep"])
            league_rep_proxy = league_avg_rep_val
            league_rep_source = "loaded"
            inferred_league = None
        else:
            league_tier = "other"
            league_avg_rep_val = None
            cache_key = (int(effective_club_uid), int(club_rep))
            cached_proxy = other_proxy_cache.get(cache_key)
            if cached_proxy is None:
                cached_proxy = _resolve_other_proxy(
                    effective_club_uid,
                    club_obj,
                    club_rep,
                    season_start_year=current_start_year,
                    hist_club_comp=hist_club_comp,
                    hist_comp_rep=hist_comp_rep,
                    loaded_comp_ids=loaded_comp_ids,
                    comps_by_id=comps_by_id,
                    nat_12plus_min_rep=nat_12plus_min_rep,
                    nat_club_reps=nat_club_reps,
                )
                other_proxy_cache[cache_key] = cached_proxy
            league_rep_proxy, league_rep_source, inferred_league = cached_proxy

        # Resolve league table context (prefer team_id match, else senior club_uid)
        table_ctx: dict[str, Any] | None = None
        if team_id is not None and team_id in team_table_ctx:
            table_ctx = team_table_ctx[team_id]
        elif not is_own_reserve_team and effective_club_uid is not None and effective_club_uid in club_table_ctx:
            table_ctx = club_table_ctx[effective_club_uid]

        # Clauses + table triggers (check parent club table too when on loan)
        clause_table_ctx = table_ctx
        if pl.on_loan and parent_club_uid is not None and parent_club_uid in club_table_ctx:
            clause_table_ctx = club_table_ctx[parent_club_uid]
        clause_info = _extract_contract_clauses(contract, clause_table_ctx, pl.transfer_value)

        # Registration, traits, tenure, suspensions
        second_nations = ";".join(
            sorted(
                {
                    nations_by_id[nid]
                    for nid in (getattr(pl, "second_nation_ids", None) or ())
                    if nid in nations_by_id and nations_by_id[nid]
                }
            )
        )
        hg_nation_ids = tuple(getattr(pl, "home_grown_nation_ids", None) or ())
        hg_nations = ";".join(
            sorted(
                {
                    nations_by_id[nid]
                    for nid in hg_nation_ids
                    if nid in nations_by_id and nations_by_id[nid]
                }
            )
        )
        hg_club_uids = tuple(getattr(pl, "home_grown_club_uids", None) or ())
        hg_managed_club = bool(managed_uid_int is not None and managed_uid_int in hg_club_uids)
        hg_managed_nation = bool(managed_nation_id is not None and managed_nation_id in hg_nation_ids)
        traits_str = _extract_player_traits(pl)
        join_date = getattr(pl, "club_join_date", None)
        if isinstance(join_date, datetime):
            join_date = join_date.date()
        join_date_str = join_date.isoformat() if isinstance(join_date, date) else ""
        club_tenure_yrs: float | None = (
            round(max(0.0, (game_date_only - join_date).days / 365.25), 2)
            if (game_date_only is not None and isinstance(join_date, date))
            else None
        )
        suspended = bool(getattr(pl, "suspensions", None))

        # Injury data (strictly None if injuries() not loaded, real 0 if loaded with no records)
        if has_injuries_data:
            inj = injuries_by_uid.get(uid)
            injuries_total: int | None = inj["total"] if inj else 0
            injuries_major: int | None = inj["major"] if inj else 0
            injuries_12m: int | None = inj["last_12m"] if inj else 0
            injuries_match: int | None = inj["in_match"] if inj else 0
            injuries_training: int | None = inj["in_training"] if inj else 0
            last_injury = inj["last_injury"] if inj else ""
            injury_risk = inj["risk"] if inj else "Low"
        else:
            injuries_total = None
            injuries_major = None
            injuries_12m = None
            injuries_match = None
            injuries_training = None
            last_injury = ""
            injury_risk = ""

        # Continental & International splits (None if player has 0 mins in that split)
        c_split = cont_stats.get(uid)
        i_split = intl_stats.get(uid)

        # Match consistency (None if < threshold matches or reader unavailable)
        mc = match_consistency.get(uid) or {}

        base_record: dict[str, Any] = {
            "uid": str(uid),
            "img_id": img_id,
            "name": pl.name,
            "age": pl.age,
            "height_cm": pl.height_cm,
            "nation": nation,
            "second_nations": second_nations,
            "hg_nations": hg_nations,
            "hg_managed_club": hg_managed_club,
            "hg_managed_nation": hg_managed_nation,
            "traits": traits_str,
            "left_foot": left_foot,
            "right_foot": right_foot,
            "foot": foot,
            "positions": ";".join(pl.natural_positions or ()),
            "accomplished": ";".join(pl.accomplished_positions or ()),
            "club_uid": club_uid_str,
            "club_img_id": club_img_id,
            "club": club_name,
            "club_rep": club_rep,
            "league": league,
            "league_id": league_id,
            "club_league_pos": table_ctx["pos"] if table_ctx else None,
            "club_league_size": table_ctx["size"] if table_ctx else None,
            "club_ppg": table_ctx["ppg"] if table_ctx else None,
            "club_gd_p90": table_ctx["gd_p90"] if table_ctx else None,
            "league_avg_rep": league_avg_rep_val,
            "league_tier": league_tier,
            "league_rep_proxy": league_rep_proxy,
            "league_rep_source": league_rep_source,
            "inferred_league": inferred_league,
            "tracking_reliable": True,
            "score_within_lg": None,
            "club_join_date": join_date_str,
            "club_tenure_yrs": club_tenure_yrs,
            "suspended": suspended,
            "on_loan": bool(pl.on_loan),
            "loan_parent": pl.loan_parent_club_name or "",
            "value": pl.transfer_value,
            "value_state": str(getattr(pl.transfer_value_state, "value", pl.transfer_value_state or "")),
            "wage": contract.wage if contract else None,
            "contract_end": contract.end.isoformat() if (contract and contract.end) else "",
            "squad_status": squad_status,
            **clause_info,
            "injuries_total": injuries_total,
            "injuries_major": injuries_major,
            "injuries_12m": injuries_12m,
            "injuries_match": injuries_match,
            "injuries_training": injuries_training,
            "last_injury": last_injury,
            "injury_risk": injury_risk,
            # Entram como numero e viram estrelas em _to_stars antes de gravar.
            **_ability(pl),
            "vinda": None if own_player else _chance(
                getattr(getattr(pl, "reputation", None), "current", None), club_rep if pl.club_uid else 0, rep_limits, my_club_rep),
            "rating_std": mc.get("rating_std"),
            "big_game_rating": mc.get("big_game_rating"),
            "home_rating": mc.get("home_rating"),
            "away_rating": mc.get("away_rating"),
            "home_away_diff": mc.get("home_away_diff"),
            "cont_minutes": c_split["minutes"] if c_split else None,
            "cont_avg_rating": c_split["avg_rating"] if c_split else None,
            "cont_npxg_xa_p90": c_split["npxg_xa_p90"] if c_split else None,
            "intl_minutes": i_split["minutes"] if i_split else None,
            "intl_avg_rating": i_split["avg_rating"] if i_split else None,
            # Group-level derived fields initialized to None for consistent CSV/JSON schemas.
            "adj_npxg_xa_p90": None,
            "adj_def_actions_p90": None,
            "age_peer_score": None,
            "strength_adj_score": None,
            "proj_league_score": None,
            "proj_league_delta": None,
            "proj_npxg_xa_p90": None,
            "proj_avg_rating": None,
            "value_efficiency": None,
            "wage_efficiency": None,
            # Legacy key kept for client/test schema compatibility.
            "is_hull": is_managed,
        }
        if raw_stats:
            metrics_out = _compute_metrics(raw_stats) if has_metrics else _season_totals(raw_stats)
            base_record.update(metrics_out)
            base_record["last_season"] = stats_season.get(uid)
            base_record["stats_league"], base_record["stats_league_rep"] = _stats_league(
                stats_comp.get(uid), league, inferred_league, comp_id_to_league, comps_by_id, hist_comp_rep)

            if has_metrics:
                mins_val = _raw_num(raw_stats, "minutes")
                club_played = table_ctx["played"] if table_ctx else 0
                base_record["avail_mins_pct"] = (
                    round(min(100.0, (mins_val / (club_played * 90.0)) * 100.0), 1)
                    if (mins_val is not None and club_played and club_played > 0 and uid not in stats_season)
                    else None
                )

                # Club squad share & PAdj defending
                sq = squad_totals.get(club_uid_str)
                club_gf = table_ctx["gf"] if (table_ctx and table_ctx.get("gf") is not None) else None
                sq_goals = sq["goals"] if (sq and sq["goals_valid"] and sq["players"] >= MIN_CLUB_SQUAD_PLAYERS) else None
                team_goals_den = club_gf if club_gf is not None else sq_goals
                base_record["team_goal_share_pct"] = _safe_pct(_raw_num(raw_stats, "goals"), team_goals_den)
                if sq and sq["players"] >= MIN_CLUB_SQUAD_PLAYERS and sq["minutes"] >= MIN_CLUB_SQUAD_MINUTES:
                    base_record["team_xg_share_pct"] = (
                        _safe_pct(_raw_num(raw_stats, "non_penalty_expected_goals"), sq["npxg"])
                        if sq["npxg_valid"]
                        else None
                    )
                    base_record["team_xa_share_pct"] = (
                        _safe_pct(_raw_num(raw_stats, "expected_assists"), sq["xa"])
                        if sq["xa_valid"]
                        else None
                    )
                else:
                    base_record["team_xg_share_pct"] = None
                    base_record["team_xa_share_pct"] = None

                est_poss = sq.get("est_poss_pct") if sq else None
                base_record["club_est_poss_pct"] = est_poss
                if est_poss is not None and est_poss < 100.0:
                    padj_factor = 50.0 / (100.0 - est_poss)
                    tkl = base_record.get("tackles_cmp_p90")
                    inter = base_record.get("interceptions_p90")
                    d_act = base_record.get("def_actions_p90")
                    base_record["padj_tackles_p90"] = round(float(tkl) * padj_factor, 3) if tkl is not None else None
                    base_record["padj_interceptions_p90"] = (
                        round(float(inter) * padj_factor, 3) if inter is not None else None
                    )
                    base_record["padj_def_actions_p90"] = (
                        round(float(d_act) * padj_factor, 3) if d_act is not None else None
                    )
                else:
                    base_record["padj_tackles_p90"] = None
                    base_record["padj_interceptions_p90"] = None
                    base_record["padj_def_actions_p90"] = None

                # Career history summary & YoY deltas
                prior_seasons = [
                    h for h in (career_history.get(uid) or [])
                    if (h.get("minutes") or 0) >= MIN_MINUTES_DATASET and h["year"] < stats_year.get(uid, 9999)
                ]
                base_record["career_seasons"] = len(prior_seasons) + 1
                prev_season = prior_seasons[-1] if prior_seasons else None
                cur_rat = base_record.get("avg_rating")
                prev_rat = prev_season.get("avg_rating") if prev_season else None
                base_record["yoy_rating_delta"] = (
                    round(float(cur_rat) - float(prev_rat), 2)
                    if (cur_rat is not None and prev_rat is not None and float(cur_rat) > 0 and float(prev_rat) > 0)
                    else None
                )
                cur_gx = base_record.get("npxg_xa_p90")
                prev_gx = prev_season.get("npxg_xa_p90") if prev_season else None
                base_record["yoy_npxg_xa_delta"] = (
                    round(float(cur_gx) - float(prev_gx), 3)
                    if (cur_gx is not None and prev_gx is not None)
                    else None
                )

        if pl.name:
            # Store field names once so searching the full save uses a compact download.
            search_rows.append([base_record.get(field) for field in _SEARCH_FIELDS] + [groups, has_scouting_stats])
        club_catalog.setdefault(club_uid_str, {field: base_record[field] for field in club_fields})

        if not has_scouting_stats:
            if pl.name:
                base_record["minutes"] = base_record.get("minutes") or 0
                for group in groups:
                    extra_records[group].append(dict(base_record))
            continue

        if is_managed:
            squad_records.append(base_record)
        for group in groups:
            pool_records[group].append(dict(base_record))

    for uid, (league, _) in resolved_leagues.items():
        key = str(uid)
        if key in club_catalog:
            continue
        club = clubs_by_uid[uid]
        club_catalog[key] = {
            "club_uid": key,
            "club_img_id": str(club.unique_id) if club.unique_id is not None else key,
            "club": club.short_name or club.name,
            "league": league,
        }

    _mask_untracked_quick_me({g: pool_records[g] + extra_records[g] for g in pool_records}, squad_records)
    snapshot["extra_records"] = extra_records

    managed_league = ""
    if managed_uid_int is not None and managed_uid_int in resolved_leagues:
        cand_lg = resolved_leagues[managed_uid_int][0] or ""
        if cand_lg in loaded_leagues or not loaded_leagues:
            managed_league = cand_lg
    if not managed_league:
        for sr in squad_records:
            lg = sr.get("league") or ""
            if lg and lg in loaded_leagues:
                managed_league = lg
                break
    managed_league_avg_rep = float(loaded_leagues[managed_league]["rep"]) if managed_league in loaded_leagues else None
    league_avg_rep_map = {lg: float(info["rep"]) for lg, info in loaded_leagues.items()}
    current_by_uid: dict[int, dict[str, Any]] = {}
    for recs in pool_records.values():
        for rec in recs:
            uid_s = str(rec.get("uid") or "")
            if uid_s.isdigit():
                current_by_uid.setdefault(int(uid_s), rec)
    for rec in squad_records:
        uid_s = str(rec.get("uid") or "")
        if uid_s.isdigit():
            current_by_uid.setdefault(int(uid_s), rec)

    league_translation = _fit_league_translation_model(
        managed_league=managed_league,
        managed_league_avg_rep=managed_league_avg_rep,
        managed_rep=snapshot.get("managed_rep"),
        career_history=career_history,
        current_by_uid=current_by_uid,
        current_start_year=current_start_year,
        resolved_leagues=resolved_leagues,
        league_avg_rep=league_avg_rep_map,
        players_by_uid=players_by_uid,
        clubs_by_uid=clubs_by_uid,
        club_reps=club_reps,
        loaded_comp_ids=loaded_comp_ids,
        comp_id_to_league=comp_id_to_league,
    )
    snapshot["loaded_leagues"] = loaded_leagues
    snapshot["loaded_median_rep"] = loaded_median_rep
    snapshot["managed_league"] = managed_league
    snapshot["managed_league_avg_rep"] = managed_league_avg_rep
    snapshot["league_translation"] = league_translation

    return pool_records, squad_records, search_rows, club_catalog
