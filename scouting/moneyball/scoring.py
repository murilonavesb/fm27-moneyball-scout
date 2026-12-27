"""Role scores and percentiles."""

from __future__ import annotations

import math
import statistics
from collections import defaultdict
from typing import Any, Mapping

from .catalog import (
    ALL_METRICS_DIRECTION, MIN_AGE_PEERS, MIN_MINUTES_BASELINE, MIN_MINUTES_DATASET, MIN_MINUTES_OWN_CLUB,
    MIN_VALUE_REGRESSION_PEERS, POSITION_METRICS, ROLE_PROFILES, SHRINKAGE_PRIOR_MINUTES,
)
from .common import _clamp, _percentile_score
from .projection import _project_record_to_league, _translation_anchors


def _fit_ridge_ols(
    features: list[tuple[float, ...]],
    targets: list[float],
    ridge: float = 1e-4,
) -> tuple[float, list[float]] | None:
    """Fit small multi-feature ridge linear regression y = intercept + dot(w, x)."""
    n = len(features)
    if n < MIN_VALUE_REGRESSION_PEERS or not features:
        return None
    d = len(features[0])
    # Center features & targets for numerical stability
    x_means = [sum(row[j] for row in features) / n for j in range(d)]
    y_mean = sum(targets) / n

    # Build normal equations (X^T X + ridge * I) w = X^T y
    mat = [[0.0] * (d + 1) for _ in range(d)]
    for row, y in zip(features, targets):
        dy = y - y_mean
        dx = [row[j] - x_means[j] for j in range(d)]
        for i in range(d):
            mat[i][d] += dx[i] * dy
            for j in range(d):
                mat[i][j] += dx[i] * dx[j]
    if mat[0][0] <= 1e-9:
        return None
    for i in range(d):
        mat[i][i] += ridge

    # Gaussian elimination with partial pivoting
    for col in range(d):
        pivot_row = max(range(col, d), key=lambda r: abs(mat[r][col]))
        if abs(mat[pivot_row][col]) < 1e-12:
            return None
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

    weights = [mat[i][d] for i in range(d)]
    intercept = y_mean - sum(weights[j] * x_means[j] for j in range(d))
    return intercept, weights


def adjusted_rate(raw, prior, minutes):
    if raw is None or prior is None or not minutes or minutes <= 0:
        return None
    return round((raw * minutes + prior * SHRINKAGE_PRIOR_MINUTES) / (minutes + SHRINKAGE_PRIOR_MINUTES), 3)


def _within_league_scores(records, metric_defs):
    # Within-league role-score percentiles for loaded leagues
    loaded_by_lg: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in records:
        if r.get("league_tier") == "loaded" and r.get("league"):
            loaded_by_lg[str(r["league"])].append(r)
    for lg_recs in loaded_by_lg.values():
        lg_900 = [x for x in lg_recs if int(x.get("minutes") or 0) >= MIN_MINUTES_BASELINE]
        lg_450 = [x for x in lg_recs if int(x.get("minutes") or 0) >= MIN_MINUTES_DATASET]
        lg_base = lg_900 if len(lg_900) >= 15 else lg_450
        if len(lg_base) < 5:
            continue
        lg_sorted_dist = {
            key: sorted(float(x[key]) for x in lg_base if x.get(key) is not None)
            for key, _, _ in metric_defs
        }
        for r in lg_recs:
            lg_pcts = [
                _percentile_score(lg_sorted_dist[key], float(r[key]), higher)
                for key, _, higher in metric_defs
                if r.get(key) is not None and lg_sorted_dist[key]
            ]
            r["score_within_lg"] = round(sum(lg_pcts) / len(lg_pcts), 1) if lg_pcts else None


def _age_peer_scores(records):
    # Age-peer score: percentile of score_overall within similar-age peers in this position
    age_scores: list[tuple[int, float]] = [
        (int(r["age"]), float(r["score_overall"]))
        for r in records
        if r.get("age") is not None and r.get("score_overall") is not None
        and (r.get("minutes") is None or r["minutes"] >= (MIN_MINUTES_OWN_CLUB if r.get("is_hull") else MIN_MINUTES_DATASET))
    ]
    age_bucket_cache: dict[int, list[float]] = {}

    for r in records:
        sc, age = r.get("score_overall"), r.get("age")
        if sc is not None and age is not None:
            age_int = int(age)
            bucket_key = 21 if age_int <= 21 else age_int
            if bucket_key not in age_bucket_cache:
                if age_int <= 21:
                    peers = sorted(s for a, s in age_scores if a <= 21)
                else:
                    peers = sorted(s for a, s in age_scores if abs(a - age_int) <= 1)
                age_bucket_cache[bucket_key] = peers
            peers = age_bucket_cache[bucket_key]
            r["age_peer_score"] = (
                _percentile_score(peers, float(sc), True) if len(peers) >= MIN_AGE_PEERS else None
            )
        else:
            r["age_peer_score"] = None


def _strength_score(r, sc, eff_rep, anchor_rep):
    if sc is not None and eff_rep is not None and float(eff_rep) > 0 and anchor_rep is not None:
        ppg = r.get("club_ppg")
        ppg_adj = 0.0
        if ppg is not None:
            ppg_f = float(ppg)
            if ppg_f < 1.35:
                ppg_adj = min(4.0, (1.35 - ppg_f) * 4.0)
            elif ppg_f > 2.1:
                ppg_adj = max(-3.0, (2.1 - ppg_f) * 3.0)
        c_rep_val = r.get("club_rep")
        c_rel = (
            _clamp((float(c_rep_val) - float(eff_rep)) / 1000.0, -2.5, 2.5)
            if (c_rep_val is not None and float(c_rep_val) > 0)
            else 0.0
        )
        lg_adj = _clamp(((float(eff_rep) - anchor_rep) / 1000.0) * 3.5, -10.0, 10.0)
        club_adj = _clamp(1.5 * c_rel + ppg_adj, -3.0, 4.0)
        return round(_clamp(float(sc) + lg_adj + club_adj, 0.0, 100.0), 1)
    else:
        return None


def _score_groups(
    pool_records: dict[str, list[dict[str, Any]]],
    squad_records: list[dict[str, Any]] | None = None,
    *,
    league_translation: Mapping[str, Any] | None = None,
    loaded_median_rep: float | None = None,
    target_club_rep: int | float | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Compute per-group percentiles, role scores, Bayesian shrinkage, age-peer, strength & value scores."""
    baselines: dict[str, list[dict[str, Any]]] = {}
    squad_updates: dict[str, dict[str, Any]] = {}

    for group, records in pool_records.items():
        baseline = [r for r in records if int(r.get("minutes") or 0) >= MIN_MINUTES_BASELINE]
        if len(baseline) < 20:
            baseline = [r for r in records if (r.get("minutes") or 0) >= MIN_MINUTES_OWN_CLUB] or records
        loaded_baseline = [r for r in baseline if r.get("league_tier") == "loaded"]
        if len(loaded_baseline) >= 20:
            baseline = loaded_baseline
        baselines[group] = baseline

        metric_defs = POSITION_METRICS[group]
        default_keys = {key for key, _, _ in metric_defs}
        extra_role_keys: list[str] = sorted(
            {
                k
                for role_keys in ROLE_PROFILES[group].values()
                for k in role_keys
                if k not in default_keys
            }
        )

        # Baseline priors for Bayesian shrinkage (computed before extra role percentiles so adj_* can be scored!)
        prior_means: dict[str, float | None] = {}
        for src_key in ("npxg_xa_p90", "def_actions_p90"):
            vals = [float(r[src_key]) for r in baseline if r.get(src_key) is not None]
            prior_means[src_key] = (sum(vals) / len(vals)) if vals else None

        for r in records:
            mins_val = r.get("minutes")
            for dst_key, src_key in (("adj_npxg_xa_p90", "npxg_xa_p90"), ("adj_def_actions_p90", "def_actions_p90")):
                raw_v = r.get(src_key)
                prior = prior_means.get(src_key)
                r[dst_key] = adjusted_rate(raw_v, prior, mins_val)

        sorted_dist: dict[str, list[float]] = {
            key: sorted(float(r[key]) for r in baseline if r.get(key) is not None)
            for key, _, _ in metric_defs
        }
        extra_dist: dict[str, list[float]] = {
            key: sorted(float(r[key]) for r in baseline if r.get(key) is not None)
            for key in extra_role_keys
        }

        for r in records:
            pcts: dict[str, int | None] = {}
            for key, _, higher in metric_defs:
                val = r.get(key)
                if val is None or not sorted_dist[key]:
                    pct: int | None = None
                    r[f"pct_{key}"] = None
                else:
                    pct = _percentile_score(sorted_dist[key], float(val), higher)
                    r[f"pct_{key}"] = pct
                pcts[key] = pct

            role_pcts: dict[str, int | None] = dict(pcts)
            for key in extra_role_keys:
                val = r.get(key)
                dist = extra_dist[key]
                if val is None or not dist:
                    role_pcts[key] = None
                else:
                    higher = ALL_METRICS_DIRECTION.get(key, True)
                    role_pcts[key] = _percentile_score(dist, float(val), higher)

            for role_name, role_keys in ROLE_PROFILES[group].items():
                slug = role_name.lower().replace(" ", "_").replace("-", "_")
                avail = [role_pcts[k] for k in role_keys if role_pcts.get(k) is not None]
                r[f"score_{slug}"] = round(sum(avail) / len(avail), 1) if avail else None
            avail_all = [p for p in pcts.values() if p is not None]
            r["score_overall"] = round(sum(avail_all) / len(avail_all), 1) if avail_all else None
            r["score_within_lg"] = None

        _within_league_scores(records, metric_defs)

        group_anchors = _translation_anchors(records, baseline)

        # Median reputation for strength-adjusted score and regression defaults
        rep_vals = [
            float(r.get("league_avg_rep") if r.get("league_avg_rep") is not None else r.get("league_rep_proxy"))
            for r in baseline
            if (r.get("league_avg_rep") is not None and float(r.get("league_avg_rep")) > 0)
            or (r.get("league_rep_proxy") is not None and float(r.get("league_rep_proxy")) > 0)
        ]
        if not rep_vals:
            rep_vals = [
                float(r.get("club_rep"))
                for r in baseline
                if r.get("league_tier") is None and (r.get("club_rep") or 0) > 0
            ]
        median_rep: float | None = statistics.median(rep_vals) if rep_vals else None
        anchor_rep: float | None = (
            float(loaded_median_rep)
            if (loaded_median_rep is not None and float(loaded_median_rep) > 0)
            else median_rep
        )
        age_vals = [float(r["age"]) for r in baseline if r.get("age") is not None]
        mean_age = (sum(age_vals) / len(age_vals)) if age_vals else 24.0

        _age_peer_scores(records)

        # Multi-factor Market Inefficiency: OLS residual of score_overall vs (log10(cost), age, league_rep)
        val_feats: list[tuple[float, ...]] = []
        val_targets: list[float] = []
        wage_feats: list[tuple[float, ...]] = []
        wage_targets: list[float] = []
        default_rep = anchor_rep if anchor_rep is not None else 5500.0
        for r in baseline:
            sc = r.get("score_overall")
            if sc is None:
                continue
            r_age = float(r["age"]) if r.get("age") is not None else mean_age
            r_rep_raw = (
                r.get("league_avg_rep")
                if r.get("league_avg_rep") is not None
                else (r.get("league_rep_proxy") if r.get("league_rep_proxy") is not None else default_rep)
            )
            r_rep_scaled = float(r_rep_raw) / 1000.0
            val = r.get("value")
            if val is not None and float(val) > 0:
                val_feats.append((math.log10(max(float(val), 50_000.0)), r_age, r_rep_scaled))
                val_targets.append(float(sc))
            wage = r.get("wage")
            if wage is not None and float(wage) > 0:
                wage_feats.append((math.log10(max(float(wage), 500.0)), r_age, r_rep_scaled))
                wage_targets.append(float(sc))

        val_model = _fit_ridge_ols(val_feats, val_targets)
        wage_model = _fit_ridge_ols(wage_feats, wage_targets)

        for r in records:
            sc = r.get("score_overall")
            age = r.get("age")
            # Re-anchored strength-adjusted score (league tier/proxy + club relative strength + PPG)
            eff_rep = (
                r.get("league_avg_rep")
                if r.get("league_avg_rep") is not None
                else r.get("league_rep_proxy")
            )
            r["strength_adj_score"] = _strength_score(r, sc, eff_rep, anchor_rep)

            r_age = float(age) if age is not None else mean_age
            r_rep_scaled = float(eff_rep if (eff_rep is not None and float(eff_rep) > 0) else default_rep) / 1000.0

            val = r.get("value")
            if sc is not None and val is not None and float(val) > 0 and val_model is not None:
                v_int, v_w = val_model
                expected = v_int + v_w[0] * math.log10(max(float(val), 50_000.0)) + v_w[1] * r_age + v_w[2] * r_rep_scaled
                r["value_efficiency"] = round(float(sc) - expected, 1)
            else:
                r["value_efficiency"] = None

            wage = r.get("wage")
            if sc is not None and wage is not None and float(wage) > 0 and wage_model is not None:
                w_int, w_w = wage_model
                expected_w = w_int + w_w[0] * math.log10(max(float(wage), 500.0)) + w_w[1] * r_age + w_w[2] * r_rep_scaled
                r["wage_efficiency"] = round(float(sc) - expected_w, 1)
            else:
                r["wage_efficiency"] = None

            _project_record_to_league(
                r,
                league_translation,
                pos_group=group,
                score_anchors=group_anchors,
                target_club_rep=target_club_rep,
            )

            uid_key = str(r.get("uid") or "")
            if uid_key and uid_key not in squad_updates:
                squad_updates[uid_key] = {
                    "adj_npxg_xa_p90": r.get("adj_npxg_xa_p90"),
                    "adj_def_actions_p90": r.get("adj_def_actions_p90"),
                    "age_peer_score": r.get("age_peer_score"),
                    "score_within_lg": r.get("score_within_lg"),
                    "strength_adj_score": r.get("strength_adj_score"),
                    "proj_league_score": r.get("proj_league_score"),
                    "proj_league_delta": r.get("proj_league_delta"),
                    "proj_npxg_xa_p90": r.get("proj_npxg_xa_p90"),
                    "proj_avg_rating": r.get("proj_avg_rating"),
                    "value_efficiency": r.get("value_efficiency"),
                    "wage_efficiency": r.get("wage_efficiency"),
                }

        records.sort(
            key=lambda r: (
                r["score_overall"] is not None,
                float(r["score_overall"]) if r["score_overall"] is not None else -1.0,
            ),
            reverse=True,
        )

    if squad_records:
        for sr in squad_records:
            upd = squad_updates.get(str(sr.get("uid") or ""))
            if upd:
                sr.update(upd)
    return baselines
