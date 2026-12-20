"""Cruza a coleta fechada com as notas históricas. Não chama a API."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean, median, quantiles

import yaml

from eval.decisions_luna import BASE, LABELS, MODEL, SOURCE, body, digest, metadata
from eval.run_eval import BENCHMARK, SNAPSHOT, decode
from eval.summarize_pairs import p95, save, verify


def compare(folder, raw):
    seal = json.loads((folder / "selo.json").read_text())
    for name in ["config.json", "decisoes.jsonl"]:
        if digest(folder / name) != seal[name]:
            raise ValueError("Coleta alterada")
    config = json.loads((folder / "config.json").read_text())
    mapping, requests = folder / "mapa.json", folder / "pedidos.jsonl"
    for f, h in [(mapping, "mapping"), (requests, "requests"), (raw, "source")]:
        if digest(f) != config[h + "_sha256"]:
            raise ValueError(f"Origem alterada: {f.name}")
    for name, value in config["hashes"].items():
        if digest(BASE / name) != value:
            raise ValueError(f"Hash divergente: {name}")
    keys = [tuple(k) for k in json.loads(mapping.read_text())]
    cases = {c["id"]: c for c in yaml.safe_load(BENCHMARK.read_text())["cases"]}
    if len(keys) != 1200 or set(keys) != {(k, i) for k in cases for i in [1, 2, 3]}:
        raise ValueError("Mapeamento incompleto")
    gold = {
        k: c["rows"]
        for k, c in json.loads(SNAPSHOT.read_text(), object_hook=decode)[
            "cases"
        ].items()
    }
    with (SOURCE / "turnos.csv").open() as f:
        public = {
            (r["id"], int(r["round"])): r
            for r in csv.DictReader(f)
            if r["model"] == MODEL
        }
    records = {}
    with raw.open() as f:
        for line in f:
            r = json.loads(line, object_hook=decode)
            if r["model"] == MODEL:
                verify(cases[r["id"]], r, gold, {}, gold)
                records[r["id"], r["round"]] = r
    context = metadata()
    rows = []
    with requests.open() as prompts, (folder / "decisoes.jsonl").open() as events:
        for pos, (key, prompt, event) in enumerate(
            zip(keys, prompts, events, strict=True)
        ):
            r, ref, e = records[key], public[key], json.loads(event)
            expected = body(
                {"pergunta": r["question"], "sql": r["predicted_sql"]}, context
            )
            if (
                json.loads(prompt) != expected
                or e["pos"] != pos
                or e["choice"] not in LABELS
            ):
                raise ValueError("Candidato ou decisão divergente")
            if any(int(ref[x]) != r[x] for x in ("correct", "result_ok")):
                raise ValueError("Referência divergente")
            row = {k: ref[k] for k in ("id", "group", "in_prompt")}
            row.update(
                round=key[1],
                correct=int(r["correct"]),
                result_ok=int(r["result_ok"]),
                alert=int(e["choice"] in config["alerts"]),
            )
            row.update(
                {
                    k: e[k]
                    for k in (
                        "choice",
                        "status",
                        "confidence",
                        "elapsed_s",
                        "input_tokens",
                        "cached_tokens",
                        "cache_write_tokens",
                        "write_12h_tokens",
                        "output_tokens",
                        "cost_usd",
                    )
                }
            )
            rows.append(row)
    return sorted(rows, key=lambda r: (r["id"], r["round"]))


def metrics(rows, target):
    tp = sum(r["alert"] and not r[target] for r in rows)
    fp = sum(r["alert"] and r[target] for r in rows)
    tn = sum(r[target] for r in rows) - fp
    fn = len(rows) - tp - fp - tn
    times = [r["elapsed_s"] for r in rows]
    costs = [r["cost_usd"] for r in rows if r["cost_usd"] is not None]

    def ratio(a, b):
        return round(a / b, 6) if b else None

    return {
        "n": len(rows),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "recall": ratio(tp, tp + fn),
        "fpr": ratio(fp, fp + tn),
        "precision": ratio(tp, tp + fp),
        "uncertain": sum(r["choice"] == "incerto" for r in rows),
        "failures": sum(r["status"] != "ok" for r in rows),
        "mean_s": round(mean(times), 5),
        "median_s": round(median(times), 5),
        "p95_s": round(p95(times), 5),
        "known_usd": round(sum(costs), 10),
        "missing_cost": len(rows) - len(costs),
    }


def summaries(rows):
    cuts = {"total": rows}
    for field in ["round", "group", "in_prompt"]:
        for v in sorted({r[field] for r in rows}):
            cuts[f"{field}={v}"] = [r for r in rows if r[field] == v]
    return [
        dict(sample=name, target=t, **metrics(group, t))
        for name, group in cuts.items()
        for t in ("correct", "result_ok")
    ]


def intervals(rows):
    # Cada sorteio mantém as três rodadas de uma pergunta juntas.
    blocks = defaultdict(dict)
    for r in rows:
        counts = blocks[r["group"]].setdefault(r["id"], [0, 0, 0, 0, 0])
        counts[0] += r["alert"]
        counts[1] += r["alert"] * (1 - r["correct"])
        counts[2] += 1 - r["correct"]
        counts[3] += 1 - r["result_ok"]
        counts[4] += r["alert"] * (1 - r["result_ok"])
    groups = [list(g.values()) for g in blocks.values()]
    rng = Random(6204)
    rates = defaultdict(list)
    for _ in range(10000):
        sample = [x for g in groups for x in rng.choices(g, k=len(g))]
        alerts, hits, errors, sql, sql_hits = map(sum, zip(*sample, strict=True))
        for name, count, detected in (
            ("correct", errors, hits),
            ("result_ok", sql, sql_hits),
        ):
            if alerts:
                rates[name + "_precision"].append(detected / alerts)
            if count:
                rates[name + "_recall"].append(detected / count)
            rates[name + "_fpr"].append((alerts - detected) / (len(rows) - count))
    out = []
    for key, values in rates.items():
        q = quantiles(values, n=200, method="inclusive")
        out.append(
            {
                "metric": key,
                "n": len(values),
                "low": round(q[4], 6),
                "high": round(q[194], 6),
            }
        )
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument(
        "--origem", type=Path, default=SOURCE / "rodada_flex/run/relatorio.jsonl"
    )
    parser.add_argument("--output", type=Path, default=BASE / "results/decisions_luna")
    args = parser.parse_args()
    rows = compare(args.folder, args.origem)
    args.output.mkdir(parents=True, exist_ok=True)
    for name in ["config.json", "selo.json"]:
        (args.output / name).write_bytes((args.folder / name).read_bytes())
    save(args.output / "turnos.csv", rows)
    save(args.output / "metricas.csv", summaries(rows))
    save(args.output / "intervalos.csv", intervals(rows))
