"""Três rodadas nos 372 pares de desenvolvimento. Só --executar chama as APIs."""

import argparse
import csv
import json
import os
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import partial
from itertools import permutations
from pathlib import Path
from random import Random
from time import perf_counter

import duckdb
import httpx
from dotenv import dotenv_values

from eval.decisions_luna import BASE, MODEL, TIMEOUT, WORKERS, digest, metadata
from eval.piloto_681 import ENDPOINTS, JEV, JEV_USD_M, medir, pedido
from eval.regras_semanticas import verify_sql
from eval.revisao_65 import LADOS, pares

BRACOS = ("rules", *ENDPOINTS)
SEMENTES = (6201, 6202, 6203)


def agenda(itens, rodada):
    """Equilibra lado inicial e as seis ordens. Cada braço passa por todas as posições."""
    ids = list(itens)
    Random(SEMENTES[0]).shuffle(ids)
    ordens = list(permutations(BRACOS))
    rng = Random(SEMENTES[rodada - 1])
    for bloco in range(2):
        for i in rng.sample(range(len(ids)), len(ids)):
            lado = (i + bloco + rodada - 1) % 2
            ordem = ordens[(i // 2) % 6]
            inicio = (rodada - 1 + lado) % 3
            yield ids[i], LADOS[lado], ordem[inicio:] + ordem[:inicio]


def local(con, item):
    inicio = perf_counter()
    escolha, _ = verify_sql(con, item["pergunta"], item["sql"])
    return {
        "choice": escolha,
        "status": "ok",
        "elapsed_s": round(perf_counter() - inicio, 8),
        "input_tokens": 0,
        "output_tokens": 0,
        "cached_tokens": 0,
        "cache_write_tokens": 0,
        "cost_usd": 0,
    }


def avaliar(tarefa, *, itens, rodada, db, client, contexto, keys):
    k, lado, ordem = tarefa
    item = {"pergunta": itens[k]["pergunta"], "sql": itens[k][lado]}
    linhas = []
    for v in ordem:
        if v == "rules":
            with db.cursor() as con:
                evento = local(con, item)
        else:
            evento = medir(client, v, pedido(v, item, contexto), keys[v])
        linhas.append(
            {
                "round": rodada,
                "id": k,
                "side": lado,
                "provider": v,
                **evento,
            }
        )
    return linhas


def executar(itens, pasta):
    env = {**dotenv_values(BASE.parent / ".env"), **os.environ}
    keys = {p: env.get(p.upper() + "_API_KEY") for p in ENDPOINTS}
    if not all(keys.values()):
        raise ValueError("Configure OPENAI_API_KEY e TYPESAFE_API_KEY")
    contexto = metadata()
    fontes = (
        "pares_63.yaml",
        "sihrd9_v31.yaml",
        "gold_v31.json",
        "rubrica_641.txt",
        "auditoria/colunas.csv",
        "revisao_65.py",
        "regras_semanticas.py",
        "decisions_luna.py",
        "piloto_681.py",
        "pares_683.py",
        "results/etapa_66/pares.csv",
        "../src/telemetry.py",
        "../src/db.py",
    )
    config = {
        "base": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "inicio_utc": datetime.now(timezone.utc).isoformat(),
        "seeds": SEMENTES,
        "models": [MODEL, JEV],
        "endpoints": ENDPOINTS,
        "timeout_s": TIMEOUT,
        "workers": WORKERS,
        "retries": 0,
        "httpx": httpx.__version__,
        "duckdb": duckdb.__version__,
        "jev_usd_m": JEV_USD_M,
        "hashes": {name: digest(BASE / name) for name in fontes},
    }
    pasta.mkdir(parents=True, exist_ok=False)
    (pasta / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    with (pasta / "turnos.csv").open("x", newline="") as out:
        writer = None
        for rodada in range(1, 4):
            contagem = Counter()
            with (
                duckdb.connect() as db,
                httpx.Client(timeout=TIMEOUT) as client,
                ThreadPoolExecutor(WORKERS) as pool,
            ):
                worker = partial(
                    avaliar,
                    itens=itens,
                    rodada=rodada,
                    db=db,
                    client=client,
                    contexto=contexto,
                    keys=keys,
                )
                tarefas = list(agenda(itens, rodada))
                for start in range(0, len(tarefas), 93):
                    for linhas in pool.map(worker, tarefas[start : start + 93]):
                        for row in linhas:
                            if writer is None:
                                writer = csv.DictWriter(
                                    out, fieldnames=row, lineterminator="\n"
                                )
                                writer.writeheader()
                            writer.writerow(row)
                            contagem[row["provider"], row["status"]] += 1
                    out.flush()
                    print(rodada, start + 93, dict(contagem), flush=True)
                    if any(not contagem[v, "ok"] for v in ENDPOINTS):
                        raise RuntimeError("Provedor indisponível")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executar", type=Path, metavar="PASTA_NOVA")
    args = parser.parse_args()
    itens = pares()
    print(len(itens), "pares conferidos")
    if args.executar:
        executar(itens, args.executar)
