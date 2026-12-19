"""Compara somente o roteamento dos painéis. --executar faz chamadas pagas."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import json
from pathlib import Path
from random import Random
from time import perf_counter

from eval.paired import order
from eval.run_eval import sha
from eval.scoring import normalize
from eval.summarize_pairs import intervals, p95, save
from src import llm, telemetry
from src.config import ROOT, settings
from src.paineis import rotear

CASOS = Path(__file__).with_suffix(".csv")
PASTA = ROOT / "eval/results/etapa_31"


def casos():
    with CASOS.open(encoding="utf-8") as f:
        lote = list(csv.DictReader(f))
    contagem = Counter((c["grupo"], c["esperado"]) for c in lote)
    if contagem != {
        (g, a): n
        for g, n in [("calibracao", 10), ("controle", 20)]
        for a in rotear.MOTIVOS
    }:
        raise ValueError("Esperava 10 casos de calibração e 20 de controle por classe")
    for campo in ("id", "pedido"):
        valores = {normalize(c[campo]) for c in lote}
        if len(valores) != len(lote) or "" in valores:
            raise ValueError(f"{campo} repetido ou ausente")
    return lote


def medir(pedido, lado):
    with telemetry.collect() as eventos:
        inicio = perf_counter()
        alvo, motivo = rotear.rotear(pedido, usar_decisions=lado == "B")
        tempo = perf_counter() - inicio
    if not eventos or (lado == "B" and eventos[0]["stage"] != "decisions"):
        raise ValueError("Roteador sem telemetria")
    return dict(alvo=alvo, motivo=motivo, elapsed_s=tempo, eventos=eventos)


def executar(pasta, lote):
    if settings.sql_model != "gpt-6-luna":
        raise ValueError("Esta comparação exige gpt-6-luna nas duas versões")
    pasta.mkdir(parents=True, exist_ok=True)
    arquivos = [
        CASOS,
        Path(__file__),
        Path(rotear.__file__),
        Path(llm.__file__),
        Path(telemetry.__file__),
    ]
    meta = dict(
        model=settings.sql_model,
        workers=4,
        threshold=rotear.CONFIANCA_MINIMA,
        hashes={str(p.relative_to(ROOT)): sha(p) for p in arquivos},
    )
    with (pasta / "config.json").open("x") as f:
        json.dump(meta, f, indent=2)
        f.write("\n")
    llm.client()  # o mesmo cliente e pool de conexões nos dois lados
    with (
        ThreadPoolExecutor(meta["workers"]) as pool,
        (pasta / "pares.jsonl").open("x") as f,
    ):
        for n in range(3):

            def par(item):
                i, caso = item
                ordem = order(i, n)
                registro = dict(id=caso["id"], round=n + 1, order=ordem)
                for lado in ordem:
                    registro[lado] = medir(caso["pedido"], lado)
                return registro

            itens = list(enumerate(lote))
            Random(310 + n).shuffle(itens)
            for i, registro in enumerate(pool.map(par, itens), 1):
                print(json.dumps(registro, ensure_ascii=False), file=f, flush=True)
                if i % 10 == 0:
                    print(f"Rodada {n + 1}: {i}/{len(lote)}", flush=True)


def resumir(pasta, lote):
    from statistics import median

    meta = json.loads((pasta / "config.json").read_text())
    if sha(CASOS) != meta["hashes"]["eval/painel_31.csv"]:
        raise ValueError("Conjunto alterado")
    pares = [json.loads(l) for l in (pasta / "pares.jsonl").read_text().splitlines()]
    verificar = {
        (c["id"], n + 1, order(i, n)): c for n in range(3) for i, c in enumerate(lote)
    }
    turnos = []
    for par in pares:
        caso = verificar.pop((par["id"], par["round"], par["order"]))
        for lado in "AB":
            r = par[lado]
            ev = r["eventos"]
            dm = ev[0] if lado == "B" else {}
            turno = dict(
                **caso,
                round=par["round"],
                order=par["order"],
                side=lado,
                alvo=r["alvo"],
                correct=int(r["alvo"] == caso["esperado"]),
                motivo_ok=int(bool(r["motivo"].strip()) and len(r["motivo"]) <= 160),
                escolha=dm.get("choice"),
                confianca=dm.get("confidence"),
                fallback=int(lado == "B" and len(ev) > 1),
                calls=len(ev),
                elapsed_s=r["elapsed_s"],
            )
            for k in (
                "input_tokens",
                "output_tokens",
                "cached_tokens",
                "cache_write_tokens",
                "cost_usd",
            ):
                turno[k] = (
                    sum(e[k] for e in ev) if all(e[k] is not None for e in ev) else None
                )
            turnos.append(turno)
    if verificar:
        raise ValueError("Há pares incompletos")
    save(pasta / "turnos.csv", turnos)
    rodadas = []
    for grupo in ("controle", "calibracao", "todos"):
        recorte = [t for t in turnos if grupo == "todos" or t["grupo"] == grupo]
        for n in (1, 2, 3, "total"):
            for lado in "AB":
                rows = [
                    t
                    for t in recorte
                    if t["side"] == lado and n in ("total", t["round"])
                ]
                tempos = [t["elapsed_s"] for t in rows]
                resumo = dict(
                    grupo=grupo,
                    round=n,
                    side=lado,
                    n=len(rows),
                    median_s=median(tempos),
                    p95_s=p95(tempos),
                    missing_cost=sum(t["cost_usd"] is None for t in rows),
                )
                for k in (
                    "correct",
                    "motivo_ok",
                    "fallback",
                    "calls",
                    "input_tokens",
                    "output_tokens",
                    "cached_tokens",
                    "cache_write_tokens",
                    "cost_usd",
                ):
                    resumo[k] = (
                        sum(t[k] for t in rows)
                        if all(t[k] is not None for t in rows)
                        else None
                    )
                rodadas.append(resumo)
        if grupo == "controle":
            save(pasta / "intervalos.csv", intervals(recorte))
    save(pasta / "rodadas.csv", rodadas)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executar", action="store_true")
    parser.add_argument("--output", type=Path, default=PASTA)
    args = parser.parse_args()
    lote = casos()
    if args.executar:
        executar(args.output, lote)
    resumir(args.output, lote)
