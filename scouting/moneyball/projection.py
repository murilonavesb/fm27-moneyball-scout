"""What a player would produce in another league."""

from __future__ import annotations

import math
from collections import defaultdict
from typing import Any, Iterable, Mapping

from .catalog import (
    DEFAULT_GX_EPS, DEFAULT_GX_PRIOR_DIAG, DEFAULT_GX_PRIOR_W, DEFAULT_HIST_MU_GX, DEFAULT_HIST_MU_RAT,
    DEFAULT_RATING_PRIOR_DIAG, DEFAULT_RATING_PRIOR_W, DEFAULT_SCORE_MODEL, MAX_TRANSLATION_STEP_K,
    MIN_TRANSLATION_MINUTES, MIN_TRANSLATION_REP_GAP, POSITION_FAMILIES, POSITION_GROUPS,
    SHRINKAGE_PRIOR_MINUTES,
)
from .common import _clamp, _player_groups


def _fit_prior_ridge(
    features: Iterable[Iterable[float]],
    targets: Iterable[float],
    prior_w: Iterable[float],
    prior_diag: Iterable[float],
) -> list[float]:
    """Solve (X^T X + diag(prior_diag)) w = X^T y + diag(prior_diag) * prior_w."""
    pw = [float(v) for v in prior_w]
    pd = [float(v) for v in prior_diag]
    d = len(pw)
    feat_list = [list(row) for row in features]
    targ_list = [float(y) for y in targets]
    if not feat_list or not targ_list:
        return pw

    mat = [[0.0] * (d + 1) for _ in range(d)]
    for i in range(d):
        lam = pd[i]
        mat[i][i] = lam
        mat[i][d] = lam * pw[i]

    for row, y in zip(feat_list, targ_list):
        for i in range(d):
            xi = float(row[i])
            mat[i][d] += xi * y
            for j in range(d):
                mat[i][j] += xi * float(row[j])

    for col in range(d):
        pivot_row = max(range(col, d), key=lambda r: abs(mat[r][col]))
        if abs(mat[pivot_row][col]) < 1e-12:
            return pw
        if pivot_row != col:
            mat[col], mat[pivot_row] = mat[pivot_row], mat[col]
        pivot = mat[col][col]
        for j in range(col, d + 1):
            mat[col][j] /= pivot
        for r in range(d):
            if r == col:
                continue
            factor = mat[r][col]
            if factor == 0.0:
                continue
            for j in range(col, d + 1):
                mat[r][j] -= factor * mat[col][j]

    return [mat[i][d] for i in range(d)]


def _fit_league_translation_model(
    *,
    managed_league: str,
    managed_league_avg_rep: float | None,
    managed_rep: int | float | None,
    career_history: Mapping[int, list[dict[str, Any]]],
    current_by_uid: Mapping[int, Mapping[str, Any]],
    current_start_year: int | None,
    resolved_leagues: Mapping[int, tuple[str, str]],
    league_avg_rep: Mapping[str, float],
    players_by_uid: Mapping[int, Any] | None = None,
    clubs_by_uid: Mapping[int, Any] | None = None,
    club_reps: Mapping[int, int] | None = None,
    loaded_comp_ids: set[int] | frozenset[int] | None = None,
    comp_id_to_league: Mapping[int, str] | None = None,
) -> dict[str, Any]:
    """Fit empirical v2 prior-ridge cross-league translation models from loaded seasons."""

    def _get_club_rep(c_uid: int | None) -> float:
        if c_uid is None:
            return 0.0
        if club_reps and c_uid in club_reps and club_reps[c_uid] > 0:
            return float(club_reps[c_uid])
        if clubs_by_uid and c_uid in clubs_by_uid:
            rep_v = getattr(clubs_by_uid[c_uid], "reputation", None)
            if rep_v and float(rep_v) > 0:
                return float(rep_v)
        return 0.0

    def _resolve_uid_pos(uid: int) -> str | None:
        if players_by_uid and uid in players_by_uid:
            groups = _player_groups(getattr(players_by_uid[uid], "natural_positions", None) or ())
            return groups[0] if groups else None
        cur_r = current_by_uid.get(uid)
        if cur_r is not None:
            pos_val = cur_r.get("pos")
            if pos_val in POSITION_FAMILIES:
                return str(pos_val)
            pos_str = str(cur_r.get("positions") or "")
            if pos_str:
                groups = _player_groups(tuple(tok for tok in pos_str.split(";") if tok))
                if groups:
                    return groups[0]
        return None

    uid_seasons: dict[
        int,
        tuple[str, dict[int, tuple[str, float, float, float, float | None, float | None, Any]]],
    ] = {}
    all_rat_vals: list[float] = []
    all_gx_vals: list[float] = []
    pos_rat_vals: dict[str, list[float]] = defaultdict(list)
    pos_lg_rat_vals: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    pos_gx_vals: dict[str, list[float]] = defaultdict(list)
    pos_lg_gx_vals: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))

    comp_map = comp_id_to_league or {}
    all_uids = set(career_history.keys()) | set(current_by_uid.keys())
    for uid in all_uids:
        pos = _resolve_uid_pos(uid)
        if not pos:
            continue
        seasons: dict[int, tuple[str, float, float, float, float | None, float | None, Any]] = {}

        for item in career_history.get(uid, ()):
            yr = item.get("year")
            mins = item.get("minutes")
            c_uid = item.get("club_uid")
            if yr is None or mins is None or float(mins) < MIN_TRANSLATION_MINUTES:
                continue
            tslot = item.get("team_slot", 0)
            if tslot not in (None, 0):
                continue
            comp_ref = item.get("competition_reference")
            lg = ""
            rep: float | None = None
            comp_key: Any = None
            if loaded_comp_ids is not None:
                if comp_ref is None or int(comp_ref) not in loaded_comp_ids:
                    continue
                comp_ref_i = int(comp_ref)
                rep_raw = item.get("competition_rep")
                if rep_raw is None or float(rep_raw) <= 0:
                    continue
                rep = float(rep_raw)
                lg = comp_map.get(comp_ref_i) or str(item.get("competition_name") or "")
                comp_key = comp_ref_i
            else:
                if comp_ref is not None and item.get("competition_rep") is not None:
                    comp_ref_i = int(comp_ref)
                    rep = float(item["competition_rep"])
                    lg = comp_map.get(comp_ref_i) or str(item.get("competition_name") or "")
                    comp_key = comp_ref_i
                elif c_uid is not None:
                    lg_info = resolved_leagues.get(int(c_uid))
                    if lg_info:
                        lg = lg_info[0]
                        rep = league_avg_rep.get(lg)
                        comp_key = lg
            if not lg or rep is None or float(rep) <= 0:
                continue
            cr = _get_club_rep(int(c_uid)) if c_uid is not None else 0.0
            if cr <= 0 and item.get("club_rep") is not None:
                cr = float(item["club_rep"] or 0.0)
            if cr <= 0:
                continue
            rat = item.get("avg_rating")
            rat_f = float(rat) if (rat is not None and float(rat) > 0) else None
            gx = item.get("npxg_xa_p90")
            gx_f = float(gx) if gx is not None else None
            seasons[int(yr)] = (lg, float(rep), float(cr), float(mins), rat_f, gx_f, comp_key)
            if rat_f is not None:
                all_rat_vals.append(rat_f)
                pos_rat_vals[pos].append(rat_f)
                pos_lg_rat_vals[pos][lg].append(rat_f)
            if pos != "GK" and gx_f is not None:
                all_gx_vals.append(gx_f)
                pos_gx_vals[pos].append(gx_f)
                pos_lg_gx_vals[pos][lg].append(gx_f)

        cur = current_by_uid.get(uid)
        if cur is not None and current_start_year is not None:
            cur_mins = cur.get("minutes")
            cur_lg = str(cur.get("league") or "")
            cur_rep = cur.get("league_avg_rep")
            cur_tier = cur.get("league_tier")
            tier_ok = (cur_tier == "loaded") if cur_tier is not None else bool(cur_lg and cur_lg in league_avg_rep)
            cur_cr = float(cur.get("club_rep") or 0.0)
            if (
                tier_ok
                and not cur.get("last_season")  # ja entrou pelo historico
                and cur_mins is not None
                and float(cur_mins) >= MIN_TRANSLATION_MINUTES
                and cur_lg
                and cur_rep is not None
                and float(cur_rep) > 0
                and cur_cr > 0
            ):
                cur_rat = cur.get("avg_rating")
                rat_f = float(cur_rat) if (cur_rat is not None and float(cur_rat) > 0) else None
                cur_gx = cur.get("npxg_xa_p90")
                gx_f = float(cur_gx) if cur_gx is not None else None
                cur_comp_key = next(
                    (cid for cid, lname in comp_map.items() if lname == cur_lg),
                    cur_lg,
                )
                seasons[int(current_start_year)] = (
                    cur_lg,
                    float(cur_rep),
                    cur_cr,
                    float(cur_mins),
                    rat_f,
                    gx_f,
                    cur_comp_key,
                )
                if rat_f is not None:
                    all_rat_vals.append(rat_f)
                    pos_rat_vals[pos].append(rat_f)
                    pos_lg_rat_vals[pos][cur_lg].append(rat_f)
                if pos != "GK" and gx_f is not None:
                    all_gx_vals.append(gx_f)
                    pos_gx_vals[pos].append(gx_f)
                    pos_lg_gx_vals[pos][cur_lg].append(gx_f)

        if len(seasons) >= 2:
            uid_seasons[uid] = (pos, seasons)

    global_mu_rat = (sum(all_rat_vals) / len(all_rat_vals)) if all_rat_vals else DEFAULT_HIST_MU_RAT
    pos_means_rat: dict[str, float] = {}
    lg_pos_means_rat: dict[str, dict[str, float]] = {}
    for p in POSITION_GROUPS:
        vals = pos_rat_vals.get(p) or []
        pos_mu = (sum(vals) / len(vals)) if vals else global_mu_rat
        pos_means_rat[p] = round(pos_mu, 3)
        lg_map_rat: dict[str, float] = {}
        for lg, lvals in (pos_lg_rat_vals.get(p) or {}).items():
            n_l = len(lvals)
            m_l = sum(lvals) / n_l
            lg_map_rat[lg] = round((n_l * m_l + 5.0 * pos_mu) / (n_l + 5.0), 3)
        lg_pos_means_rat[p] = lg_map_rat

    global_mu_gx = (sum(all_gx_vals) / len(all_gx_vals)) if all_gx_vals else DEFAULT_HIST_MU_GX
    pos_means_gx: dict[str, float] = {}
    lg_pos_means_gx: dict[str, dict[str, float]] = {}
    for p in POSITION_GROUPS:
        if p == "GK":
            continue
        vals = pos_gx_vals.get(p) or []
        pos_mu = (sum(vals) / len(vals)) if vals else global_mu_gx
        pos_means_gx[p] = round(pos_mu, 4)
        lg_map_gx: dict[str, float] = {}
        for lg, lvals in (pos_lg_gx_vals.get(p) or {}).items():
            n_l = len(lvals)
            m_l = sum(lvals) / n_l
            lg_map_gx[lg] = round((n_l * m_l + 5.0 * pos_mu) / (n_l + 5.0), 4)
        lg_pos_means_gx[p] = lg_map_gx

    rating_features: list[tuple[float, ...]] = []
    rating_targets: list[float] = []
    gx_features: list[tuple[float, ...]] = []
    gx_targets: list[float] = []
    transfer_count = 0

    for uid, (pos, seasons) in uid_seasons.items():
        ordered_years = sorted(seasons)
        for y1, y2 in zip(ordered_years, ordered_years[1:]):
            if not (1 <= (y2 - y1) <= 2):
                continue
            lg1, rep1, cr1, m1, rat1, gx1, comp1 = seasons[y1]
            lg2, rep2, cr2, _m2, rat2, gx2, comp2 = seasons[y2]
            if lg1 == lg2 or comp1 == comp2 or abs(rep2 - rep1) < MIN_TRANSLATION_REP_GAP:
                continue
            if cr1 <= 0 or cr2 <= 0:
                continue
            transfer_count += 1
            dk = _clamp((rep2 - rep1) / 1000.0, -MAX_TRANSLATION_STEP_K, MAX_TRANSLATION_STEP_K)
            c1 = _clamp((cr1 - rep1) / 1000.0, -2.5, 2.5)
            c2 = _clamp((cr2 - rep2) / 1000.0, -2.5, 2.5)
            wm = m1 / (m1 + SHRINKAGE_PRIOR_MINUTES)

            if rat1 is not None and rat2 is not None and rat1 > 0 and rat2 > 0:
                mu1_r = lg_pos_means_rat.get(pos, {}).get(lg1, pos_means_rat.get(pos, DEFAULT_HIST_MU_RAT))
                mu2_r = lg_pos_means_rat.get(pos, {}).get(lg2, pos_means_rat.get(pos, DEFAULT_HIST_MU_RAT))
                rating_features.append((1.0, (rat1 - mu1_r) * wm, dk, c1, c2))
                rating_targets.append(rat2 - mu2_r)

            if pos != "GK" and gx1 is not None and gx2 is not None and gx1 > 0 and gx2 > 0:
                mu1_g = lg_pos_means_gx.get(pos, {}).get(lg1, pos_means_gx.get(pos, DEFAULT_HIST_MU_GX))
                mu2_g = lg_pos_means_gx.get(pos, {}).get(lg2, pos_means_gx.get(pos, DEFAULT_HIST_MU_GX))
                lx1 = math.log((gx1 + DEFAULT_GX_EPS) / (mu1_g + DEFAULT_GX_EPS))
                lx2 = math.log((gx2 + DEFAULT_GX_EPS) / (mu2_g + DEFAULT_GX_EPS))
                gx_features.append((1.0, lx1 * wm, dk, c1, c2))
                gx_targets.append(lx2)

    w_rat = _fit_prior_ridge(rating_features, rating_targets, DEFAULT_RATING_PRIOR_W, DEFAULT_RATING_PRIOR_DIAG)
    w_gx = _fit_prior_ridge(gx_features, gx_targets, DEFAULT_GX_PRIOR_W, DEFAULT_GX_PRIOR_DIAG)

    target_rep: float | None = None
    if managed_league_avg_rep is not None and float(managed_league_avg_rep) > 0:
        target_rep = float(managed_league_avg_rep)
    elif managed_rep is not None and float(managed_rep) > 0:
        target_rep = float(managed_rep)

    score_model = {
        "b0": float(DEFAULT_SCORE_MODEL["b0"]),
        "b_s": float(DEFAULT_SCORE_MODEL["b_s"]),
        "dk_by_fam": dict(DEFAULT_SCORE_MODEL["dk_by_fam"]),
        "b_c1": float(DEFAULT_SCORE_MODEL["b_c1"]),
        "b_c2": float(DEFAULT_SCORE_MODEL["b_c2"]),
        "mins_prior": float(DEFAULT_SCORE_MODEL["mins_prior"]),
    }

    return {
        "model_version": 2,
        "target_league": managed_league or "",
        "target_rep": round(target_rep, 1) if target_rep is not None else None,
        "sample_transfers": transfer_count,
        "rating_transfers": len(rating_features),
        "output_transfers": len(gx_features),
        "score_model": score_model,
        "rating_model": {
            "b0": round(_clamp(w_rat[0], -0.05, 0.05), 4),
            "b_s": round(_clamp(w_rat[1], 0.20, 0.75), 4),
            "b_dk": round(_clamp(w_rat[2], -0.15, 0.0), 4),
            "b_c1": round(_clamp(w_rat[3], -0.05, 0.05), 4),
            "b_c2": round(_clamp(w_rat[4], 0.0, 0.12), 4),
            "mins_prior": SHRINKAGE_PRIOR_MINUTES,
            "pos_means": pos_means_rat,
            "lg_pos_means": lg_pos_means_rat,
        },
        "gx_model": {
            "eps": DEFAULT_GX_EPS,
            "b0": round(_clamp(w_gx[0], -0.08, 0.08), 4),
            "b_s": round(_clamp(w_gx[1], 0.25, 0.85), 4),
            "b_dk": round(_clamp(w_gx[2], -0.25, 0.0), 4),
            "b_c1": round(_clamp(w_gx[3], -0.15, 0.05), 4),
            "b_c2": round(_clamp(w_gx[4], 0.0, 0.20), 4),
            "mins_prior": SHRINKAGE_PRIOR_MINUTES,
            "pos_means": pos_means_gx,
            "lg_pos_means": lg_pos_means_gx,
        },
    }


def _translation_anchors(records, baseline):
    # Position score_overall (mu, sd) anchors for universal z2 translation
    anchor_rows = [
        r for r in records
        if r.get("league_tier") == "loaded"
        and int(r.get("minutes") or 0) >= MIN_TRANSLATION_MINUTES
        and r.get("score_overall") is not None
    ]
    if len(anchor_rows) < 10:
        anchor_rows = [r for r in baseline if r.get("score_overall") is not None]
    if anchor_rows:
        pool_scores = [float(r["score_overall"]) for r in anchor_rows]
        mu_pool = sum(pool_scores) / len(pool_scores)
        var_pool = sum((s - mu_pool) ** 2 for s in pool_scores) / len(pool_scores)
        sd_pool = max(1.0, math.sqrt(var_pool))
    else:
        mu_pool, sd_pool = 50.0, 12.0

    by_lg_scores: dict[str, list[float]] = defaultdict(list)
    for r in anchor_rows:
        if r.get("league_tier") == "loaded" and r.get("league"):
            by_lg_scores[str(r["league"])].append(float(r["score_overall"]))
    other_scores = [
        float(r["score_overall"])
        for r in records
        if r.get("league_tier") == "other"
        and int(r.get("minutes") or 0) >= MIN_TRANSLATION_MINUTES
        and r.get("score_overall") is not None
    ]

    lg_anchors: dict[str, tuple[float, float]] = {}
    for lg_name, scs in by_lg_scores.items():
        n_l = len(scs)
        if n_l >= 3:
            mean_l = sum(scs) / n_l
            var_l = sum((s - mean_l) ** 2 for s in scs) / n_l
            mu_l = (n_l * mean_l + 5.0 * mu_pool) / (n_l + 5.0)
            sd_l = max(1.0, math.sqrt((n_l * var_l + 5.0 * (sd_pool ** 2)) / (n_l + 5.0)))
            lg_anchors[lg_name] = (mu_l, sd_l)

    if len(other_scores) >= 3:
        n_o = len(other_scores)
        mean_o = sum(other_scores) / n_o
        var_o = sum((s - mean_o) ** 2 for s in other_scores) / n_o
        mu_oth = (n_o * mean_o + 10.0 * mu_pool) / (n_o + 10.0)
        sd_oth = max(1.0, math.sqrt((n_o * var_o + 10.0 * (sd_pool ** 2)) / (n_o + 10.0)))
        other_anchor = (mu_oth, sd_oth)
    else:
        other_anchor = (mu_pool, sd_pool)

    return {
        "pool": (mu_pool, sd_pool),
        "by_league": lg_anchors,
        "other": other_anchor,
    }


def _project_record_to_league(
    r: dict[str, Any],
    league_translation: Mapping[str, Any] | None,
    *,
    pos_group: str | None = None,
    score_anchors: Mapping[str, Any] | None = None,
    target_club_rep: int | float | None = None,
) -> None:
    """Populate v2 proj_league_* fields projecting player output to target league."""
    if not league_translation:
        r["proj_league_score"] = None
        r["proj_league_delta"] = None
        r["proj_npxg_xa_p90"] = None
        r["proj_avg_rating"] = None
        return

    target_rep = league_translation.get("target_rep")
    target_league = str(league_translation.get("target_league") or "")
    origin_rep = (
        r.get("league_avg_rep")
        if r.get("league_avg_rep") is not None
        else r.get("league_rep_proxy")
    )

    if target_rep is None or float(target_rep) <= 0 or origin_rep is None or float(origin_rep) <= 0:
        r["proj_league_score"] = None
        r["proj_league_delta"] = None
        r["proj_npxg_xa_p90"] = None
        r["proj_avg_rating"] = None
        return

    tier = r.get("league_tier")
    is_loaded = (tier == "loaded") or (tier is None and r.get("league_avg_rep") is not None)
    # Numeros da temporada passada feitos em outra liga: a origem e aquela liga, nao a de hoje.
    league = r.get("league")
    if r.get("stats_league_rep"):
        league, origin_rep = r.get("stats_league"), r["stats_league_rep"]
        is_loaded = league in ((score_anchors or {}).get("by_league") or {})
        tier = "loaded" if is_loaded else "other"

    if is_loaded and target_league and league == target_league:
        sc = r.get("score_overall")
        gx = r.get("npxg_xa_p90")
        rat = r.get("avg_rating")
        r["proj_league_score"] = round(float(sc), 1) if sc is not None else None
        r["proj_league_delta"] = 0.0 if sc is not None else None
        r["proj_npxg_xa_p90"] = round(float(gx), 3) if gx is not None else None
        r["proj_avg_rating"] = round(float(rat), 2) if rat is not None else None
        return

    pos = pos_group
    if not pos:
        pos_str = str(r.get("positions") or "")
        if pos_str:
            groups = _player_groups(tuple(tok for tok in pos_str.split(";") if tok))
            if groups:
                pos = groups[0]
    if not pos or pos not in POSITION_FAMILIES:
        pos = "CM"
    fam = POSITION_FAMILIES[pos]

    mins_raw = r.get("minutes")
    mins = float(mins_raw) if mins_raw is not None else 900.0
    dk = _clamp((float(target_rep) - float(origin_rep)) / 1000.0, -MAX_TRANSLATION_STEP_K, MAX_TRANSLATION_STEP_K)
    c_rep = r.get("club_rep")
    c1 = (
        _clamp((float(c_rep) - float(origin_rep)) / 1000.0, -2.5, 2.5)
        if (c_rep is not None and float(c_rep) > 0)
        else 0.0
    )
    t_club_rep = target_club_rep if target_club_rep is not None else league_translation.get("target_club_rep")
    c2 = (
        _clamp((float(t_club_rep) - float(target_rep)) / 1000.0, -2.5, 2.5)
        if (t_club_rep is not None and float(t_club_rep) > 0)
        else 0.0
    )

    score_model = league_translation.get("score_model") or DEFAULT_SCORE_MODEL
    mins_prior_s = float(score_model.get("mins_prior") or SHRINKAGE_PRIOR_MINUTES)
    wm_s = (mins / (mins + mins_prior_s)) if mins > 0 else 0.0
    sc = r.get("score_overall")
    if sc is not None:
        anchors = score_anchors or {}
        mu_pool, sd_pool = anchors.get("pool", (50.0, 12.0))
        by_lg = anchors.get("by_league") or {}
        if is_loaded:
            mu1, sd1 = by_lg.get(str(league or ""), (mu_pool, sd_pool))
        elif tier == "other":
            mu1, sd1 = anchors.get("other", (mu_pool, sd_pool))
        else:
            mu1, sd1 = (mu_pool, sd_pool)
        mu2, sd2 = by_lg.get(target_league, (mu_pool, sd_pool))
        z1 = (float(sc) - float(mu1)) / max(float(sd1), 1.0)
        b0_s = float(score_model.get("b0", DEFAULT_SCORE_MODEL["b0"]))
        bs_s = float(score_model.get("b_s", DEFAULT_SCORE_MODEL["b_s"]))
        dk_map = score_model.get("dk_by_fam") or DEFAULT_SCORE_MODEL["dk_by_fam"]
        bdk_s = float(dk_map.get(fam, -0.03))
        bc1_s = float(score_model.get("b_c1", DEFAULT_SCORE_MODEL["b_c1"]))
        bc2_s = float(score_model.get("b_c2", DEFAULT_SCORE_MODEL["b_c2"]))
        z2_hat = b0_s + bs_s * z1 * wm_s + bdk_s * dk + bc1_s * c1 + bc2_s * c2
        proj_sc = _clamp(float(mu2) + max(float(sd2), 1.0) * z2_hat, 0.0, 100.0)
        r["proj_league_score"] = round(proj_sc, 1)
        r["proj_league_delta"] = round(r["proj_league_score"] - float(sc), 1)
    else:
        r["proj_league_score"] = None
        r["proj_league_delta"] = None

    rat = r.get("avg_rating")
    if rat is not None:
        rm = league_translation.get("rating_model") or {}
        rm_pos_means = rm.get("pos_means") or {}
        rm_lg_means = (rm.get("lg_pos_means") or {}).get(pos) or {}
        pos_mu_r = float(rm_pos_means.get(pos, DEFAULT_HIST_MU_RAT))
        mu1_r = float(rm_lg_means.get(str(league or ""), pos_mu_r)) if is_loaded else pos_mu_r
        mu2_r = float(rm_lg_means.get(target_league, pos_mu_r))
        mins_prior_r = float(rm.get("mins_prior") or SHRINKAGE_PRIOR_MINUTES)
        wm_r = (mins / (mins + mins_prior_r)) if mins > 0 else 0.0
        b0_r = float(rm.get("b0", DEFAULT_RATING_PRIOR_W[0]))
        bs_r = float(rm.get("b_s", DEFAULT_RATING_PRIOR_W[1]))
        bdk_r = float(rm.get("b_dk", DEFAULT_RATING_PRIOR_W[2]))
        bc1_r = float(rm.get("b_c1", DEFAULT_RATING_PRIOR_W[3]))
        bc2_r = float(rm.get("b_c2", DEFAULT_RATING_PRIOR_W[4]))
        pred_r = mu2_r + b0_r + bs_r * (float(rat) - mu1_r) * wm_r + bdk_r * dk + bc1_r * c1 + bc2_r * c2
        r["proj_avg_rating"] = round(_clamp(pred_r, 5.0, 9.5), 2)
    else:
        r["proj_avg_rating"] = None

    gx = r.get("npxg_xa_p90")
    if gx is None:
        r["proj_npxg_xa_p90"] = None
    elif float(gx) == 0.0:
        r["proj_npxg_xa_p90"] = 0.0
    elif pos == "GK":
        r["proj_npxg_xa_p90"] = round(float(gx), 3)
    else:
        gm = league_translation.get("gx_model") or {}
        eps = float(gm.get("eps") or DEFAULT_GX_EPS)
        gm_pos_means = gm.get("pos_means") or {}
        gm_lg_means = (gm.get("lg_pos_means") or {}).get(pos) or {}
        pos_mu_g = float(gm_pos_means.get(pos, DEFAULT_HIST_MU_GX))
        mu1_g = float(gm_lg_means.get(str(league or ""), pos_mu_g)) if is_loaded else pos_mu_g
        mu2_g = float(gm_lg_means.get(target_league, pos_mu_g))
        mins_prior_g = float(gm.get("mins_prior") or SHRINKAGE_PRIOR_MINUTES)
        wm_g = (mins / (mins + mins_prior_g)) if mins > 0 else 0.0
        b0_g = float(gm.get("b0", DEFAULT_GX_PRIOR_W[0]))
        bs_g = float(gm.get("b_s", DEFAULT_GX_PRIOR_W[1]))
        bdk_g = float(gm.get("b_dk", DEFAULT_GX_PRIOR_W[2]))
        bc1_g = float(gm.get("b_c1", DEFAULT_GX_PRIOR_W[3]))
        bc2_g = float(gm.get("b_c2", DEFAULT_GX_PRIOR_W[4]))
        lx1 = math.log((float(gx) + eps) / (mu1_g + eps))
        lx2 = b0_g + bs_g * lx1 * wm_g + bdk_g * dk + bc1_g * c1 + bc2_g * c2
        proj_gx = (mu2_g + eps) * math.exp(_clamp(lx2, -3.0, 3.0)) - eps
        r["proj_npxg_xa_p90"] = round(max(0.0, proj_gx), 3)
