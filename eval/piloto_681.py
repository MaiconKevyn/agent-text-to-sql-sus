"""Jev e Decisions sobre os 32 pares sintéticos da etapa 6.4.1. Só --executar usa APIs."""

import argparse
import csv
import json
import os
import random
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

import httpx
from dotenv import dotenv_values

from eval.decisions_luna import (
    BASE,
    LABELS,
    MODEL,
    QUESTION,
    TIMEOUT,
    body,
    digest,
    metadata,
    read_choice,
)
from eval.piloto_641 import LADOS, PARES, RUBRICA, carregar, validar
from src import telemetry

JEV = "jev-1.16.0"
JEV_USD_M = 0.042  # preço de lista, sem créditos ou promoção temporária
SEED = 681
ENDPOINTS = {
    "openai": "https://api.openai.com/v1/decisions",
    "typesafe": "https://api.typesafe.ai/v1/systemone",
}


def agenda(pares):
    """Um lado por bloco. Inverta o primeiro provedor a cada rodada e entre lados."""
    rng = random.Random(SEED)
    indices = rng.sample(range(len(pares)), len(pares))
    for rodada in (1, 2, 3):
        for bloco in (0, 1):
            for i in rng.sample(indices, len(indices)):
                lado = LADOS[(indices.index(i) % 2 + bloco + rodada - 1) % 2]
                ordem = list(ENDPOINTS)
                if (indices.index(i) // 2 + bloco) % 2:
                    ordem.reverse()
                yield rodada, pares[i], lado, ordem


def pedido(provedor, item, contexto):
    req = body(item, contexto)
    if provedor == "openai":
        return req
    return {
        "state": req["input"],
        "model": JEV,
        "questions": {
            "veredito": {
                "type": "choice",
                "instructions": QUESTION["instructions"],
                "criteria": LABELS,
            }
        },
    }


def medir(client, provedor, req, key):
    inicio = perf_counter()
    dados = {}
    escolha, status = "incerto", "ok"
    try:
        resp = client.post(
            ENDPOINTS[provedor], json=req, headers={"Authorization": "Bearer " + key}
        )
        resp.raise_for_status()
        dados = resp.json()
        if dados["model"] != req["model"]:
            raise ValueError("Modelo inesperado")
        if provedor == "openai":
            escolha, _ = read_choice(dados)
        else:
            resposta = dados["answers"]["veredito"]
            if resposta["type"] != "choice" or resposta["choice"] not in LABELS:
                raise ValueError("Escolha inválida")
            escolha = resposta["choice"]
    except httpx.TimeoutException:
        status = "timeout"
    except httpx.HTTPStatusError as exc:
        status = f"http_{exc.response.status_code}"
    except httpx.RequestError:
        status = "conexao"
    except (KeyError, ValueError, TypeError, AttributeError):
        status = "invalido"
    elapsed = perf_counter() - inicio
    if elapsed > TIMEOUT and status == "ok":
        status, escolha = "timeout", "incerto"
    if not isinstance(dados, dict) or dados.get("model") != req["model"]:
        dados = {}
    usage = dados.get("usage") or {}
    tokens = usage.get("input_tokens")
    if provedor == "openai":
        with telemetry.collect() as events:
            telemetry.record_decision(dados, inicio, escolha, None)
        custo = events[0]["cost_usd"]
    else:
        custo = None if tokens is None else tokens * JEV_USD_M / 1_000_000
    details = usage.get("input_tokens_details") or {}
    return {
        "choice": escolha,
        "status": status,
        "elapsed_s": round(elapsed, 6),
        "input_tokens": tokens,
        "output_tokens": usage.get("output_tokens"),
        "cached_tokens": details.get("cached_tokens"),
        "cache_write_tokens": details.get("cache_write_tokens"),
        "cost_usd": round(custo, 12) if custo is not None else None,
    }


def executar(pares, pasta):
    env = {**dotenv_values(BASE.parent / ".env"), **os.environ}
    keys = {p: env.get(p.upper() + "_API_KEY") for p in ENDPOINTS}
    if not all(keys.values()):
        raise ValueError("Configure OPENAI_API_KEY e TYPESAFE_API_KEY")
    contexto = metadata()
    config = {
        "base": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "inicio_utc": datetime.now(timezone.utc).isoformat(),
        "seed": SEED,
        "models": [MODEL, JEV],
        "endpoints": ENDPOINTS,
        "timeout_s": TIMEOUT,
        "httpx": httpx.__version__,
        "workers": 1,
        "retries": 0,
        "jev_usd_m": JEV_USD_M,
        "hashes": {
            str(p.relative_to(BASE.parent)): digest(p)
            for p in (
                PARES,
                RUBRICA,
                BASE / "auditoria/colunas.csv",
                BASE / "decisions_luna.py",
                BASE / "piloto_641.py",
                Path(__file__),
                BASE.parent / "src/telemetry.py",
            )
        },
    }
    pasta.mkdir(parents=True, exist_ok=False)
    (pasta / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    with (
        httpx.Client(timeout=TIMEOUT) as client,
        (pasta / "turnos.csv").open("x", newline="") as out,
    ):
        n = 0
        for rodada, par, lado, ordem in agenda(pares):
            item = {"pergunta": par["pergunta"], "sql": par[lado]}
            for provedor in ordem:
                evento = medir(
                    client, provedor, pedido(provedor, item, contexto), keys[provedor]
                )
                row = dict(
                    round=rodada, id=par["id"], side=lado, provider=provedor, **evento
                )
                if not n:
                    writer = csv.DictWriter(out, fieldnames=row, lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
                out.flush()
                n += 1
                if evento["status"] in (
                    "http_400",
                    "http_401",
                    "http_402",
                    "http_403",
                    "http_404",
                    "http_422",
                ):
                    raise RuntimeError(f"{provedor} {evento['status']}")
                if n % 32 == 0:
                    print(n, "de 384", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executar", type=Path, metavar="PASTA_NOVA")
    args = parser.parse_args()
    if (
        digest(PARES)
        != json.loads((BASE / "results/etapa_641/config.json").read_text())[
            "coleta_sha256"
        ][PARES.name]
    ):
        raise ValueError("Pares diferentes da coleta 6.4.1")
    pares = carregar()
    validar(pares)
    if args.executar:
        executar(pares, args.executar)
