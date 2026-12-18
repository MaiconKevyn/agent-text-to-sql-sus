"""Confere cada par e resume as três rodadas sem chamar o modelo."""

import argparse
from collections import defaultdict
import csv
import json
from pathlib import Path
from random import Random
from statistics import median, quantiles

import yaml

from eval.paired import REFERENCE, order
from eval.rescore import decode
from eval.run_eval import sha
from eval.scoring import score
from src.config import ROOT, settings
from src.db import Database
from src.telemetry import cost


def read(path):
    return json.loads(path.read_text(), object_hook=decode)


def save(path, rows):
    with path.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def review(gold):
    changes = yaml.safe_load((ROOT / "eval/revisao_21.yaml").read_text())
    revised = gold.copy()
    db = Database()
    try:
        for key, change in changes.items():
            if "gold_sql" in change:
                revised[key] = db.run(change["gold_sql"]).rows
    finally:
        db.close()
    return changes, revised


def verify(case, record, gold, changes, revised):
    key = case["id"]
    pred = record.get("pred_rows")
    replay = score(case, record.copy(), gold.get(key), pred)
    fields = ["id", "question"]
    if any(record[k] != case[k] for k in fields) or any(
        replay[k] != record[k] for k in ("correct", "result_ok", "action_ok", "status")
    ):
        raise ValueError(f"Divergência ao reavaliar {key}")
    if key not in changes:
        return record["correct"]
    return score(case | changes[key], record.copy(), revised[key], pred)["correct"]


TOKENS = (
    "input_tokens",
    "cached_tokens",
    "cache_write_tokens",
    "write_12h_tokens",
    "output_tokens",
    "reasoning_tokens",
)


def measure(events):
    requests = [e for e in events if "model" in e]
    for e in requests:
        if e["cost_usd"] != cost(
            e["model"],
            e["tier"],
            e["input_tokens"],
            e["output_tokens"],
            e["cached_tokens"],
            e["cache_write_tokens"],
            e["write_12h_tokens"],
        ):
            raise ValueError("Custo inconsistente")
    missing = sum(e["cost_usd"] is None for e in requests)
    return dict(
        calls=len(requests),
        missing_cost=missing,
        **{
            k: sum(e[k] for e in requests)
            if all(e[k] is not None for e in requests)
            else None
            for k in TOKENS
        },
        cost_usd=None if missing else round(sum(e["cost_usd"] for e in events), 10),
    )


def p95(times):
    if len(times) == 1:
        return times[0]
    return quantiles(times, n=100, method="inclusive")[94]


def summarize(rows):
    times = [r["elapsed_s"] for r in rows]
    numeric = ("calls", "missing_cost", *TOKENS, "cost_usd")
    return dict(
        n=len(rows),
        total_s=round(sum(times), 5),
        median_s=round(median(times), 6),
        p95_s=round(p95(times), 6),
        **{
            k: round(sum(r[k] for r in rows), 10)
            if all(r[k] is not None for r in rows)
            else None
            for k in numeric
        },
    )


def intervals(turns):
    # Reamostrar IDs inteiros mantém juntos os dois lados e as três repetições.
    groups = defaultdict(list)
    for turn in turns:
        groups[turn["id"]].append(turn)
    rng = Random(210)
    values = defaultdict(list)
    population = list(groups.values())
    for _ in range(2000):
        sample = rng.choices(population, k=len(population))
        scores = {}
        for side in "AB":
            rows = [r for g in sample for r in g if r["side"] == side]
            times = [r["elapsed_s"] for r in rows]
            scores[side] = dict(
                accuracy_pp=100 * sum(r["correct"] for r in rows) / len(rows),
                median_s=median(times),
                p95_s=p95(times),
            )
            if all(r["cost_usd"] is not None for r in rows):
                scores[side]["usd_per_turn"] = sum(r["cost_usd"] for r in rows) / len(
                    rows
                )
        for k in scores["A"].keys() & scores["B"].keys():
            values[k].append(scores["B"][k] - scores["A"][k])
    result = []
    for key in sorted(values):
        if len(values[key]) == 2000:
            q = quantiles(values[key], n=40, method="inclusive")
            result.append(dict(delta=key, low=q[0], high=q[-1]))
    return result


def main(folder):
    meta = read(folder / "config.json")
    if meta["reference"] != sha(REFERENCE):
        raise ValueError("A referência mudou")
    for path, digest in meta["hashes"].items():
        if sha(ROOT / path) != digest:
            raise ValueError(f"Arquivo divergente: {path}")
    if "control" in meta:
        if sha(folder / "gold.json") != meta["gold_sha256"]:
            raise ValueError("Gabarito do controle mudou")
        cases = yaml.safe_load((ROOT / meta["control"]).read_text())["cases"]
        refs = read(folder / "gold.json")
        history, changes, revised = {}, {}, refs
    else:
        base = read(REFERENCE)
        history = {9: base, 11: read(REFERENCE.parents[1] / "eval_011/relatorio.json")}
        cases = yaml.safe_load(settings.ground_truth_file.read_text())["cases"]
        refs = base["gold_rows"]
        changes, revised = review(refs)
    for n in range(1, 4):
        if len(list((folder / f"rodada_{n}").glob("*.json"))) != len(cases):
            raise ValueError(f"Rodada {n} incompleta")
    matrix, turns = [], []
    stages = defaultdict(list)
    by_round = defaultdict(list)
    for i, case in enumerate(cases):
        key = case["id"]
        row = dict(id=key, category=case["category"])
        for number, report in history.items():
            old = report["results"][i]
            row[f"eval_{number}"] = int(old["correct"])
            row[f"rev_{number}"] = int(verify(case, old, refs, changes, revised))
        for n in range(1, 4):
            pair = read(folder / f"rodada_{n}/{i:03}.json")
            if (pair["id"], pair["order"], pair["round"]) != (key, order(i, n - 1), n):
                raise ValueError(f"Par inválido: {n} {key}")
            for side in "AB":
                r = pair[side]
                secondary = verify(case, r, refs, changes, revised)
                row[f"{side}{n}"] = int(r["correct"])
                row[f"rev_{side}{n}"] = int(secondary)
                events = r["stages"]
                remainder = r["elapsed_s"] - sum(e["elapsed_s"] for e in events)
                if remainder < -0.000051:  # tempo total gravado com quatro casas
                    raise ValueError(f"Tempos sobrepostos: {key}")
                by_stage = defaultdict(list)
                for event in events:
                    by_stage[event["stage"]].append(event)
                by_stage["outros"].append(dict(elapsed_s=remainder, cost_usd=0))
                for stage, group in by_stage.items():
                    measurement = dict(
                        elapsed_s=sum(e["elapsed_s"] for e in group),
                        **measure(group),
                    )
                    stages[side, stage].append(measurement)
                    if measurement["calls"]:
                        by_round[n, side, stage].append(measurement)
                turns.append(
                    dict(
                        id=key,
                        round=n,
                        order=pair["order"],
                        side=side,
                        correct=int(r["correct"]),
                        reviewed=int(secondary),
                        status=r["status"],
                        action=r["action"],
                        action_ok=int(r["action_ok"]),
                        sql_executed=int(r["sql_executed"]),
                        result_ok=r["result_ok"],
                        attempts=r.get("attempts"),
                        in_prompt=r["in_prompt"],
                        elapsed_s=r["elapsed_s"],
                        **measure(events),
                    )
                )
        for side in "AB":
            row[side] = sum(row[f"{side}{n}"] for n in range(1, 4))
        row["delta"] = row["B"] - row["A"]
        matrix.append(row)
    rounds = []
    for n in [1, 2, 3, "total"]:
        for side in "AB":
            group = [
                r for r in turns if r["side"] == side and n in ("total", r["round"])
            ]
            rounds.append(
                dict(
                    round=n,
                    side=side,
                    **{
                        k: sum(r[k] for r in group)
                        for k in ("correct", "reviewed", "action_ok", "sql_executed")
                    },
                    result_ok=sum(bool(r["result_ok"]) for r in group),
                    **summarize(group),
                )
            )
    save(folder / "casos.csv", matrix)
    save(folder / "turnos.csv", turns)
    save(folder / "rodadas.csv", rounds)
    save(
        folder / "etapas.csv",
        [
            dict(side=s, stage=k, **summarize(group))
            for (s, k), group in sorted(stages.items())
        ],
    )
    save(
        folder / "consumo.csv",
        [
            dict(round=n, side=s, stage=k, **summarize(group))
            for (n, s, k), group in sorted(by_round.items())
        ],
    )
    save(folder / "intervalos.csv", intervals(turns))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
