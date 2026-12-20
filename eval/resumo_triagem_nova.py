"""Recalcula notas, ganhos e custos das políticas, sem inferência."""

import argparse
import csv
from pathlib import Path
from statistics import mean, median

import duckdb

from eval.resumo_reparo_filtros import metrics
from eval.resumo_revisao_pareada import contrast, intervals
from eval.selecao_hibrida import plan
from eval.summarize_pairs import p95, read, save
from eval.triagem_nova import (
    ALERT,
    MODES,
    OUT,
    cases,
    eligible,
    guard,
    jobs,
    policies,
    schedule,
    sealed,
)
from eval.triagem_nova import (
    grade as frozen_grade,
)

ARMS = ("original", *MODES)
STAGES = ("base", "decision", "review")


def grade(con, case, gold, row):
    # Nenhum NaN ou infinito escalar pode coincidir com a referência finita.
    try:
        return frozen_grade(con, case, gold, row)
    except ValueError as exc:
        if str(exc) != "Número não finito":
            raise
        return 0, 0


def records(out):
    guard(out)
    d = out / "rodada_local"
    questions = schedule()
    base = sealed(d, "base", questions)
    items = eligible(questions, base)
    events = sealed(d, "decisions", items)
    signals, plans = policies(items, events)
    reviews = sealed(d, "review", jobs(items, plans))
    changes = [k for k, r in reviews.items() if r["action"] == "revise"]
    results = sealed(d, "execution", changes)
    panel = {c["id"]: c for c in cases()}
    gold = read(d / "gold.json")["answers"]
    with duckdb.connect() as con:
        for k, row in sorted(base.items()):
            group, i, n, choice, _ = k
            case = panel[i]
            event = events.get(k, {})
            review = reviews.get(k, {})
            result = results.get(k, {})
            before = grade(con, case, gold[i], row)
            after = (
                grade(con, case, gold[i], result)
                if result.get("action") == "sql"
                else before
            )
            rule, risk = signals.get(k, ("", ""))
            r = {
                "group": group,
                "id": i,
                "family": case["category"],
                "round": n,
                "choice": choice,
                "action": row["action"],
                "eligible": int(k in items),
                "rule": rule,
                "risk": risk,
                "decision": event.get("choice", ""),
                "status": event.get("status", ""),
                "review": review.get("action", ""),
                "execution": result.get("action", ""),
                "error": row.get("exception")
                or review.get("exception")
                or result.get("exception", ""),
                "original": before[0],
                "original_sql": before[1],
                "revised": after[0],
                "revised_sql": after[1],
            }
            for prefix, stages, duration in [
                ("base", row["stages"], row["elapsed_s"]),
                ("decision", [event], event.get("elapsed_s", 0)),
                (
                    "review",
                    review.get("stages", []) + result.get("stages", []),
                    review.get("elapsed_s", 0) + result.get("elapsed_s", 0),
                ),
            ]:
                r[prefix + "_s"] = duration
                r.update(
                    {prefix + "_" + name: v for name, v in metrics(stages).items()}
                )
            yield r


def identity(r):
    return (r["group"], r["id"], r["round"], r["choice"], "")


def load_rows(out):
    with (out / "turnos.csv").open() as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 540 or {identity(r) for r in rows} != set(schedule()):
        raise ValueError("Painel incompleto")
    signals = {}
    positive = set()
    for r in rows:
        for k, v in r.items():
            if k in ("eligible", "original", "revised") or k.endswith(
                ("_sql", "_calls", "_missing", "_tokens")
            ):
                r[k] = int(v)
            elif k.endswith(("_s", "_usd")):
                r[k] = float(v)
        if r["eligible"]:
            signals[identity(r)] = r["rule"], r["risk"]
            if r["decision"] in ALERT and r["status"] == "ok":
                positive.add(identity(r))
    for m in MODES:
        picks, calls, _ = plan(m, signals, positive)
        if len(picks) != 124:
            raise ValueError("Orçamento incorreto")
        for r in rows:
            r[m + "_pick"] = picks.get(identity(r), "")
            r[m + "_call"] = int(identity(r) in calls)
            source = "revised" if r[m + "_pick"] else "original"
            for suffix in ("", "_sql"):
                r[m + suffix] = r[source + suffix]
    for r in rows:
        if any(r[m + "_pick"] for m in MODES) != bool(r["review"]):
            raise ValueError("Revisão fora da união")
    return rows


def uses(r, mode, stage):
    if stage == "base":
        return True
    if mode == "collection":
        return bool(r["review"] if stage == "review" else r["eligible"])
    return bool(r.get(mode + ("_pick" if stage == "review" else "_call")))


def usage(rows, mode):
    for stage in STAGES:
        selected = [r for r in rows if uses(r, mode, stage)]
        if not selected:
            continue
        times = [r[stage + "_s"] for r in selected]
        yield dict(
            mode=mode,
            stage=stage,
            turns=len(times),
            mean=mean(times),
            median=median(times),
            p95=p95(times),
            **{
                k: sum(r[stage + "_" + k] for r in selected)
                for k in (
                    "calls",
                    "missing",
                    "input_tokens",
                    "output_tokens",
                    "cost_usd",
                )
            },
        )


def totals(rows, mode):
    reviews = [r for r in rows if uses(r, mode, "review")]
    calls = [r for r in rows if uses(r, mode, "decision")]
    costs = list(usage(rows, mode))
    usd = {r["stage"]: r["cost_usd"] for r in costs}
    extra = usd.get("decision", 0) + usd.get("review", 0)
    return dict(
        reviews=len(reviews),
        decisions=len(calls),
        errors_selected=sum(1 - r["original"] for r in reviews),
        alerts=sum(r.get(mode + "_pick") == "alert" for r in reviews),
        changes=sum(r["review"] == "revise" for r in reviews),
        review_failed=sum(
            r["review"] == "error" or r["execution"] == "error" for r in reviews
        ),
        decision_failed=sum(r["status"] != "ok" for r in calls),
        **contrast(rows, "original", mode),
        base_usd=usd["base"],
        decision_usd=usd.get("decision", 0),
        review_usd=usd.get("review", 0),
        extra_usd=extra,
        total_usd=usd["base"] + extra,
        extra_1k=1000 * extra / len(rows),
        total_1k=1000 * (extra + usd["base"]) / len(rows),
        missing=sum(r["missing"] for r in costs),
    )


def comparisons(rows):
    # Agregar os seis cenários e as três rodadas de uma tarefa na mesma unidade.
    for left, right in [
        *(("original", m) for m in MODES),
        ("structure", "hybrid"),
        ("rules", "uncovered"),
        ("rules", "confirm"),
        ("rules", "hybrid"),
        ("all", "hybrid"),
    ]:
        data = [
            {
                "group": r["group"],
                "id": r["family"],
                "A": r["original"],
                "B": r[left],
                "C": r[right],
            }
            for r in rows
        ]
        ci = next(i for i in intervals(data) if i["contrast"] == "BC")
        yield dict(**contrast(rows, left, right), low=ci["low"], high=ci["high"])


def report(out):
    rows = load_rows(out)
    groups = []
    for group in ("total", "v32", "geo"):
        for n in ("total", "1", "2", "3"):
            data = [
                r
                for r in rows
                if group in ("total", r["group"]) and n in ("total", r["round"])
            ]
            for mode in ARMS:
                groups.append(dict(group=group, round=n, **totals(data, mode)))
    save(out / "metricas.csv", groups)
    save(out / "contrastes.csv", list(comparisons(rows)))
    save(
        out / "recursos.csv", [u for m in (*ARMS, "collection") for u in usage(rows, m)]
    )
    fields = [
        "group",
        "id",
        "round",
        "choice",
        "original",
        "revised",
        "original_sql",
        "revised_sql",
        *(m + s for m in MODES for s in ("_pick", "_call")),
    ]
    save(out / "selecao.csv", [{k: r[k] for k in fields} for r in rows])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, nargs="?", default=OUT)
    parser.add_argument("--auditar", action="store_true")
    args = parser.parse_args()
    if args.auditar:
        save(args.out / "turnos.csv", list(records(args.out)))
    report(args.out)
