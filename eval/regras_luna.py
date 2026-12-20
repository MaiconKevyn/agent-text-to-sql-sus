"""Reproduz a política condicional sobre decisões existentes, sem API nem reparo."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from statistics import mean, median
from time import perf_counter

import duckdb

from eval import regras_semanticas
from eval.decisions_luna import BASE, digest, metadata
from eval.summarize_pairs import p95, save

PRIOR = BASE / "results/decisions_luna"
INPUT = PRIOR / "rodada_local/coleta"
OUT = BASE / "results/regras_luna"
ARMS = ("rules", "decisions", "hybrid")
NO_ALERT = {"correto", "incerto"}


def check_hash(path, expected):
    if digest(path) != expected:
        raise ValueError(f"Arquivo alterado: {path.name}")


def classify(folder):
    # Não usa mapa, rótulos ou decisões. Só o dicionário e os pedidos cegos.
    config = json.loads((PRIOR / "config.json").read_text())
    path = folder / "pedidos.jsonl"
    check_hash(path, config["requests_sha256"])
    context = metadata() + "\n\n"
    results = []
    with duckdb.connect() as con, path.open() as f:
        for line in f:
            item = json.loads(json.loads(line)["input"].removeprefix(context))
            if set(item) != {"pergunta", "sql"}:
                raise ValueError("Entrada inesperada")
            start = perf_counter()
            answer, reason = regras_semanticas.verify_sql(
                con, item["pergunta"], item["sql"]
            )
            results.append((answer, reason, round((perf_counter() - start) * 1000, 5)))
    return results


def combine(answer, choice):
    return choice if answer == "incerto" else answer


def join(folder, results):
    config = json.loads((PRIOR / "config.json").read_text())
    check_hash(folder / "mapa.json", config["mapping_sha256"])
    check_hash(
        folder / "decisoes.jsonl",
        json.loads((PRIOR / "selo.json").read_text())["decisoes.jsonl"],
    )
    mapping = json.loads((folder / "mapa.json").read_text())
    with (PRIOR / "turnos.csv").open() as f:
        baseline = {(r["id"], int(r["round"])): r for r in csv.DictReader(f)}
    if len(baseline) != 1200 or set(map(tuple, mapping)) != set(baseline):
        raise ValueError("Mapeamento incompleto")
    rows = []
    with (folder / "decisoes.jsonl").open() as events:
        for i, (key, (label, reason, ms), line) in enumerate(
            zip(mapping, results, events, strict=True)
        ):
            r = baseline[tuple(key)]
            event = json.loads(line)
            if event["pos"] != i or r["choice"] != event["choice"]:
                raise ValueError("Decisão divergente")
            rows.append(
                {
                    "id": key[0],
                    "round": key[1],
                    "group": r["group"],
                    "correct": int(r["correct"]),
                    "result_ok": int(r["result_ok"]),
                    "rules": label,
                    "check": reason,
                    "rules_ms": ms,
                    "decisions": r["choice"],
                    "hybrid": combine(label, r["choice"]),
                    "routed": int(label == "incerto"),
                }
            )
    return sorted(rows, key=lambda r: (r["id"], r["round"]))


def summarize(rows, arm, target):
    m = Counter((r[target], r[arm] not in NO_ALERT) for r in rows)
    tp, fp, fn, tn = m[0, True], m[1, True], m[0, False], m[1, False]
    return {
        "arm": arm,
        "target": target,
        "n": len(rows),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
        "uncertain": sum(r[arm] == "incerto" for r in rows),
        "precision": round(tp / (tp + fp), 6) if tp + fp else None,
        "recall": round(tp / (tp + fn), 6) if tp + fn else None,
        "fpr": round(fp / (fp + tn), 6) if fp + tn else None,
    }


def report(rows, out):
    groups = {"total": rows, "routed": [r for r in rows if r["routed"]]}
    for field in ["round", "group"]:
        for value in sorted({r[field] for r in rows}):
            groups[f"{field}={value}"] = [r for r in rows if r[field] == value]
    save(
        out / "metricas.csv",
        [
            {"sample": name, **summarize(group, arm, target)}
            for name, group in groups.items()
            for target in ("correct", "result_ok")
            for arm in ARMS
        ],
    )
    times = [r["rules_ms"] for r in rows]
    print("Regras em ms (média, mediana, p95)", mean(times), median(times), p95(times))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    files = [
        Path(regras_semanticas.__file__),
        Path(__file__),
        PRIOR / "config.json",
        PRIOR / "selo.json",
        PRIOR / "turnos.csv",
    ]
    config = {
        "duckdb": duckdb.__version__,
        "hashes": {str(p.relative_to(BASE)): digest(p) for p in files},
        "fallback": "incerto",
        "new_api_calls": 0,
    }
    (args.output / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    judgments = classify(args.input)
    rows = join(args.input, judgments)
    save(args.output / "turnos.csv", rows)
    report(rows, args.output)
