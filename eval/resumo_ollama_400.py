"""Confere as três rodadas locais e calcula métricas sem consultar os modelos."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import mean, median, stdev

import yaml

from eval import run_eval as ev
from eval.summarize_pairs import p95, save
from eval.terra_luna_400 import SEEDS, schedule

OUTCOMES = ("action_ok", "sql_executed", "result_ok", "correct")
COUNTS = ("calls", "generation", "repair", "synthesis", "decisions")
TOKENS = ("prompt_eval_count", "eval_count")


# Perguntas literais do arquivo público DAG, revisão 6685ad5 (ver QWEN35_400.md).
CBMS_2026 = {
    f"gt_gt{i:03d}"
    for i in (
        5,
        15,
        22,
        23,
        26,
        31,
        32,
        33,
        34,
        35,
        36,
        41,
        50,
        54,
        57,
        58,
        59,
        60,
        61,
        63,
        64,
        70,
        94,
        95,
        96,
        97,
        110,
        111,
    )
}


def check(rows, cases):
    if len(rows) != len(cases) * len(SEEDS):
        raise ValueError("Rodadas incompletas ou linhas adicionais")
    for index, (row, (rnd, key, _)) in enumerate(
        zip(rows, schedule(cases), strict=True)
    ):
        position = index % len(cases) + 1
        if (row["id"], row["round"], row["position"], row["group"]) != (
            key,
            rnd,
            position,
            cases[key]["difficulty"],
        ):
            raise ValueError(f"Ordem ou dificuldade divergente em {rnd}/{position}")
        if (
            row["generation"] != 1
            or row["decisions"] != 0
            or row["calls"] != 1 + row["repair"] + row["synthesis"]
            or row["repair"] not in (0, 1, 2)
            or row["synthesis"] not in (0, 1)
        ):
            raise ValueError(f"Chamadas divergentes em {rnd}/{position}")
        if not (
            1
            >= row["action_ok"]
            >= row["sql_executed"]
            >= row["result_ok"]
            >= row["correct"]
            >= 0
            and row["correct"] == (row["status"] == "OK")
            and row["action_ok"] == (row["action"] == "sql")
        ):
            raise ValueError(f"Pontuação inconsistente em {rnd}/{position}")


def summary(group, rnd, rows):
    times = [r["elapsed_s"] for r in rows]
    result = {"group": group, "round": rnd, "runs": len(rows)}
    for key in (*OUTCOMES, *COUNTS):
        result[key] = sum(r[key] for r in rows)
    for action in ("recusar", "esclarecer", "erro"):
        result[action] = sum(r["action"] == action for r in rows)
    for key in TOKENS:
        counts = [r[key] for r in rows]
        result[key] = sum(counts) if None not in counts else None
    result.update(
        mean_s=round(mean(times), 6),
        median_s=round(median(times), 6),
        p95_s=round(p95(times), 6),
        usd_per_1000=None,
    )
    return result


def rates(group, rounds):
    result = {"group": group, "n": rounds[0]["runs"], "K": len(rounds)}
    for key in OUTCOMES:
        values = [100 * r[key] / r["runs"] for r in rounds]
        result[key + "_mean_pct"] = round(mean(values), 6)
        result[key + "_sd_pp"] = round(stdev(values), 6)
    return result


def main(folder):
    config = json.loads((folder / "config.json").read_text())
    spec = yaml.safe_load(ev.BENCHMARK.read_text())
    cases = {c["id"]: c for c in spec["cases"]}
    if (
        config["round_seeds"] != SEEDS
        or config["benchmark"] != spec["version"]
        or config["population"] != 211824495
        or Counter(c["difficulty"] for c in cases.values())
        != {d: 100 for d in ev.LEVELS}
        or any(
            config["hashes"]["eval/" + p.name] != ev.sha(p)
            for p in (ev.BENCHMARK, ev.SNAPSHOT)
        )
    ):
        raise ValueError("Conjunto ou configuração inesperados")
    with (folder / "turnos.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    for r in rows:
        for field in ("round", "position", "in_prompt", *OUTCOMES, *COUNTS, *TOKENS):
            r[field] = int(r[field]) if r[field] else None
        r["elapsed_s"] = float(r["elapsed_s"])
    check(rows, cases)
    subsets = {"total": rows}
    for level in ev.LEVELS:
        subsets[level] = [r for r in rows if r["group"] == level]
    for group, new in (("etapa_54", True), ("herdadas", False)):
        subsets[group] = [
            r for r in rows if (cases[r["id"]]["source"] == "etapa_54") == new
        ]
    subsets["sem_exemplo"] = [r for r in rows if not r["in_prompt"]]
    subsets["sem_exemplo_e_2026"] = [
        r for r in subsets["sem_exemplo"] if r["id"] not in CBMS_2026
    ]
    if (len(subsets["sem_exemplo"]), len(subsets["sem_exemplo_e_2026"])) != (
        399 * len(SEEDS),
        371 * len(SEEDS),
    ):
        raise ValueError("Sobreposição inesperada")
    summaries, stats = [], []
    for group, subset in subsets.items():
        rounds = [
            summary(group, rnd, [r for r in subset if r["round"] == rnd])
            for rnd in range(1, len(SEEDS) + 1)
        ]
        summaries.extend([summary(group, 0, subset), *rounds])
        stats.append(rates(group, rounds))
    save(folder / "rodadas.csv", summaries)
    save(folder / "taxas.csv", stats)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
