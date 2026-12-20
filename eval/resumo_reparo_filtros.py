"""Pontuação offline dos candidatos e da política que recusa alertas persistentes."""

import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean, median, quantiles

import duckdb
import yaml

from eval.filtros import GEO, RAW, digest, inputs, read
from eval.geo_continuacao import TARGETS, validate
from eval.geo_pontuacao import grade, locations
from eval.regras_semanticas import nodes
from eval.reparo_filtros import first, manifest, trigger
from eval.run_eval import BENCHMARK, SNAPSHOT
from eval.scoring import score
from eval.summarize_pairs import p95, save
from src.db import Database, _referenced_columns


def asymmetric_dates(con, question, sql):
    """Análise posterior de OR na raiz do WHERE, sem interferir na triagem."""
    if not sql or not re.search(r"\b20\d{2}\b", question):
        return False
    tree = json.loads(con.execute("SELECT json_serialize_sql(?)", [sql]).fetchone()[0])
    for node in nodes(tree):
        where = node.get("where_clause") or {}
        if where.get("type") != "CONJUNCTION_OR":
            continue
        cols = [set(_referenced_columns(branch)) for branch in where["children"]]
        dated = [bool(c & {"DT_INTER", "DT_SAIDA"}) for c in cols]
        if all("DIAG_PRINC" in c for c in cols) and any(dated) and not all(dated):
            return True
    return False


def originals():
    result = {}
    for cohort, path in (
        ("geo", GEO / "continuacao.csv"),
        ("v32", GEO.parent / "regras_luna/turnos.csv"),
    ):
        with path.open() as f:
            for r in csv.DictReader(f):
                if r.get("asked") == "0":
                    continue
                key = (
                    cohort,
                    r["id"],
                    int(r["round"]),
                    r.get("choice", ""),
                    r.get("side", ""),
                )
                if key in result:
                    raise ValueError("Duplicata")
                result[key] = (
                    int(r["correct"]),
                    int(r["sql_ok" if cohort == "geo" else "result_ok"]),
                )
    return result


def metrics(events):
    calls = [e for e in events if e and "model" in e]
    return {
        "calls": len(calls),
        "missing": sum(e["cost_usd"] is None for e in calls),
        **{
            k: sum(e[k] or 0 for e in calls)
            for k in ("cost_usd", "input_tokens", "output_tokens")
        },
    }


def summarize(out):
    d = out / "rodada_local"
    if digest(RAW) != read(out / "config.json")["raw"] or read(
        out / "reparo.json"
    ) != manifest(out):
        raise ValueError("Origem divergente")
    items = inputs(out)
    mapping = read(d / "mapa.json")
    ref = originals()
    if len(items) != 1862 or set(map(tuple, mapping)) != set(ref):
        raise ValueError("Turnos incompletos")
    geo = validate(GEO)
    cases = {c["id"]: c for c in yaml.safe_load(BENCHMARK.read_text())["cases"]}
    gold = read(SNAPSHOT)["cases"]
    db = Database(threads=1)
    try:
        labels = locations(db)
    finally:
        db.close()
    done = read(d / "fim.json")
    with duckdb.connect() as con:
        for i, (key, x, e) in enumerate(
            zip(mapping, items, first(out, items), strict=True)
        ):
            group, k, n, p, s = key
            before, sql_before = ref[tuple(key)]
            candidate, sql = before, sql_before
            r = {}
            alert = trigger(x, e)
            if bool(alert) != (str(i) in done):
                raise ValueError("Reparo ausente ou inesperado")
            if alert:
                path = d / f"reparos/{i}.json"
                if digest(path) != done[str(i)]:
                    raise ValueError("Reparo alterado")
                r = read(path)
                if (r["origin"], r["label"]) != alert:
                    raise ValueError("Alerta divergente")
                if group == "geo":
                    g = grade(con, TARGETS[k], p, geo[k][p], r, labels)
                    candidate, sql = g["correct"], g["sql_ok"]
                else:
                    g = score(cases[k], r.copy(), gold[k]["rows"], r.get("pred_rows"))
                    candidate, sql = int(g["correct"]), int(g["result_ok"])
            blocked = int(r.get("blocked", False))
            repeat = r.get("repeat") or {}
            first_event = e or {}
            yield {
                "group": group,
                "id": k,
                "round": n,
                "choice": p,
                "side": s,
                "asymmetric_dates": int(asymmetric_dates(con, x["pergunta"], x["sql"])),
                "rule": x["regra"],
                "check": x["motivo"],
                "status": first_event.get("status", ""),
                "decision": first_event.get("choice", ""),
                "origin": r.get("origin", ""),
                "label": r.get("label", ""),
                "before": before,
                "sql_before": sql_before,
                "repair_action": r.get("action", ""),
                "exception": r.get("exception", ""),
                "changed": int(r.get("changed", False)),
                "sql_candidate": sql,
                "candidate": candidate,
                "second_status": repeat.get("status", ""),
                "recheck": r.get("check", ""),
                "blocked": blocked,
                "final": candidate * (1 - blocked),
                "sql_final": sql * (1 - blocked),
                "first_s": first_event.get("elapsed_s", 0),
                "repair_s": r.get("elapsed_s", 0),
                **metrics([e, repeat, *r.get("stages", [])]),
            }


def pair(r, origin, field):
    before = r["before"]
    if origin == "decisions" and r["origin"] == "regra":
        before = r[field]
    if origin == "regra" and r["origin"] != "regra":
        return before, before
    return before, r[field]


def bounds(records, origin, field):
    groups = defaultdict(list)
    for r in records:
        a, b = pair(r, origin, field)
        groups[r["id"]].append(b - a)
    changes = [(sum(g), len(g)) for g in groups.values()]
    rng = Random(6204)

    def sample():
        delta, n = zip(*rng.choices(changes, k=len(changes)), strict=True)
        return 100 * sum(delta) / sum(n)

    q = quantiles([sample() for _ in range(10000)], n=40, method="inclusive")
    return q[0], q[-1]


def summary(rows, origin, field):
    pairs = [pair(r, origin, field) for r in rows]
    selected = [r for r in rows if r["origin"] and origin in (r["origin"], "ambos")]
    return {
        "origin": origin,
        "stage": field,
        "n": len(rows),
        "alerts": len(selected),
        "tp": sum(1 - r["before"] for r in selected),
        "fp": sum(r["before"] for r in selected),
        "before": sum(a for a, b in pairs),
        "gains": pairs.count((0, 1)),
        "losses": pairs.count((1, 0)),
        "passes": sum(b for a, b in pairs),
        "delta_pp": 100 * sum(b - a for a, b in pairs) / len(rows),
        "blocked": sum(r["blocked"] for r in selected) if field == "final" else 0,
    }


def main(out):
    rows = sorted(
        summarize(out),
        key=lambda r: (r["group"], r["id"], r["round"], r["choice"], r["side"]),
    )
    save(out / "turnos.csv", rows)
    totals, times = [], []
    for group in ("v32", "geo"):
        cohort = [r for r in rows if r["group"] == group]
        for n in (0, 1, 2, 3):
            part = [r for r in cohort if not n or r["round"] == n]
            for origin in ("regra", "decisions", "ambos"):
                for field in ("candidate", "final"):
                    result = summary(part, origin, field)
                    low, high = bounds(part, origin, field) if not n else (None, None)
                    totals.append(
                        {
                            "group": group,
                            "round": n or "total",
                            **result,
                            "low": low,
                            "high": high,
                        }
                    )
        for field in ("first_s", "repair_s"):
            t = [r[field] for r in cohort if r[field]]
            times.append(
                {
                    "group": group,
                    "stage": field,
                    "n": len(t),
                    "mean": mean(t),
                    "median": median(t),
                    "p95": p95(t),
                }
            )
    save(out / "metricas.csv", totals)
    save(out / "tempos.csv", times)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    main(parser.parse_args().out)
