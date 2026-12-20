"""Recalcula a etapa 6.8.3 com os CSVs publicados, sem API ou microdados."""

import argparse
import csv
import json
from collections import defaultdict
from pathlib import Path
from random import Random
from statistics import quantiles

from eval.decisions_luna import BASE, LABELS, digest
from eval.pares_683 import BRACOS, agenda, pares
from eval.resumo_681 import metricas
from eval.summarize_pairs import save


def ler(pasta):
    config = json.loads((pasta / "config.json").read_text())
    for path, h in config["hashes"].items():
        if digest(BASE / path) != h:
            raise ValueError(f"Fonte alterada: {path}")
    itens = pares()
    with (BASE / "results/etapa_66/pares.csv").open() as f:
        confirmados = {r["id"] for r in csv.DictReader(f) if r["integral"] == "1"}
    plano = (
        (str(r), k, l, v)
        for r in range(1, 4)
        for k, l, ordem in agenda(itens, r)
        for v in ordem
    )
    with (pasta / "turnos.csv").open() as f:
        for row, esperado in zip(csv.DictReader(f), plano, strict=True):
            if tuple(row[k] for k in ("round", "id", "side", "provider")) != esperado:
                raise ValueError("Rodada incompleta ou fora de ordem")
            if row["choice"] not in LABELS or (
                row["status"] != "ok" and row["choice"] != "incerto"
            ):
                raise ValueError("Veredito inválido")
            k = row["id"]
            row.update(
                {
                    campo: itens[k][campo]
                    for campo in ("nivel", "classe", "familia", "exposicao")
                }
            )
            row["confirmado"] = k in confirmados
            yield row


def intervalos(rows):
    """Reamostra IDs por nível e, como sensibilidade, famílias inteiras."""
    grupos = defaultdict(list)
    for r in rows:
        grupos[r["id"], r["provider"]].append(r)
    scores = {key: metricas(g) for key, g in grupos.items()}
    ids = {r["id"]: r for r in rows}
    for unidade in ("id", "familia"):
        blocos = defaultdict(lambda: defaultdict(list))
        for k, r in ids.items():
            nivel = r["nivel"] if unidade == "id" else "todos"
            blocos[nivel][r[unidade]].append(k)
        estratos = [list(b.values()) for b in blocos.values()]
        # Uma linha por bloco, com denominador e contagens dos três braços.
        dados = [
            [
                (len(b) * 3, *(sum(scores[k, v]["pares"] for k in b) for v in BRACOS))
                for b in estrato
            ]
            for estrato in estratos
        ]
        rng = Random(6204)
        dist = defaultdict(list)
        for _ in range(10000):
            amostra = [b for g in dados for b in rng.choices(g, k=len(g))]
            n, *acertos = map(sum, zip(*amostra, strict=True))
            for i, j in ((2, 1), (2, 0), (1, 0)):
                dist[i, j].append(100 * (acertos[i] - acertos[j]) / n)
        for (i, j), valores in dist.items():
            q = quantiles(valores, n=200, method="inclusive")
            delta = sum(
                scores[k, BRACOS[i]]["pares"] - scores[k, BRACOS[j]]["pares"]
                for k in ids
            )
            yield {
                "unidade": unidade,
                "a": BRACOS[i],
                "b": BRACOS[j],
                "delta_pp": round(100 * delta / (3 * len(ids)), 4),
                "ic025": round(q[4], 4),
                "ic975": round(q[194], 4),
            }


def resumo(pasta):
    rows = list(ler(pasta))
    grupos = defaultdict(list)
    for r in rows:
        v = r["provider"]
        grupos["total", v].append(r)
        for campo in ("round", "classe", "nivel"):
            grupos[campo + "=" + r[campo], v].append(r)
        grupos["confirmados" if r["confirmado"] else "pendentes", v].append(r)
        if not r["exposicao"]:
            grupos["sem_exemplo_ou_2026", v].append(r)
    save(
        pasta / "metricas.csv",
        [
            {"grupo": nome, "provedor": v, **metricas(g)}
            for (nome, v), g in grupos.items()
        ],
    )
    save(pasta / "intervalos.csv", list(intervalos(rows)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path)
    resumo(parser.parse_args().pasta)
