"""Reavalia e resume as três rodadas Flex sem enviar dados à API."""

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import median, quantiles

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


def compare(rows):
    by_key = {(r["id"], r["round"], r["side"]): r for r in rows}
    result = []
    for i in sorted({r["id"] for r in rows}):
        a = [by_key[i, n, "A"] for n in (1, 2, 3)]
        b = [by_key[i, n, "B"] for n in (1, 2, 3)]
        entry = {"id": i, "group": a[0]["group"]}
        for field in ("correct", "result_ok"):
            for label, left, right in [("luna", a, b), ("terra", b, a)]:
                entry[f"{label}_{field}"] = sum(x[field] for x in left)
                entry[f"only_{label}_{field}"] = sum(
                    x[field] and not y[field] for x, y in zip(left, right)
                )
            entry[f"neither_{field}"] = sum(
                not x[field] and not y[field] for x, y in zip(a, b)
            )
        result.append(entry)
    return result


def main(folder, output):
    rows = turns(folder, full=True)
    pilot = {r["id"] for r in csv.DictReader(SAMPLE.read_text().splitlines())}
    groups = ["total", "facil", "media", "dificil", "muito_dificil"]
    summaries, _ = summarize(rows, groups, bootstrap=False)
    cis = []
    for label, subset in [
        ("total", rows),
        ("sem_exemplo", [r for r in rows if not r["in_prompt"]]),
        ("piloto", [r for r in rows if r["id"] in pilot]),
        ("fora_piloto", [r for r in rows if r["id"] not in pilot]),
    ]:
        if label != "total":
            extra, _ = summarize(subset, ["total"], bootstrap=False)
            summaries.extend(r | {"group": label} for r in extra)
        if label in ("total", "fora_piloto"):
            cis.extend({"group": label, **v} for v in intervals(subset))
    output.mkdir(exist_ok=True, parents=True)
    for name, values in [
        ("turnos", rows),
        ("rodadas", summaries),
        ("pares", compare(rows)),
        ("intervalos", cis),
    ]:
        pairs.save(output / f"{name}.csv", values)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    main(args.folder, args.output)
