"""Audita a transição entre os dois turnos. Não faz chamadas remotas."""

import argparse
from pathlib import Path
from statistics import mean, median

import duckdb

from eval.geo_continuacao import (
    CHOICES,
    MODES,
    TARGETS,
    first_turn,
    questions,
    record_path,
    sequence,
    validate,
)
from eval.geo_pontuacao import grade, locations
from eval.geografia_42 import read
from eval.summarize_42 import turns
from eval.summarize_pairs import intervals, measure, p95, save
from src.db import Database


def audit(folder):
    gold = validate(folder)
    db = Database(threads=1)
    try:
        labels = locations(db)
    finally:
        db.close()
    with duckdb.connect() as con:
        for i, c in enumerate(questions()):
            key = c["id"]
            for n in range(3):
                first, origin = first_turn(folder, c, n)
                for p in CHOICES:
                    seq = sequence(i, n, p)
                    for s in seq:
                        r1 = first[s]
                        eligible = r1["action"] == "esclarecer"
                        path = record_path(folder, key, n, p, s)
                        if eligible != path.is_file():
                            raise ValueError(
                                f"Continuação faltante ou indevida: {path}"
                            )
                        r = {}
                        if eligible:
                            raw = read(path)
                            r = raw["record"]
                            if (
                                raw["origin"],
                                raw["round"],
                                raw["side"],
                                raw["choice"],
                                r["question"],
                                r["id"],
                            ) != (origin, n + 1, s, p, CHOICES[p], key):
                                raise ValueError(f"Ramo incompatível: {path}")
                        events = r.get("stages", [])
                        if any(e["stage"] == "decisions" for e in events):
                            raise ValueError("Atalho indevido com histórico")
                        metrics = (
                            grade(con, TARGETS[key], p, gold[key][p], r, labels)
                            if eligible
                            else {
                                "perspective": "",
                                "match": "sem_esclarecimento",
                                "result_ok": 0,
                                "perspective_ok": 0,
                                "sql_ok": 0,
                                "text": 0,
                                "scalar_mentioned": None,
                                "correct": 0,
                            }
                        )
                        second = measure(events)
                        original = measure(
                            [
                                dict(e, reasoning_tokens=0)
                                if e["stage"] == "decisions"
                                else e
                                for e in r1["stages"]
                            ]
                        )
                        cost = second["cost_usd"]
                        initial = original["cost_usd"]
                        full = (
                            round(initial + cost, 10)
                            if initial is not None and cost is not None
                            else None
                        )
                        yield {
                            "group": "geografia"
                            if key.startswith("geo42")
                            else "controle",
                            "id": key,
                            "round": n + 1,
                            "choice": p,
                            "side": s,
                            "order": seq,
                            "asked": int(eligible),
                            "action": r.get("action", "ausente"),
                            "attempts": r.get("attempts"),
                            **metrics,
                            "first_s": r1["elapsed_s"],
                            "second_s": r.get("elapsed_s"),
                            "elapsed_s": round(
                                r1["elapsed_s"] + r.get("elapsed_s", 0), 4
                            ),
                            "second_only_usd": cost if eligible else None,
                            "cost_usd": full,
                            "input_tokens": second["input_tokens"],
                            "output_tokens": second["output_tokens"],
                            "cached_tokens": second["cached_tokens"],
                            "calls": second["calls"],
                        }


def summary(rows):
    asked = [r for r in rows if r["asked"]]
    times = [r["elapsed_s"] for r in asked]
    second = [r["second_s"] for r in asked]
    costs = [r["cost_usd"] for r in asked if r["cost_usd"] is not None]
    return {
        "n": len(rows),
        "asked": len(asked),
        "answered": sum(r["action"] == "sql" for r in asked),
        "asked_again": sum(r["action"] == "esclarecer" for r in asked),
        "refused": sum(r["action"] == "recusar" for r in asked),
        "exceptions": sum(r["action"] == "erro" for r in asked),
        **{
            k: sum(r[k] for r in asked)
            for k in ("perspective_ok", "result_ok", "sql_ok", "correct")
        },
        "scalar_n": sum(r["scalar_mentioned"] is not None for r in asked),
        "scalar_mentions": sum(r["scalar_mentioned"] or 0 for r in asked),
        "second_median_s": median(second) if second else None,
        "mean_s": mean(times) if times else None,
        "median_s": median(times) if times else None,
        "p95_s": p95(times) if times else None,
        "cost_n": len(costs),
        "per_1k": 1000 * mean(costs) if costs else None,
    }


def paired(rows, group, first=False):
    # Métrica de sucesso inclui os dois ramos perdidos quando faltou esclarecimento.
    # Tempos e custos comparam apenas trajetórias disponíveis em ambos os lados.
    contrasts = ("BC",) if first else ("AB", "AC", "BC")
    for a, b in contrasts:
        pairs = [
            dict(r, side="A" if r["side"] == a else "B")
            for r in rows
            if r["side"] in (a, b)
        ]
        eligible = {}
        for r in pairs:
            k = r["id"], r["round"], r.get("choice") if not first else None
            eligible[k] = eligible.get(k, True) and bool(r.get("asked", True))
        common = [
            r
            for r in pairs
            if eligible[r["id"], r["round"], r.get("choice") if not first else None]
        ]
        full = intervals(pairs)
        continuous = (
            full if len(common) == len(pairs) else (intervals(common) if common else [])
        )
        for values, rows_used, is_accuracy in (
            (full, pairs, True),
            (continuous, common, False),
        ):
            for result in values:
                if (result["delta"] == "accuracy_pp") == is_accuracy:
                    yield {
                        "group": group,
                        "contrast": f"{b}-{a}",
                        "n_per_arm": len(rows_used) // 2,
                        **result,
                    }


def main(folder):
    original = list(turns(folder))
    if len(original) != 3852:
        raise ValueError("Primeiro turno incompleto")
    data = list(audit(folder))
    if (
        len(data) != 666
        or len({(r["id"], r["round"], r["side"], r["choice"]) for r in data}) != 666
    ):
        raise ValueError("Desdobramento incompleto")
    save(folder / "continuacao.csv", data)
    stats = []
    bounds = []
    for group in ("total", "geografia", "controle"):
        subset = [r for r in data if group in ("total", r["group"])]
        for n in ("total", 1, 2, 3):
            for p in ("ambas", "R", "H"):
                for s in MODES:
                    selected = [
                        r
                        for r in subset
                        if r["side"] == s
                        and n in ("total", r["round"])
                        and p in ("ambas", r["choice"])
                    ]
                    stats.append(
                        {
                            "group": group,
                            "round": n,
                            "choice": p,
                            "side": s,
                            **summary(selected),
                        }
                    )
        bounds.extend(paired(subset, group))
    save(folder / "continuacao_resumo.csv", stats)
    save(folder / "continuacao_intervalos.csv", bounds)
    extra = []
    for group in ("geografia", "ambiguo", "controle", "principal"):
        subset = [
            r
            for r in original
            if r["group"] == group
            or (
                group == "ambiguo"
                and r["group"] == "geografia"
                and r["expected"] == "esclarecer"
            )
        ]
        extra.extend(x for x in paired(subset, group, True) if x["contrast"] == "C-B")
    save(folder / "intervalos_cb.csv", extra)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
