"""Compara alertas nas mesmas gerações do Luna, sem API nem acesso ao banco."""

import argparse
import csv
import json
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import mean, median, quantiles

from eval.decisions_luna import BASE, LABELS, SEED, dump
from eval.regras_luna import NO_ALERT, OUT, PRIOR, check_hash, combine, summarize
from eval.summarize_pairs import p95, save


def eventos(pasta):
    with (pasta / "turnos.csv").open() as f:
        return list(csv.DictReader(f))


def chave(r):
    return r["id"], int(r["round"])


def parear(pasta):
    for path, h in json.loads((pasta / "config.json").read_text())["hashes"].items():
        check_hash(BASE / path, h)
    decisions = {chave(r): r for r in eventos(PRIOR)}
    regras = {chave(r): r for r in eventos(OUT)}
    # Reconstrói a ordem cega a partir dos IDs públicos e confere o selo original.
    ordem = sorted(decisions)
    Random(SEED).shuffle(ordem)
    selo = json.loads((PRIOR / "config.json").read_text())["mapping_sha256"]
    if (
        sha256(dump(ordem).encode()).hexdigest() != selo
        or regras.keys() != decisions.keys()
    ):
        raise ValueError("Mapeamento divergente")
    for i, (key, e) in enumerate(zip(ordem, eventos(pasta), strict=True)):
        if (
            int(e["pos"]) != i
            or e["choice"] not in LABELS
            or (e["status"] != "ok" and e["choice"] != "incerto")
        ):
            raise ValueError(f"Evento inválido na posição {i}")
        r = regras[key]
        r["jev"] = e["choice"]
        r["hybrid_jev"] = combine(r["rules"], r["jev"])
        for campo in ("correct", "result_ok", "routed"):
            r[campo] = int(r[campo])
    return list(regras.values())


def desempenho(arm, dados):
    local = arm == "rules"
    ms = [
        float(r["rules_ms"]) if local else 1000 * float(r["elapsed_s"]) for r in dados
    ]
    custos = (
        [0.0] * len(ms)
        if local
        else [float(r["cost_usd"]) for r in dados if r["cost_usd"]]
    )
    return {
        "arm": arm,
        "n": len(ms),
        "mean_ms": round(mean(ms), 4),
        "median_ms": round(median(ms), 4),
        "p95_ms": round(p95(ms), 4),
        "failures": sum(r.get("status", "ok") != "ok" for r in dados),
        "input_tokens": sum(int(r.get("input_tokens") or 0) for r in dados),
        "output_tokens": sum(int(r.get("output_tokens") or 0) for r in dados),
        "missing_cost": len(ms) - len(custos),
        "known_usd": round(sum(custos), 9) if custos else None,
        "usd_1000": round(1000 * mean(custos), 7) if custos else None,
    }


def intervalos(rows):
    """Diferenças pareadas em pontos percentuais. Unidade de sorteio = pergunta."""
    grupos = defaultdict(dict)
    for r in rows:
        bloco = grupos[r["group"]].setdefault(r["id"], [0] * 5)
        ok = r["correct"]
        bloco[0] += ok
        for i, arm in enumerate(("rules", "decisions")):
            delta = int(r["jev"] not in NO_ALERT) - int(r[arm] not in NO_ALERT)
            bloco[1 + 2 * i + ok] += delta
    rng = Random(6204)
    taxas = defaultdict(list)
    pools = [list(g.values()) for g in grupos.values()]
    for _ in range(10000):
        amostra = [b for g in pools for b in rng.choices(g, k=len(g))]
        ok, *d = map(sum, zip(*amostra, strict=True))
        for arm, tp, fp in (("rules", *d[:2]), ("decisions", *d[2:])):
            taxas[arm, "accuracy"].append(100 * (tp - fp) / len(rows))
            if ok:
                taxas[arm, "fpr"].append(100 * fp / ok)
            if ok < len(rows):
                taxas[arm, "recall"].append(100 * tp / (len(rows) - ok))
    for (arm, metric), values in taxas.items():
        q = quantiles(values, n=200, method="inclusive")
        yield {
            "jev_minus": arm,
            "metric": metric,
            "n": len(values),
            "low_pp": round(q[4], 3),
            "high_pp": round(q[194], 3),
        }


def report(pasta):
    rows = parear(pasta)
    grupos = {"total": rows, "routed": [r for r in rows if r["routed"]]}
    for i in "123":
        grupos[f"round={i}"] = [r for r in rows if r["round"] == i]
    metricas = []
    for nome, grupo in grupos.items():
        for target in ("correct", "result_ok"):
            for arm in ("rules", "decisions", "jev", "hybrid", "hybrid_jev"):
                m = summarize(grupo, arm, target)
                metricas.append(
                    dict(
                        sample=nome,
                        **m,
                        accuracy=round((m["tp"] + m["tn"]) / m["n"], 6),
                    )
                )
    save(pasta / "metricas.csv", metricas)
    save(
        pasta / "desempenho.csv",
        [
            desempenho(arm, eventos(path))
            for arm, path in (("rules", OUT), ("decisions", PRIOR), ("jev", pasta))
        ],
    )
    save(pasta / "intervalos.csv", list(intervalos(rows)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path)
    report(parser.parse_args().pasta)
