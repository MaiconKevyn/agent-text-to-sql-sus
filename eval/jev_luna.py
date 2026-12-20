"""Reaplica a escolha da 6.8.1 às entradas congeladas de Decisions. Só --executar usa API."""

import argparse
import csv
import json
import os
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import httpx
from dotenv import dotenv_values

from eval.decisions_luna import BASE, SOURCE, TIMEOUT, WORKERS, body, digest, metadata
from eval.piloto_681 import JEV, JEV_USD_M, medir, pedido
from eval.regras_luna import INPUT, OUT, PRIOR, check_hash, classify, join
from eval.resumo_decisions_luna import compare


def validar():
    """Reconfere notas, referências e regras sem cobrar novas inferências."""
    for path, h in json.loads((OUT / "config.json").read_text())["hashes"].items():
        check_hash(BASE / path, h)
    compare(INPUT, SOURCE / "rodada_flex/run/relatorio.jsonl")
    with (OUT / "turnos.csv").open() as f:
        for atual, salvo in zip(
            join(INPUT, classify(INPUT)), csv.DictReader(f), strict=True
        ):
            if any(str(atual[k]) != salvo[k] for k in salvo if k != "rules_ms"):
                raise ValueError("Regras ou gabaritos divergentes")


def pedidos():
    config = json.loads((PRIOR / "config.json").read_text())
    path = INPUT / "pedidos.jsonl"
    check_hash(path, config["requests_sha256"])
    contexto = metadata()
    with path.open() as f:
        for linha in f:
            anterior = json.loads(linha)
            item = json.loads(anterior["input"].removeprefix(contexto + "\n\n"))
            if anterior != body(item, contexto):
                raise ValueError("Entrada diferente do protocolo")
            yield pedido("typesafe", item, contexto)


def executar(pasta, entradas):
    key = os.getenv("TYPESAFE_API_KEY") or dotenv_values(BASE.parent / ".env").get(
        "TYPESAFE_API_KEY"
    )
    if not key:
        raise ValueError("Configure TYPESAFE_API_KEY")
    config = {
        "base": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "inicio_utc": datetime.now(timezone.utc).isoformat(),
        "model": JEV,
        "usd_m": JEV_USD_M,
        "workers": WORKERS,
        "timeout_s": TIMEOUT,
        "retries": 0,
        "httpx": httpx.__version__,
        "hashes": {
            str(p.relative_to(BASE)): digest(p)
            for p in (
                Path(__file__),
                BASE / "piloto_681.py",
                BASE / "decisions_luna.py",
                PRIOR / "config.json",
                PRIOR / "turnos.csv",
                OUT / "turnos.csv",
            )
        },
    }
    pasta.mkdir(parents=True, exist_ok=False)
    (pasta / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    counts = Counter()
    with (
        httpx.Client(timeout=TIMEOUT) as client,
        ThreadPoolExecutor(WORKERS) as pool,
        (pasta / "turnos.csv").open("x", newline="") as f,
    ):

        def avaliar(req):
            return medir(client, "typesafe", req, key)

        for start in range(0, len(entradas), 100):
            for pos, event in enumerate(
                pool.map(avaliar, entradas[start : start + 100]), start
            ):
                row = {"pos": pos, **event}
                if not pos:
                    writer = csv.DictWriter(f, fieldnames=row, lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
                counts[event["status"]] += 1
            f.flush()
            print(pos + 1, dict(counts), flush=True)
            if not counts["ok"]:
                raise RuntimeError("Jev indisponível")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executar", type=Path, metavar="PASTA_NOVA")
    args = parser.parse_args()
    validar()
    entradas = list(pedidos())
    print(len(entradas), "entradas conferidas")
    if args.executar:
        executar(args.executar, entradas)
