"""Reavalia e resume as três rodadas pareadas sem enviar dados à API."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean, median, quantiles, stdev

from eval import summarize_pairs as pairs
from eval.resumo_terra_luna import summarize, turns
from eval.terra_luna import SAMPLE


def intervals(rows, draws=10000):
    """Sorteia IDs por dificuldade e mantém as seis observações do ID juntas."""
    levels = defaultdict(lambda: defaultdict(list))
    for r in rows:
        levels[r["group"]][r["id"]].append(r)
    strata = [list(group.values()) for group in levels.values()]
    random = Random(6204)
    values = defaultdict(list)
    has_cost = all(r["cost_usd"] is not None for r in rows)
    for _ in range(draws):
        selected = [
            item for level in strata for item in random.choices(level, k=len(level))
        ]
        stats = []
        for side in "AB":
            sample = [r for item in selected for r in item if r["side"] == side]
            times = [r["elapsed_s"] for r in sample]
            n = len(sample)
            stats.append(
                {
                    "accuracy_pp": 100 * sum(r["correct"] for r in sample) / n,
                    "result_pp": 100 * sum(r["result_ok"] for r in sample) / n,
                    "median_s": median(times),
                    "p95_s": pairs.p95(times),
                }
            )
            if has_cost:
                stats[-1]["usd_per_1000"] = (
                    1000 * sum(r["cost_usd"] for r in sample) / n
                )
        a, b = stats
        for key in a:
            values[key].append(b[key] - a[key])
    result = []
    for key, series in values.items():
        q = quantiles(series, n=40, method="inclusive")
        result.append({"delta": key, "low": round(q[0], 6), "high": round(q[-1], 6)})
    return result


def compare(rows, labels=("luna", "terra")):
    by_key = {(r["id"], r["round"], r["side"]): r for r in rows}
    result = []
    for i in sorted({r["id"] for r in rows}):
        a = [by_key[i, n, "A"] for n in (1, 2, 3)]
        b = [by_key[i, n, "B"] for n in (1, 2, 3)]
        entry = {"id": i, "group": a[0]["group"]}
        for field in ("correct", "result_ok"):
            for label, left, right in [(labels[0], a, b), (labels[1], b, a)]:
                entry[f"{label}_{field}"] = sum(x[field] for x in left)
                entry[f"only_{label}_{field}"] = sum(
                    x[field] and not y[field] for x, y in zip(left, right)
                )
            entry[f"neither_{field}"] = sum(
                not x[field] and not y[field] for x, y in zip(a, b)
            )
        result.append(entry)
    return result


def rates(summaries):
    groups = defaultdict(list)
    for r in summaries:
        if r["round"]:
            groups[r["group"], r["side"]].append(r)
    for (group, side), rounds in groups.items():
        if (
            sorted(r["round"] for r in rounds) != [1, 2, 3]
            or len({r["n"] for r in rounds}) != 1
        ):
            raise ValueError("Rodadas incompletas ou denominadores divergentes")
        result = {"group": group, "side": side, "n": rounds[0]["n"], "K": len(rounds)}
        for metric in ("correct", "result_ok"):
            values = [100 * r[metric] / r["n"] for r in rounds]
            result[metric + "_mean_pct"] = round(mean(values), 6)
            result[metric + "_sd_pp"] = round(stdev(values), 6)
        yield result


def main(folder, output):
    rows = turns(folder, full=True)
    experiment = "arm" in rows[0]
    labels = ("luna", "terra")
    if experiment:
        labels = tuple(
            next(r["arm"] for r in rows if r["side"] == side) for side in "AB"
        )
    groups = ["total", "facil", "media", "dificil", "muito_dificil"]
    summaries, _ = summarize(rows, groups, bootstrap=False)
    cis = []
    subsets = [
        ("total", rows),
        ("sem_exemplo", [r for r in rows if not r["in_prompt"]]),
    ]
    if experiment:
        from eval.resumo_ollama_400 import CBMS_2026

        subsets.append(
            (
                "sem_exemplo_e_2026",
                [r for r in rows if not r["in_prompt"] and r["id"] not in CBMS_2026],
            )
        )
        for group, new in (("etapa_54", True), ("herdadas", False)):
            subsets.append(
                (group, [r for r in rows if (r["source"] == "etapa_54") == new])
            )
    else:
        pilot = {r["id"] for r in csv.DictReader(SAMPLE.read_text().splitlines())}
        subsets.extend(
            [
                ("piloto", [r for r in rows if r["id"] in pilot]),
                ("fora_piloto", [r for r in rows if r["id"] not in pilot]),
            ]
        )
    for label, subset in subsets:
        if label != "total":
            extra, _ = summarize(subset, ["total"], bootstrap=False)
            summaries.extend(r | {"group": label} for r in extra)
        if label in ("total", "fora_piloto"):
            cis.extend({"group": label, **v} for v in intervals(subset))
    output.mkdir(exist_ok=True, parents=True)
    if experiment:
        pairs.save(output / "taxas.csv", list(rates(summaries)))
    for name, values in [
        ("turnos", rows),
        ("rodadas", summaries),
        ("pares", compare(rows, labels)),
        ("intervalos", cis),
    ]:
        pairs.save(output / f"{name}.csv", values)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.folder, args.output)
