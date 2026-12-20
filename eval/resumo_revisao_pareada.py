"""Avalia revisões seladas e recalcula contrastes, sem chamadas a modelos."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean, median, quantiles

import duckdb
import yaml

from eval.geo_continuacao import TARGETS, validate
from eval.geo_pontuacao import grade, locations
from eval.resumo_reparo_filtros import metrics, originals
from eval.revisao_pareada import OLD, digest, load, order, read
from eval.run_eval import BENCHMARK, SNAPSHOT
from eval.scoring import score
from eval.summarize_pairs import p95, save
from src.db import Database


def checked(path, seal):
    if digest(path) != seal[path.name]:
        raise ValueError(f"Resposta divergente em {path.name}")
    return read(path)


def original_flags():
    with (OLD / "turnos.csv").open() as f:
        return {
            (r["group"], r["id"], int(r["round"]), r["choice"], r["side"]): int(
                r["origin"] == "decisions"
            )
            for r in csv.DictReader(f)
        }


def grade_one(con, key, r, cases, gold, geo, labels):
    group, k, _, p, _ = key
    if group == "geo":
        g = grade(con, TARGETS[k], p, geo[k][p], r, labels)
        return g["correct"], g["sql_ok"]
    g = score(cases[k], r.copy(), gold[k]["rows"], r.get("pred_rows"))
    return int(g["correct"]), int(g["result_ok"])


def collect(out):
    xs, keys, events = load(out)
    d = out / "rodada_local"
    seal = read(d / "seal.json")
    done = read(d / "end.json")
    baseline = originals()
    flags = original_flags()
    jobs = dict(order(xs, keys))
    if (
        len(jobs) != 1861
        or len(keys) != 1862
        or set(map(tuple, keys)) != set(baseline)
        or sum(flags.values()) != 123
    ):
        raise ValueError("Conjuntos divergentes")
    expected = {f"{i}_{s}.json" for i in jobs for s in "BC"} | {
        f"extra_{i}.json" for i in jobs if events[i] is None
    }
    if set(seal) != expected:
        raise ValueError("Revisão incompleta")
    geo = validate(OLD.parent / "geo_corrigida")
    cases = {c["id"]: c for c in yaml.safe_load(BENCHMARK.read_text())["cases"]}
    gold = read(SNAPSHOT)["cases"]
    db = Database(threads=1)
    try:
        labels = locations(db)
    finally:
        db.close()
    used = set()
    with duckdb.connect() as con:
        for i, key in enumerate(map(tuple, keys)):
            g, k, n, p, s = key
            original = baseline[key]
            current = events[i]
            extra = i in jobs and current is None
            if extra:
                current = checked(d / f"extra_{i}.json", seal)
            row = {
                "group": g,
                "id": k,
                "round": n,
                "choice": p,
                "side": s,
                "order": jobs.get(i, ""),
                "flagged": flags[key],
                "source": "extra" if extra else ("saved" if current else "none"),
                "diagnosis": (current or {}).get("choice", ""),
                "status": (current or {}).get("status", ""),
                "A": original[0],
                "A_sql": original[1],
            }
            for arm in "BC":
                after = original
                stages = []
                elapsed = 0
                review = {"action": "no_sql"}
                result = {}
                if i in jobs:
                    f = f"{i}_{arm}.json"
                    review = checked(d / "review" / f, seal)
                    stages.extend(review["stages"])
                    elapsed += review["elapsed_s"]
                    if review["action"] == "revise":
                        used.add(f)
                        result = checked(d / "execution" / f, done)
                        elapsed += result["elapsed_s"]
                        stages.extend(result["stages"])
                        if result["action"] == "sql":
                            after = grade_one(
                                con, key, result, cases, gold, geo, labels
                            )
                row[arm], row[arm + "_sql"] = after
                row[arm + "_review"] = review["action"]
                row[arm + "_execution"] = result.get("action", "")
                row[arm + "_error"] = review.get("exception") or result.get(
                    "exception", ""
                )
                row[arm + "_s"] = elapsed
                row.update({arm + "_" + k: v for k, v in metrics(stages).items()})
            row["D_s"] = (current or {}).get("elapsed_s", 0)
            row.update({"D_" + k: v for k, v in metrics([current]).items()})
            yield row
    if set(done) != used:
        raise ValueError("Execuções divergentes")


def contrast(rows, a, b):
    gains = sum(r[b] > r[a] for r in rows)
    losses = sum(r[b] < r[a] for r in rows)
    return {
        "from": a,
        "to": b,
        "n": len(rows),
        "before": sum(r[a] for r in rows),
        "gains": gains,
        "losses": losses,
        "net": gains - losses,
        "passes": sum(r[b] for r in rows),
        "sql_gains": sum(r[b + "_sql"] > r[a + "_sql"] for r in rows),
        "sql_losses": sum(r[b + "_sql"] < r[a + "_sql"] for r in rows),
        "sql_passes": sum(r[b + "_sql"] for r in rows),
        "delta_pp": 100 * (gains - losses) / len(rows),
    }


def intervals(rows):
    # Reamostragem por pergunta, separada por coorte, mantendo as três variantes juntas.
    sums = defaultdict(lambda: defaultdict(lambda: [0, 0, 0]))
    for r in rows:
        v = sums[r["group"]][r["id"]]
        v[0] += 1
        v[1] += r["B"] - r["A"]
        v[2] += r["C"] - r["A"]
    strata = [list(q.values()) for q in sums.values()]
    rng = Random(6204)
    samples = defaultdict(list)
    for _ in range(10000):
        n = ba = ca = 0
        for q in strata:
            for m, b, c in rng.choices(q, k=len(q)):
                n += m
                ba += b
                ca += c
        for k, delta in [("AB", ba), ("AC", ca), ("BC", ca - ba)]:
            samples[k].append(100 * delta / n)
    for k, values in samples.items():
        qs = quantiles(values, n=40, method="inclusive")
        yield {"contrast": k, "low": qs[0], "high": qs[-1]}


def performance(rows, arm):
    times = [r[arm + "_s"] for r in rows if r["order"]]
    return {
        "arm": arm,
        "n": len(times),
        "mean": mean(times),
        "median": median(times),
        "p95": p95(times),
        **{
            m: sum(r[arm + "_" + m] for r in rows)
            for m in ("calls", "missing", "input_tokens", "output_tokens", "cost_usd")
        },
    }


def report(out, rows):
    results, ci, times = [], [], []
    for g in ("total", "v32", "geo"):
        data = [r for r in rows if g in ("total", r["group"])]
        for label, subset in (
            ("all", data),
            ("alerts", [r for r in data if r["flagged"]]),
        ):
            for n in ("total", 1, 2, 3):
                part = [r for r in subset if n in ("total", r["round"])]
                if part:
                    results.extend(
                        {
                            "group": g,
                            "subset": label,
                            "round": n,
                            **contrast(part, a, b),
                        }
                        for a, b in ("AB", "AC", "BC")
                    )
            ci.extend({"group": g, "subset": label, **v} for v in intervals(subset))
        times.extend({"group": g, **performance(data, arm)} for arm in "BCD")
    fields = (
        "group",
        "id",
        "round",
        "choice",
        "side",
        "flagged",
        "diagnosis",
        "A",
        "B",
        "C",
        "A_sql",
        "B_sql",
        "C_sql",
        "B_review",
        "C_review",
    )
    with (out / "mudancas.csv").open("w", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=fields, extrasaction="ignore", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(
            r
            for r in rows
            if any(len({r[a + suffix] for a in "ABC"}) > 1 for suffix in ("", "_sql"))
        )
    save(out / "metricas.csv", results)
    save(out / "intervalos.csv", ci)
    save(out / "tempos.csv", times)


def public(out):
    with (out / "turnos.csv").open() as f:
        rows = list(csv.DictReader(f))
    if (
        len(rows) != 1862
        or len(
            {
                tuple(r[k] for k in ("group", "id", "round", "choice", "side"))
                for r in rows
            }
        )
        != 1862
    ):
        raise ValueError("Medições incompletas")
    for row in rows:
        for k in row:
            if k in ("round", "flagged", "A", "B", "C") or k.endswith(
                ("_sql", "_calls", "_missing", "_tokens")
            ):
                row[k] = int(row[k])
            elif k.endswith(("_s", "_usd")):
                row[k] = float(row[k])
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--auditar", action="store_true")
    args = parser.parse_args()
    if args.auditar:
        rows = sorted(
            collect(args.out),
            key=lambda r: (r["group"], r["id"], r["round"], r["choice"], r["side"]),
        )
        save(args.out / "turnos.csv", rows)
    report(args.out, public(args.out))
