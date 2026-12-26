"""Reúne os turnos selados e calcula os contrastes sem inferência nem acesso ao banco."""

import argparse
import csv
from collections import Counter
from pathlib import Path
from random import Random
from statistics import mean, median, quantiles, stdev

import yaml

from eval import run_eval as ev
from eval.ablacao_luna import ARMS, LIMITS, OUT, collect, config
from eval.selecao_hibrida import plan
from eval.summarize_pairs import p95, read, save


def grade(case, gold, r):
    return ev.score(
        case,
        {"action": r["action"], "answer": r.get("answer")},
        gold,
        r.get("pred_rows"),
    )


def turn(key, case, gold, r):
    arm, rnd, i = key
    d = r.get("decision", {})
    review = r.get("review", {})
    execution = review.get("execution", {})
    changed = execution.get("action") == "sql"
    before = grade(case, gold, r)
    after = grade(case, gold, execution) if changed else before
    parts = [r, r.get("signal", {}), d, review, execution]
    calls = [stage for x in parts for stage in x.get("stages", [x]) if "model" in stage]
    return {
        "arm": arm,
        "round": rnd,
        "id": i,
        "difficulty": case["difficulty"],
        "action": after["action"],
        "status": after["status"],
        "initial": int(before["correct"]),
        "full": int(after["correct"]),
        "initial_sql": int(bool(before["result_ok"])),
        "sql": int(bool(after["result_ok"])),
        "decision": d.get("status", ""),
        "priority": r.get("priority", ""),
        "review": review.get("action", ""),
        "execution": execution.get("action", ""),
        "retries": sum(len(x.get("retries", [])) for x in parts),
        "seconds": round(sum(x.get("elapsed_s", 0) for x in parts), 6),
        "input": sum(x.get("input_tokens") or 0 for x in calls),
        "output": sum(x.get("output_tokens") or 0 for x in calls),
        "cached": sum(x.get("cached_tokens") or 0 for x in calls),
        "known_usd": round(sum(x.get("cost_usd") or 0 for x in calls), 10),
        "missing": sum(x["cost_usd"] is None for x in calls),
    }


def audit_selection(records, rows):
    """Análise posterior apenas da seleção em C, mantendo o mesmo SQL inicial."""
    signals = {
        ("v32", i, str(n), "", ""): (r["signal"]["rule"], r["signal"]["risk"])
        for (arm, n, i), r in records.items()
        if arm == "C" and "signal" in r
    }
    picks, calls, _ = plan("structure", signals, set(), quotas=LIMITS)
    if calls:
        raise ValueError("A seleção local não pode consultar Decisions")
    for row in rows:
        key = ("v32", row["id"], str(row["round"]), "", "")
        row["local_on_c"] = picks.get(key, "") if row["arm"] == "C" else ""


def summarize(rows, arms=ARMS):
    for arm in arms:
        group = [r for r in rows if r["arm"] == arm]
        for level in ("all", *ev.LEVELS):
            sample = [r for r in group if level == "all" or r["difficulty"] == level]
            n = len(sample) // 3
            for metric in ("full", "sql"):
                counts = [
                    sum(r[metric] for r in sample if r["round"] == j) for j in (1, 2, 3)
                ]
                rates = [100 * x / n for x in counts]
                yield {
                    "arm": arm,
                    "level": level,
                    "metric": metric,
                    "n": n,
                    "r1": counts[0],
                    "r2": counts[1],
                    "r3": counts[2],
                    "passes": sum(counts),
                    "mean_pct": round(mean(rates), 5),
                    "sd_pct": round(stdev(rates), 5),
                }


def resources(rows, arms=ARMS):
    for arm in arms:
        group = [r for r in rows if r["arm"] == arm]
        elapsed = [r["seconds"] for r in group]
        cost = sum(r["known_usd"] for r in group)
        correct = sum(r["full"] for r in group)
        missing = sum(r["missing"] for r in group)
        yield {
            "arm": arm,
            "n_runs": len(group),
            **{
                action: sum(r["action"] == action for r in group)
                for action in ("sql", "recusar", "esclarecer", "erro")
            },
            "decisions": sum(bool(r["decision"]) for r in group),
            "failed_decisions": sum(r["decision"] not in ("", "ok") for r in group),
            "reviews": sum(bool(r["review"]) for r in group),
            "review_errors": sum(r["review"] == "error" for r in group),
            "execution_errors": sum(r["execution"] == "error" for r in group),
            "edits": sum(r["execution"] == "sql" for r in group),
            "fixed": sum(r["full"] > r["initial"] for r in group),
            "lost": sum(r["full"] < r["initial"] for r in group),
            "mean_s": round(mean(elapsed), 5),
            "median_s": round(median(elapsed), 5),
            "p95_s": round(p95(elapsed), 5),
            **{
                k: sum(r[k] for r in group)
                for k in ("input", "output", "cached", "retries")
            },
            "missing": missing,
            "known_usd": round(cost, 9),
            "usd_per_1000": round(cost * 1000 / len(group), 6) if not missing else None,
            "usd_per_pass": round(cost / correct, 9)
            if not missing and correct
            else None,
        }


def intervals(rows, reps=10000, *, arms=ARMS, pairs=("CB", "BA", "CA")):
    lookup = {(r["id"], r["round"], r["arm"]): r for r in rows}
    levels = [
        sorted({r["id"] for r in rows if r["difficulty"] == level})
        for level in ev.LEVELS
    ]
    size = len(lookup) // len(arms)
    if size != 3 * sum(map(len, levels)) or len(lookup) != len(rows):
        raise ValueError("Desenho incompleto ou duplicado")
    for new, old in pairs:
        for metric in ("full", "sql"):

            def diff(i, j, new=new, old=old, metric=metric):
                return lookup[i, j, new][metric] - lookup[i, j, old][metric]

            paired = Counter(
                diff(i, j) for level in levels for i in level for j in range(1, 4)
            )
            blocks = [
                [sum(diff(i, j) for j in range(1, 4)) for i in level]
                for level in levels
            ]
            rng = Random(6204)
            samples = [
                100
                * sum(sum(rng.choices(block, k=len(block))) for block in blocks)
                / size
                for _ in range(reps)
            ]
            pct = quantiles(samples, n=40, method="inclusive")
            yield {
                "comparison": new + "-" + old,
                "metric": metric,
                "runs": size,
                "gains": paired[1],
                "losses": paired[-1],
                "delta_pp": round(100 * (paired[1] - paired[-1]) / size, 5),
                "lower": round(pct[0], 5),
                "upper": round(pct[-1], 5),
            }


def main(out):
    spec = yaml.safe_load(ev.BENCHMARK.read_text())
    cases = {c["id"]: c for c in spec["cases"]}
    snapshot = read(ev.SNAPSHOT)
    cfg = read(out / "config.json")
    if cfg != config(cases, snapshot["internacoes"]):
        raise ValueError("Manifesto divergente")
    gold = {i: g["rows"] for i, g in snapshot["cases"].items()}
    ev.check_snapshot(spec, snapshot["internacoes"], gold)
    records = collect(out, cases)
    rows = [turn(k, cases[k[2]], gold[k[2]], r) for k, r in sorted(records.items())]
    counts = Counter((r["arm"], r["round"]) for r in rows if r["review"])
    if len(rows) != 3600 or counts != {
        (a, n): q for a in "BC" for n, q in enumerate(LIMITS["v32"], 1)
    }:
        raise ValueError("Coleta incompleta")
    audit_selection(records, rows)
    save(out / "turnos.csv", rows)
    for name, summary in reports(rows, cfg):
        save(out / name, summary)


def reports(rows, cfg):
    arms = cfg["arms"]
    opts = {"arms": arms, "pairs": cfg.get("pairs", ("CB", "BA", "CA"))}
    yield "acertos.csv", list(summarize(rows, arms))
    yield "recursos.csv", list(resources(rows, arms))
    yield "intervalos.csv", list(intervals(rows, **opts))
    yield (
        "sem_exemplo.csv",
        list(intervals([r for r in rows if r["id"] not in cfg["overlap"]], **opts)),
    )


def public_rows(out):
    """Confere as tabelas publicadas usando só CSV e manifesto."""
    with (out / "turnos.csv").open() as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        for k in (
            "round",
            "initial",
            "full",
            "initial_sql",
            "sql",
            "input",
            "output",
            "cached",
            "retries",
            "missing",
        ):
            row[k] = int(row[k])
        for k in ("known_usd", "seconds"):
            row[k] = float(row[k])
    return rows


def verify(out, *, arms=ARMS, audit=None):
    rows = public_rows(out)
    cfg = read(out / "config.json")
    if (
        list(arms) != cfg["arms"]
        or len(rows) != len(arms) * 1200
        or len({r["id"] for r in rows}) != 400
    ):
        raise ValueError("Denominadores divergentes")
    if audit:
        audit(rows)
    for name, summary in reports(rows, cfg):
        with (out / name).open() as f:
            if list(csv.DictReader(f)) != [
                {k: str(v) if v is not None else "" for k, v in row.items()}
                for row in summary
            ]:
                raise ValueError(name)
        print(name, "conferido")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument(
        "--conferir",
        action="store_true",
        help="Recalcular tabelas a partir das notas públicas",
    )
    args = parser.parse_args()
    if args.conferir:
        verify(args.out)
    else:
        main(args.out)
