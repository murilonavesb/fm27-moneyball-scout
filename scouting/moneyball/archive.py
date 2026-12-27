"""The JSON and CSV files the dashboard reads."""

from __future__ import annotations

import csv
import json
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping

from .catalog import (
    _CAREER_HISTORY_FIELDS, _SEARCH_ATTRS, _SEARCH_FIELDS, MIN_MINUTES_BASELINE, POSITION_METRICS,
    ROLE_PROFILES,
)
from .club import _ability, _fit_profile, _next_move, _replacements, _Ruler, _to_stars
from .common import _player_groups, _side_job, _write_json_atomic, _write_text_atomic
from .growth import _save_growth, _update_rules
from .metrics import _materialize_all_metrics, _season_totals
from .paths import SEASONS_DIR
from .records import _build_player_records
from .scoring import _score_groups

ARCHIVE_FACTS = ("injuries_total injuries_match injuries_training clause_discount_pct "
                 "home_rating away_rating big_game_rating rating_std cont_minutes cont_avg_rating "
                 "intl_minutes intl_avg_rating cont_npxg_xa_p90 home_away_diff career_seasons "
                 "avail_mins_pct yoy_rating_delta yoy_npxg_xa_delta").split()
LIVE_METADATA = ("value_state tracking_reliable inferred_league league_rep_source club_league_size uid club_uid club_img_id height_cm second_nations foot traits accomplished hg_nations "
            "club_rep league_avg_rep league_rep_proxy league_tier value wage contract contract_end on_loan "
            "loan_parent squad_status injury_risk injuries_12m injuries_major last_injury suspended "
            "release_clause release_clause_type relegation_clause non_promotion_clause club_option_ext "
            "bargain_clause clause_active_trigger hg_managed_nation hg_managed_club club_league_pos "
            "club_ppg club_join_date club_tenure_yrs club_est_poss_pct").split()+ARCHIVE_FACTS
# The FM tab uses current statistics. Keep a compact projection next to each
# archive so startup does not parse the full season tables. The complete JSON
# remains authoritative for season browsing, scoring and progression.
_PROFILE_FIELDS = tuple(dict.fromkeys(["img_id", "name", "league", *LIVE_METADATA,
                                        "sot_faced_p90", "goals_allowed_p90", "xg_prev_per_sot", "gk_catch_pct"]))


def _profile_version(source: Path) -> list[Any]:
    stat = source.stat()
    return [stat.st_ino, stat.st_mtime_ns, stat.st_size, list(_PROFILE_FIELDS)]


def _write_profiles(source: Path, records: list[dict[str, Any]], version: list[Any]) -> None:
    # Keep only fields actually present. An omitted property must not
    # overwrite an existing search-index value with a synthetic null.
    try:
        fields = [key for key in _PROFILE_FIELDS if records and key in records[0]]
        values = [[row[k] for k in fields] for row in records]
        missing = set(_PROFILE_FIELDS).difference(fields)
        if any(not missing.isdisjoint(row) for row in records):
            return
        _write_json_atomic(source.with_suffix(".profiles"), [version, fields, values])
    except (KeyError, OSError, ValueError):
        # Inconsistent legacy rows or a read-only archive can skip this cache.
        return


def live_profiles(source: Path) -> list[dict[str, Any]]:
    version = _profile_version(source)
    try:
        saved, fields, values = json.loads(source.with_suffix(".profiles").read_bytes())
        if saved == version and (fields == values == [] or
                                 {"name", "uid", "img_id"}.issubset(fields) and set(fields).issubset(_PROFILE_FIELDS)):
            return [dict(zip(fields, row, strict=True)) for row in values]
    except (OSError, ValueError, TypeError):
        pass
    records = json.loads(source.read_bytes())["players"]
    _write_profiles(source, records, version)
    return records


def _columnar(records: list[dict[str, Any]]) -> dict[str, Any]:
    """Nomes das colunas uma vez so, sem as colunas vazias."""
    fields = list(dict.fromkeys(k for r in records for k, v in r.items() if v is not None and v != ""))
    return {"fields": fields, "rows": [[r.get(k) for k in fields] for r in records]}


def _attribute_table(uids: Iterable[str], players: Mapping[int, Any]) -> dict[str, Any]:
    """Atributos visiveis (1 a 20) de cada jogador, em uma letra por atributo: A = 1, T = 20, - = sem dado."""
    names = _SEARCH_ATTRS
    by_uid = {}
    for uid in dict.fromkeys(uids):
        attrs = getattr(players.get(int(uid)) if str(uid).isdigit() else None, "attributes", None)
        if attrs is None:
            continue
        values = (getattr(attrs, n, None) for n in names)
        by_uid[uid] = "".join(chr(64 + v) if isinstance(v, int) and 1 <= v <= 20 else "-" for v in values)
    return {"fields": list(names), "by_uid": by_uid}


def _write_scored_groups(
    pool_records: dict[str, list[dict[str, Any]]],
    baselines: Mapping[str, list[dict[str, Any]]],
    all_metrics: list[dict[str, Any]],
    season_key: str,
    csv_dir: Path,
    data_dir: Path,
) -> dict[str, dict[str, int]]:
    def write(group: str, records: list[dict[str, Any]]) -> dict[str, int]:
        metric_defs = POSITION_METRICS[group]
        baseline = baselines.get(group, records)
        csv_path = csv_dir / f"{group}.csv"
        if records:
            with csv_path.open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(records[0].keys()))
                writer.writeheader()
                writer.writerows(records)

        payload = {
            "position": group,
            "season": season_key,
            "baseline_minutes": MIN_MINUTES_BASELINE,
            "metrics": [
                {"key": key, "label": label, "higher_is_better": higher}
                for key, label, higher in metric_defs
            ],
            "all_metrics": all_metrics,
            "roles": {
                role_name.lower().replace(" ", "_").replace("-", "_"): {
                    "label": role_name,
                    "metrics": role_keys,
                }
                for role_name, role_keys in ROLE_PROFILES[group].items()
            },
            "players": records,
        }
        source = data_dir / f"{group}.json"
        _write_json_atomic(source, payload)
        _write_profiles(source, records, _profile_version(source))
        return {
            "total_450": len(records),
            "baseline_900": len(baseline),
            "hull_count": sum(1 for r in records if r["is_hull"]),
        }

    # Os arquivos de cada posicao nao dependem uns dos outros: grava quatro de cada vez.
    summary: dict[str, dict[str, int]] = {}
    groups = list(pool_records.items())
    for k in range(0, len(groups), 4):
        jobs = [(g, _side_job(lambda g=g, recs=recs: write(g, recs))) for g, recs in groups[k:k + 4]]
        summary.update({g: job() for g, job in jobs})
    return summary


def _score_and_write_groups(
    pool_records: dict[str, list[dict[str, Any]]],
    all_metrics: list[dict[str, Any]],
    season_key: str,
    csv_dir: Path,
    data_dir: Path,
) -> dict[str, dict[str, int]]:
    baselines = _score_groups(pool_records)
    return _write_scored_groups(pool_records, baselines, all_metrics, season_key, csv_dir, data_dir)


def write_archive(save_path, save_stat, snapshot, season_dir, app_dir):
    """Render one complete archive. Publication is the caller's responsibility."""
    season_key = snapshot["season_key"]
    csv_dir = season_dir / "csv"
    data_dir = season_dir / "data"
    csv_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)
    app_dir.mkdir(parents=True, exist_ok=True)

    pool_records, squad_records, search_rows, club_catalog = _build_player_records(snapshot)
    # Quem jogou pouco e avaliado pela mesma regua, sem fazer parte dela.
    extra_records = snapshot.get("extra_records") or {}
    managed_league = next((r["league"] for r in squad_records if r.get("league_tier") == "loaded"), "")
    stars = _to_stars([*pool_records.values(), *extra_records.values(), squad_records],
                      managed_league, snapshot["managed_uid"])
    played = {g: [r for r in recs if r["minutes"] > 0] for g, recs in extra_records.items()}
    extra_ids = {id(r) for recs in played.values() for r in recs}
    merged = {g: recs + played.get(g, []) for g, recs in pool_records.items()}
    baselines = _score_groups(
        merged,
        squad_records,
        league_translation=snapshot.get("league_translation"),
        loaded_median_rep=snapshot.get("loaded_median_rep"),
        target_club_rep=snapshot.get("managed_rep"),
    )
    pool_records = {g: [r for r in recs if id(r) not in extra_ids] for g, recs in merged.items()}
    def write_extra() -> None:
        for group in pool_records:
            _write_json_atomic(data_dir / f"{group}.extra.json", {
                "com_jogo": _columnar(played.get(group, [])),
                "sem_jogo": _columnar([r for r in extra_records.get(group, []) if not r["minutes"]]),
            })
            _write_json_atomic(data_dir / f"{group}.attrs.json", _attribute_table(
                (r["uid"] for r in (*pool_records[group], *extra_records.get(group, []))), snapshot["players_by_uid"]))
    extra_job = _side_job(write_extra)
    all_metrics = _materialize_all_metrics(
        [r for recs in pool_records.values() for r in recs] + squad_records
    )
    summary = _write_scored_groups(pool_records, baselines, all_metrics, season_key, csv_dir, data_dir)
    extra_job()

    # Compact columnar per-player prior-season history for scouting/squad players (Day-1 progression)
    active_uids = {
        int(r["uid"])
        for recs in (*pool_records.values(), squad_records)
        for r in recs
        if str(r.get("uid", "")).isdigit()
    }
    raw_career = snapshot.get("career_history") or {}
    compact_career_rows: dict[str, list[list[Any]]] = {}
    for uid in active_uids:
        rows = raw_career.get(uid)
        if not rows:
            continue
        packed = [
            [item.get(field) for field in _CAREER_HISTORY_FIELDS]
            for item in rows
            if (item.get("minutes") or 0) >= 90
        ]
        if packed:
            compact_career_rows[str(uid)] = packed
    career_filename = "career_history.json"
    career_payload = {"fields": list(_CAREER_HISTORY_FIELDS), "by_uid": compact_career_rows}
    _write_json_atomic(data_dir / career_filename, career_payload)
    _write_json_atomic(app_dir / career_filename, career_payload)

    # Resumo do elenco para a pagina "Meu elenco".
    own_rows = [
        {"grupo": group, **{k: rec.get(k) for k in (
            "uid", "name", "age", "positions", "minutes", "starts", "avg_rating", "goals", "assists",
            "score_overall", "proj_league_score", "last_season", "wage", "contract_end", "injury_risk", "nivel", "potencial")}}
        for group, recs in pool_records.items() for rec in recs if rec.get("is_hull")
    ]
    notas: dict[str, dict[str, Any]] = defaultdict(dict)
    for row in own_rows:
        notas[str(row["uid"])][row["grupo"]] = row["score_overall"]
    elenco = []
    emprestados = []
    # Contratos assinados que ainda vao comecar: quem chega, quem sai e quem ja acertou com outro clube.
    mudam = {str(uid): m for uid, pl in snapshot["players_by_uid"].items() if (m := _next_move(pl, snapshot["game_date_str"]))}
    chegando = []
    for uid, m in mudam.items():
        if str(m.club_uid) != snapshot["managed_uid"]:
            continue
        pl = snapshot["players_by_uid"][int(uid)]
        chegando.append({"uid": uid, "nome": pl.name, "chega": m.start.isoformat(), "clube": pl.club_name, "idade": pl.age,
                         "natural": list(pl.natural_positions or ()), "tambem": list(pl.accomplished_positions or ()), "base": False,
                         "inicio": m.start.isoformat(), "fim": m.end.isoformat() if m.end else None, "salario": m.wage, "notas": {},
                         **{k: stars(v) for k, v in _ability(pl).items()}, **_fit_profile(pl),
                         "last_season": snapshot["stats_season"].get(int(uid)),
                         **_season_totals(snapshot["stats_agg"].get(int(uid)) or {})})
    chegando.sort(key=lambda e: (e["chega"], e["nome"]))
    for uid, pl in snapshot["players_by_uid"].items():
        # Quem eu emprestei continua com contrato meu, mas nao joga por mim: fica fora do elenco.
        if pl.on_loan and str(getattr(pl, "loan_parent_club_uid", None)) == snapshot["managed_uid"]:
            volta = getattr(pl, "loan_end", None)
            emprestados.append({"uid": str(uid), "nome": pl.name, "natural": list(pl.natural_positions or ()),
                                "clube": getattr(pl, "club_name", None), "volta": volta.isoformat() if volta else None,
                                "salario": pl.contract.wage if pl.contract else None})
            continue
        if snapshot["managed_uid"] not in (str(pl.club_uid), str(getattr(pl, "team_club_uid", None))):
            continue
        chegou = getattr(pl, "club_join_date", None)
        elenco.append({"uid": str(uid), "nome": pl.name, "chegou": chegou.isoformat() if chegou else None, "idade": pl.age, "natural": list(pl.natural_positions or ()),
                       "tambem": list(pl.accomplished_positions or ()), "base": bool(getattr(pl, "team_slot", 0)),
                       "inicio": pl.contract.start.isoformat() if pl.contract and pl.contract.start else None,
                       "fim": pl.contract.end.isoformat() if pl.contract and pl.contract.end else None, "valor": pl.transfer_value,
                       "salario": pl.contract.wage if pl.contract else None, "notas": notas.get(str(uid), {}),
                       **{k: stars(v) for k, v in _ability(pl).items()},
                       "lesao_grave": snapshot["own_major"].get(str(uid)),
                       **_fit_profile(pl),
                       **snapshot["own_bans"].get(str(uid), {}),
                       "last_season": snapshot["stats_season"].get(uid),
                       **_season_totals(snapshot["stats_agg"].get(uid) or {})})
    # Meu elenco lista todo mundo, inclusive quem chegou agora e ainda nao jogou.
    por_uid = {e["uid"]: e for e in elenco}
    fora = {e["uid"] for e in emprestados}
    own_rows = [r for r in own_rows if str(r["uid"]) not in fora]
    com_linha = {str(r["uid"]) for r in own_rows}
    for e in elenco:
        if e["uid"] not in com_linha:
            pl = snapshot["players_by_uid"][int(e["uid"])]
            fim = pl.contract.end if pl.contract else None
            own_rows.append({"grupo": next(iter(_player_groups(tuple(e["natural"][:1]))), None), "uid": e["uid"], "name": e["nome"],
                             "age": e["idade"], "positions": ";".join(e["natural"]), "minutes": e.get("minutes") or 0, "last_season": e.get("last_season"),
                             "avg_rating": e.get("avg_rating"), "goals": e.get("goals"), "assists": e.get("assists"),
                             "score_overall": None, "wage": e["salario"], "contract_end": fim.isoformat() if fim else None})
    for r in own_rows:
        e = por_uid.get(str(r["uid"])) or {}
        r["base"], r["chegou"] = e.get("base", False), e.get("chegou")
        r["nivel"], r["potencial"] = e.get("nivel"), e.get("potencial")
    notas_deles = {(g, str(r["uid"])): r.get("score_overall") for g, recs in pool_records.items() for r in recs}
    for e in chegando:
        grupo = next(iter(_player_groups(tuple(e["natural"][:1]))), None)
        nota = notas_deles.get((grupo, e["uid"]))
        own_rows.append({"grupo": grupo, "uid": e["uid"], "name": e["nome"], "age": e["idade"], "positions": ";".join(e["natural"]),
                         "minutes": e.get("minutes") or 0, "last_season": e.get("last_season"), "avg_rating": e.get("avg_rating"), "goals": e.get("goals"), "assists": e.get("assists"),
                         "score_overall": nota, "wage": e["salario"], "contract_end": e["fim"], "base": False, "chegou": None,
                         "chega": e["chega"], "nivel": e.get("nivel"), "potencial": e.get("potencial")})
    saindo = [{"nome": e["nome"], "natural": e["natural"], "clube": mudam[e["uid"]].club_name, "data": mudam[e["uid"]].start.isoformat()}
              for e in elenco if e["uid"] in mudam]
    # Quem fica sem contrato em ate um ano, com opcoes de mercado parecidas para cada um.
    fin, hoje = snapshot["own_finances"], snapshot["game_date_str"]
    meu_rep = next((pl.club_reputation for pl in snapshot["players_by_uid"].values() if str(pl.club_uid) == snapshot["managed_uid"] and pl.club_reputation), 0)
    perto = {g: [r for r in recs if str(r["uid"]) not in mudam]
             for g, recs in pool_records.items()}
    # O mes fechado pode estar atrasado: se os contratos de hoje ja somam mais que a folha, vale a soma.
    if fin.get("teto") is not None:
        pago = max(fin.get("folha") or 0, sum(e.get("salario") or 0 for e in elenco + emprestados))
        chega = sum(e["salario"] or 0 for e in chegando)
        fin = {**fin, "folha": pago, "chega": chega, "livre": fin["teto"] - pago - chega}
    contratos = {**fin, "mercado": {}}
    meus = {(g, str(r["uid"])): r for src in (played, pool_records) for g, recs in src.items() for r in recs if r.get("is_hull")}
    casa = next((snapshot["nations_by_id"].get(pl.club_nation_id, "") for pl in snapshot["players_by_uid"].values()
                 if str(pl.club_uid) == snapshot["managed_uid"]), "")
    # Quem chegou ha pouco ainda pode constar na liga do clube antigo: vale a liga da maioria.
    liga = next((n for n, _ in Counter(r["league"] for r in meus.values() if r.get("league")).most_common(1)), "")
    da_liga = [r for recs in pool_records.values() for r in recs if liga and r.get("league") == liga]
    liga_rep = max((r.get("league_rep_proxy") or 0 for r in da_liga if r.get("is_hull")), default=0)
    liga_max = max((r.get("club_rep") or 0 for r in da_liga), default=0)
    reguas = {g: _Ruler(recs, g) for g, recs in pool_records.items()}
    for e in elenco:
        grupo = next(iter(_player_groups(tuple(e["natural"][:1]))), None)
        if grupo:
            contratos["mercado"][e["uid"]] = _replacements(
                {**meus.get((grupo, e["uid"]), {}), "wage": e["salario"], "nivel": e.get("nivel")}, grupo, perto.get(grupo, []), meu_rep,
                fin.get("livre") or 0, fin.get("verba") or 0, hoje, casa, liga_rep, liga_max, reguas.get(grupo))
    carreira = re.sub(r"[^A-Za-z0-9]+", "-", f"{snapshot['career_name']}-{snapshot['managed_uid']}").strip("-")
    _write_json_atomic(data_dir / "evolucao.json", _save_growth(
        SEASONS_DIR / "historico" / f"{carreira}.json", snapshot["game_date_str"], snapshot["own_growth"],
        {u: x["mentoria"] for u, x in ((snapshot["own_tactics"].get("treino") or {}).get("jogadores") or {}).items() if x.get("mentoria")}))
    _write_json_atomic(data_dir / "regras.json", _update_rules(
        SEASONS_DIR / "historico" / f"{carreira}-regras.json.gz", snapshot["game_date_str"], snapshot["world"], snapshot["rating_rows"]))
    _write_json_atomic(data_dir / "elenco.json", {
        "clube": snapshot["managed_short"], "data": snapshot["game_date_str"], "jogadores": own_rows, "emprestados": emprestados})
    _write_json_atomic(data_dir / "time.json", {
        "clube": snapshot["managed_short"], "data": snapshot["game_date_str"], **snapshot["own_tactics"], "contratos": contratos, "chegando": chegando, "saindo": saindo, "elenco": elenco, "emprestados": emprestados})

    squad_records.sort(key=lambda r: int(r["minutes"]), reverse=True)
    squad_fieldnames: list[str] = []
    if squad_records:
        squad_fieldnames = list(squad_records[0].keys())
    else:
        for recs in pool_records.values():
            if recs:
                squad_fieldnames = list(recs[0].keys())
                break
    if squad_fieldnames:
        with (csv_dir / "managed_club_squad.csv").open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=squad_fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(squad_records)

    meta = {
        "season": season_key,
        "season_end_year": snapshot["season_end_year"],
        "club_name": snapshot["managed_name"],
        "club_short_name": snapshot["managed_short"],
        "club_uid": snapshot["managed_uid"],
        "club_img_id": snapshot["managed_club_img_id"],
        "club_reputation": snapshot["managed_rep"],
        "club_league": snapshot.get("managed_league") or "",
        "club_league_avg_rep": snapshot.get("managed_league_avg_rep"),
        "loaded_leagues": snapshot.get("loaded_leagues") or {},
        "loaded_median_rep": snapshot.get("loaded_median_rep"),
        "league_translation": snapshot.get("league_translation"),
        "manager_name": snapshot["manager_name"],
        "in_game_date": snapshot["game_date_str"],
        "save_file": save_path.name,
        "save_path": str(save_path),
        "save_mtime": save_stat.st_mtime,
        "positions": summary,
        "all_metrics": all_metrics,
        "hull_squad": squad_records,
        "club_catalog": list(club_catalog.values()),
        "has_player_search": True,
        "has_career_history": bool(compact_career_rows),
    }
    search_filename = "player_search.json"
    search_payload = json.dumps(
        {"fields": (*_SEARCH_FIELDS, "position_groups", "has_scouting_stats"), "rows": search_rows},
        separators=(",", ":"),
        ensure_ascii=False,
    )
    _write_text_atomic(data_dir / search_filename, search_payload)
    _write_text_atomic(app_dir / search_filename, search_payload)
    _write_json_atomic(data_dir / "live_context.json", {
        "date": meta["in_game_date"], "club": meta["club_img_id"], "save_mtime": meta["save_mtime"],
        "players": snapshot.get("live_context", {}),
    })
    _write_json_atomic(data_dir / "meta.json", meta)

    # Sync latest season to app/data/ fallback
    for json_file in data_dir.glob("*.json"):
        if json_file.name not in (search_filename, career_filename):
            shutil.copy2(json_file, app_dir / json_file.name)

    return meta
