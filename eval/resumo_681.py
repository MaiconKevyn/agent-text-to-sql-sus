"""Consolida somente os registros de medição, sem novas chamadas."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import mean, median, quantiles

from eval.piloto_681 import BASE, ENDPOINTS, LABELS, agenda, carregar, digest
from eval.summarize_pairs import p95, save


def ler(pasta):
    config = json.loads((pasta / "config.json").read_text())
    for path, hash_ in config["hashes"].items():
        if digest(BASE.parent / path) != hash_:
            raise ValueError(f"Fonte alterada: {path}")
    with (pasta / "turnos.csv").open() as f:
        rows = list(csv.DictReader(f))
    plano = ((r, p, l, v) for r, p, l, ordem in agenda(carregar()) for v in ordem)
    for row, (r, p, l, v) in zip(rows, plano, strict=True):
        if (row["round"], row["id"], row["side"], row["provider"]) != (
            str(r),
            p["id"],
            l,
            v,
        ):
            raise ValueError("Rodada incompleta ou fora de ordem")
        if row["choice"] not in LABELS or (
            row["status"] != "ok" and row["choice"] != "incerto"
        ):
            raise ValueError("Veredito inválido")
        row["classe"] = p["classe"]
    return rows


def metricas(rows):
    n = len(rows)
    alertas = set(LABELS) - {"correto", "incerto"}
    tempos = [float(r["elapsed_s"]) * 1000 for r in rows]
    custos = [float(r["cost_usd"]) for r in rows if r["cost_usd"]]
    refs = [r for r in rows if r["side"] == "referencia"]
    alt = [r for r in rows if r["side"] == "alterado"]
    corretas = {(r["id"], r["round"]) for r in refs if r["choice"] == "correto"}
    aceitas = len(corretas)
    classe = sum(r["choice"] == r["classe"] for r in alt)
    detectados = sum(r["choice"] in alertas for r in alt)
    return {
        "n": n,
        "pares": sum(
            r["choice"] == r["classe"] and (r["id"], r["round"]) in corretas
            for r in alt
        ),
        "sql_exato": aceitas + classe,
        "sql_binario": aceitas + detectados,
        "aceitas": aceitas,
        "classe_exata": classe,
        "detectados": detectados,
        "falsos_alertas": sum(r["choice"] in alertas for r in refs),
        "incertos": sum(r["choice"] == "incerto" for r in rows),
        "falhas": sum(r["status"] != "ok" for r in rows),
        "media_ms": round(mean(tempos), 4),
        "mediana_ms": round(median(tempos), 4),
        "p95_ms": round(p95(tempos), 4),
        "entrada": sum(int(r["input_tokens"]) for r in rows if r["input_tokens"]),
        "saida": sum(int(r["output_tokens"]) for r in rows if r["output_tokens"]),
        "sem_custo": n - len(custos),
        "usd_conhecido": round(sum(custos), 10),
        "usd_mil": round(mean(custos) * 1000, 8) if len(custos) == n else None,
    }


def intervalos(rows):
    # Uma observação por pergunta, preservando os braços, lados e três rodadas.
    ids = sorted({r["id"] for r in rows})
    custo_completo = all(r["cost_usd"] for r in rows)
    deltas = []
    for k in ids:
        a, b = [
            metricas([r for r in rows if r["id"] == k and r["provider"] == v])
            for v in ENDPOINTS
        ]
        d = {
            "pares_pp": (b["pares"] - a["pares"]) * 100 / 3,
            "sql_exato_pp": (b["sql_exato"] - a["sql_exato"]) * 100 / 6,
            "media_ms": b["media_ms"] - a["media_ms"],
        }
        if custo_completo:
            d["usd_mil"] = b["usd_mil"] - a["usd_mil"]
        deltas.append(d)
    rng = Random(6204)
    samples = defaultdict(list)
    for _ in range(10000):
        sample = rng.choices(deltas, k=len(ids))
        for key in deltas[0]:
            samples[key].append(sum(d[key] for d in sample) / len(sample))
    for key, values in samples.items():
        q = quantiles(values, n=200, method="inclusive")
        yield {
            "metrica": key,
            "jev_menos_decisions": round(mean(d[key] for d in deltas), 8),
            "ic025": round(q[4], 8),
            "ic975": round(q[194], 8),
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path)
    pasta = parser.parse_args().pasta
    rows = ler(pasta)
    resumo = []
    for rodada in ("1", "2", "3", "total"):
        for v in ENDPOINTS:
            grupo = [
                r
                for r in rows
                if r["provider"] == v and (rodada == "total" or r["round"] == rodada)
            ]
            resumo.append({"rodada": rodada, "provedor": v, **metricas(grupo)})
    save(pasta / "metricas.csv", resumo)
    save(pasta / "intervalos.csv", list(intervalos(rows)))
