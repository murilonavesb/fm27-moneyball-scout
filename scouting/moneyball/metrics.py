"""Season totals turned into per-90 and percentage metrics."""

from __future__ import annotations

import statistics
from collections import defaultdict
from typing import Any, Iterable, Mapping

from .catalog import (
    _QUICK_ME_DEPENDENT_INPUTS, _QUICK_ME_PRIMARY_KEYS, _QUICK_ME_SECONDARY_KEYS, ALL_METRICS_CATALOG,
    MIN_MINUTES_DATASET, PER90_SOURCE_MAP,
)
from .common import _player_groups, _raw_num, _safe_pct


def _season_totals(raw: Mapping[str, float | None]) -> dict[str, Any]:
    mins = _raw_num(raw, "minutes")
    starts = _raw_num(raw, "starts")
    subs = _raw_num(raw, "substitute_appearances")
    goals = _raw_num(raw, "goals")
    assists = _raw_num(raw, "assists")
    rating_sum = _raw_num(raw, "_rating_sum")
    rating_apps = _raw_num(raw, "_rating_apps")
    avg_rating = round(rating_sum / rating_apps, 2) if rating_sum is not None and rating_apps and rating_apps > 0 else None
    return {
        "minutes": int(round(mins)) if mins is not None else None,
        "starts": int(round(starts)) if starts is not None else None,
        "apps": int(round(starts + subs)) if (starts is not None and subs is not None) else None,
        "goals": int(round(goals)) if goals is not None else None,
        "assists": int(round(assists)) if assists is not None else None,
        "avg_rating": avg_rating,
    }


def _compute_metrics(raw: Mapping[str, float | None]) -> dict[str, Any]:
    mins = _raw_num(raw, "minutes")
    nineties = mins / 90.0 if (mins is not None and mins > 0) else 0.0
    m = _season_totals(raw)
    for out_key, src_key in PER90_SOURCE_MAP.items():
        src_val = _raw_num(raw, src_key)
        if mins is None or src_val is None:
            m[out_key] = None
        else:
            m[out_key] = round(src_val / nineties, 3) if nineties > 0 else None

    aerial_att = _raw_num(raw, "aerial_challenges_attempted")
    headers_won = _raw_num(raw, "headers_won")
    if mins is None or aerial_att is None or headers_won is None:
        m["headers_lost_p90"] = None
    else:
        headers_lost = max(0.0, aerial_att - headers_won)
        m["headers_lost_p90"] = round(headers_lost / nineties, 3) if nineties > 0 else None

    saves_held = _raw_num(raw, "saves_held")
    saves_parried = _raw_num(raw, "saves_parried")
    saves_tipped = _raw_num(raw, "saves_tipped")
    saves_total = (
        saves_held + saves_parried + saves_tipped
        if (saves_held is not None and saves_parried is not None and saves_tipped is not None)
        else None
    )
    if mins is None or saves_total is None:
        m["saves_p90"] = None
    else:
        m["saves_p90"] = round(saves_total / nineties, 3) if nineties > 0 else None

    shots = _raw_num(raw, "shots")
    shots_outside_box = _raw_num(raw, "shots_outside_box")
    expected_goals = _raw_num(raw, "expected_goals")
    npxg = _raw_num(raw, "non_penalty_expected_goals")
    xa = _raw_num(raw, "expected_assists")
    goals = _raw_num(raw, "goals")
    assists = _raw_num(raw, "assists")
    pen_taken = _raw_num(raw, "penalties_taken")
    pen_scored = _raw_num(raw, "penalties_scored")
    passes_cmp = _raw_num(raw, "passes_completed")
    prog_passes = _raw_num(raw, "progressive_passes")
    key_passes = _raw_num(raw, "key_passes")
    op_key_passes = _raw_num(raw, "open_play_key_passes")
    crosses_att = _raw_num(raw, "crosses_attempted")
    op_crosses_att = _raw_num(raw, "open_play_crosses_attempted")
    tackles_cmp = _raw_num(raw, "tackles_completed")
    interceptions = _raw_num(raw, "interceptions")
    blocks = _raw_num(raw, "blocks")
    poss_won = _raw_num(raw, "possession_won")
    poss_lost = _raw_num(raw, "possession_lost")
    pressures_att = _raw_num(raw, "pressures_attempted")
    pressures_cmp = _raw_num(raw, "pressures_completed")
    fouls_made = _raw_num(raw, "fouls_made")
    fouls_against = _raw_num(raw, "fouls_against")
    sot_faced = _raw_num(raw, "shots_on_target_faced")
    xg_prev = _raw_num(raw, "expected_goals_prevented")

    m["pass_pct"] = _safe_pct(passes_cmp, _raw_num(raw, "passes_attempted"))
    m["tackle_pct"] = _safe_pct(tackles_cmp, _raw_num(raw, "tackles_attempted"))
    m["headers_won_pct"] = _safe_pct(headers_won, aerial_att)
    m["sot_pct"] = _safe_pct(_raw_num(raw, "shots_on_target"), shots)
    m["conversion_pct"] = _safe_pct(goals, shots)
    if expected_goals is None or shots is None:
        m["xg_per_shot"] = None
    else:
        m["xg_per_shot"] = round(expected_goals / shots, 3) if shots > 0 else None
    if npxg is None or shots is None or pen_taken is None:
        m["npxg_per_shot"] = None
    else:
        np_shots = max(0.0, shots - pen_taken)
        m["npxg_per_shot"] = round(npxg / np_shots, 3) if np_shots > 0 else None
    if shots is None or shots_outside_box is None:
        m["box_shot_pct"] = None
    else:
        m["box_shot_pct"] = _safe_pct(max(0.0, shots - shots_outside_box), shots)

    if mins is None or npxg is None or xa is None:
        m["npxg_xa_p90"] = None
    else:
        m["npxg_xa_p90"] = round((npxg + xa) / nineties, 3) if nineties > 0 else None
    if mins is None or goals is None or pen_scored is None or npxg is None:
        m["npg_minus_npxg_p90"] = None
    else:
        m["npg_minus_npxg_p90"] = round(((goals - pen_scored) - npxg) / nineties, 3) if nineties > 0 else None
    if mins is None or assists is None or xa is None:
        m["a_minus_xa_p90"] = None
    else:
        m["a_minus_xa_p90"] = round((assists - xa) / nineties, 3) if nineties > 0 else None
    if xa is None or key_passes is None:
        m["xa_per_key_pass"] = None
    else:
        m["xa_per_key_pass"] = round(xa / key_passes, 3) if key_passes > 0 else None

    m["op_key_pass_pct"] = _safe_pct(op_key_passes, key_passes)
    m["op_cross_share_pct"] = _safe_pct(op_crosses_att, crosses_att)
    m["prog_pass_pct"] = _safe_pct(prog_passes, passes_cmp)

    m["cross_pct"] = _safe_pct(_raw_num(raw, "crosses_completed"), crosses_att)
    m["op_cross_pct"] = _safe_pct(_raw_num(raw, "open_play_crosses_completed"), op_crosses_att)
    m["penalty_pct"] = _safe_pct(pen_scored, pen_taken)

    if mins is None or poss_won is None or poss_lost is None:
        m["net_poss_p90"] = None
    else:
        m["net_poss_p90"] = round((poss_won - poss_lost) / nineties, 3) if nineties > 0 else None
    m["poss_win_pct"] = _safe_pct(
        poss_won,
        (poss_won + poss_lost) if (poss_won is not None and poss_lost is not None) else None,
    )
    if mins is None or tackles_cmp is None or interceptions is None or blocks is None:
        m["def_actions_p90"] = None
    else:
        m["def_actions_p90"] = round((tackles_cmp + interceptions + blocks) / nineties, 3) if nineties > 0 else None
    m["pressure_pct"] = _safe_pct(pressures_cmp, pressures_att)
    m["clean_tackle_pct"] = _safe_pct(
        tackles_cmp,
        (tackles_cmp + fouls_made) if (tackles_cmp is not None and fouls_made is not None) else None,
    )
    if mins is None or fouls_against is None or fouls_made is None:
        m["net_fouls_p90"] = None
    else:
        m["net_fouls_p90"] = round((fouls_against - fouls_made) / nineties, 3) if nineties > 0 else None

    m["save_pct"] = _safe_pct(saves_total, sot_faced)
    m["gk_catch_pct"] = _safe_pct(saves_held, saves_total)
    if xg_prev is None or sot_faced is None:
        m["xg_prev_per_sot"] = None
    else:
        m["xg_prev_per_sot"] = round(xg_prev / sot_faced, 3) if sot_faced > 0 else None

    starts = _raw_num(raw, "starts")
    subs = _raw_num(raw, "substitute_appearances")
    apps_total = (starts + subs) if (starts is not None and subs is not None) else None
    m["clean_sheet_pct"] = _safe_pct(_raw_num(raw, "clean_sheets"), apps_total)
    m["start_pct"] = _safe_pct(starts, apps_total)
    if mins is None or apps_total is None:
        m["mins_per_app"] = None
    else:
        m["mins_per_app"] = round(mins / apps_total, 1) if apps_total > 0 else None
    return m


# Migrate pre-fix archives, split tables and live checkpoints in memory.
_RATIO_BASES = {
    "shots_p90": ("conversion_pct", "box_shot_pct", "sot_pct", "xg_per_shot", "npxg_per_shot"),
    "key_passes_p90": ("xa_per_key_pass", "op_key_pass_pct"),
    "passes_att_p90": ("pass_pct",), "passes_cmp_p90": ("prog_pass_pct",),
    "penalties_taken_p90": ("penalty_pct",), "crosses_att_p90": ("cross_pct", "op_cross_share_pct"),
    "op_crosses_att_p90": ("op_cross_pct",), "aerial_att_p90": ("headers_won_pct",),
    "pressures_att_p90": ("pressure_pct",), "tackles_att_p90": ("tackle_pct",),
    "saves_p90": ("gk_catch_pct",), "sot_faced_p90": ("xg_prev_per_sot", "save_pct"),
    "apps": ("start_pct", "clean_sheet_pct", "mins_per_app"),
}


def clear_undefined_ratios(row):
    for base, keys in _RATIO_BASES.items():
        if row.get(base) == 0:
            for key in keys:
                if key in row:
                    row[key] = None
    if row.get("shots_p90") == row.get("penalties_taken_p90") and row.get("shots_p90") is not None:
        row["npxg_per_shot"] = None
    if row.get("poss_won_p90") == row.get("poss_lost_p90") == 0:
        row["poss_win_pct"] = None
    if row.get("tackles_cmp_p90") == row.get("fouls_made_p90") == 0:
        row["clean_tackle_pct"] = None
    if row.get("avg_rating") == 0:
        row["avg_rating"] = None
    return row


def _materialize_all_metrics(records: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    rec_list = list(records)
    catalog: list[dict[str, Any]] = []
    for key, label, higher_is_better, category in ALL_METRICS_CATALOG:
        if rec_list and not any(r.get(key) is not None for r in rec_list):
            continue
        catalog.append(
            {
                "key": key,
                "label": label,
                "higher_is_better": higher_is_better,
                "category": category,
            }
        )
    return catalog


def _mask_untracked_quick_me(
    pool_records: Mapping[str, list[dict[str, Any]]],
    squad_records: list[dict[str, Any]] | None = None,
) -> None:
    """Mask untracked Quick-ME metrics to None for non-loaded clubs (AGENTS.md)."""
    all_tracking_keys = _QUICK_ME_PRIMARY_KEYS + _QUICK_ME_SECONDARY_KEYS
    total_records = sum(len(records) for records in pool_records.values())
    club_outfield_by_uid: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    club_all_records: dict[str, list[tuple[dict[str, Any], bool]]] = defaultdict(list)

    def _mask_all_tracking(rec: dict[str, Any]) -> None:
        rec["tracking_reliable"] = False
        for k in all_tracking_keys:
            rec[k] = None
        for dep_k in _QUICK_ME_DEPENDENT_INPUTS:
            rec[dep_k] = None

    def _propagate_dependents(rec: dict[str, Any]) -> None:
        for dep_k, req_inputs in _QUICK_ME_DEPENDENT_INPUTS.items():
            if any((rk in rec and rec[rk] is None) for rk in req_inputs):
                rec[dep_k] = None

    for group, records in pool_records.items():
        is_gk = group == "GK"
        for r in records:
            tier = r.get("league_tier")
            cuid = str(r.get("club_uid") or "")
            if not cuid or tier in ("loaded", "free_agent"):
                continue
            club_all_records[cuid].append((r, is_gk))
            mins = r.get("minutes")
            if not is_gk and mins is not None and float(mins) >= MIN_MINUTES_DATASET:
                uid_s = str(r.get("uid") or "")
                if uid_s and uid_s not in club_outfield_by_uid[cuid]:
                    club_outfield_by_uid[cuid][uid_s] = r

    if squad_records:
        for sr in squad_records:
            tier = sr.get("league_tier")
            cuid = str(sr.get("club_uid") or "")
            if cuid and tier not in ("loaded", "free_agent"):
                pos_str = str(sr.get("positions") or "")
                sr_groups = _player_groups(tuple(tok for tok in pos_str.split(";") if tok)) if pos_str else ()
                club_all_records[cuid].append((sr, sr_groups == ["GK"] or sr_groups == ("GK",)))

    for cuid, rec_entries in club_all_records.items():
        outfield = list(club_outfield_by_uid.get(cuid, {}).values())
        club_untracked = False
        if (total_records >= 50 and len(outfield) >= 1) or len(outfield) >= 4:
            dist_vals = [float(u["distance_p90"]) for u in outfield if u.get("distance_p90") is not None]
            if dist_vals and statistics.median(dist_vals) < 6.5:
                club_untracked = True

        if club_untracked:
            for r, _ in rec_entries:
                _mask_all_tracking(r)
            continue

        masked_keys: set[str] = set()
        if len(outfield) >= 4:
            for k in all_tracking_keys:
                vals = [float(u[k]) for u in outfield if u.get(k) is not None]
                if vals and max(vals) == 0.0:
                    masked_keys.add(k)

        for r, is_gk in rec_entries:
            dist_val = r.get("distance_p90")
            if total_records >= 50 and dist_val is not None:
                dist_f = float(dist_val)
                if (not is_gk and dist_f < 3.0) or (is_gk and dist_f == 0.0):
                    _mask_all_tracking(r)
                    continue
            if masked_keys:
                r["tracking_reliable"] = False
                for k in masked_keys:
                    r[k] = None
            _propagate_dependents(r)
