"""Piloto dirigido de modelos. Sem --executar, apenas confere as referências."""

import argparse
import csv
import json
import random
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from pathlib import Path
from threading import Lock
from unittest.mock import patch

import duckdb
import openai
import yaml

from eval import run_eval as ev
from src import llm, telemetry

ROOT = Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "eval/results/terra_luna/amostra.csv"
LUNA, TERRA = "gpt-6-luna", "gpt-6.1-terra"
MODEL = ContextVar("model")
WORKERS = 8
LIMIT = 3.0
MAX_OUTPUT = 8192


def price(model, tier, inputs, outputs, cached, writes, long_writes=0):
    if tier not in ("default", "standard") or None in (
        inputs,
        outputs,
        cached,
        writes,
        long_writes,
    ):
        raise ValueError("Uso ou tarifa ausente")
    counts = (
        inputs - cached - writes,
        cached,
        writes - long_writes,
        long_writes,
        outputs,
    )
    if min(counts) < 0 or inputs > 272000:
        raise ValueError("Uso fora do perfil curto")
    rates = {
        LUNA: (0.1, 0.01, 0.125, 0.25, 0.5),
        TERRA: (1, 0.05, 1.25, 2.5, 5),
    }
    name = next(k for k in rates if model == k or model.startswith(k + "-"))
    return sum(x * y for x, y in zip(counts, rates[name])) / 1e6


class Budget:
    """Reserva conservadora antes de cada chamada, inclusive as concorrentes."""

    def __init__(self):
        self.measured_create = telemetry.measured_create
        self.lock = Lock()
        self.committed = 0.0
        self.stopped = False

    def call(self, create, **kwargs):
        # Os parâmetros já foram preparados pelo caminho do Luna. Assim, até
        # o esforço inicial low é idêntico. Só muda o modelo enviado à API.
        model = MODEL.get()
        kwargs.update(
            model=model, max_completion_tokens=MAX_OUTPUT, service_tier="default"
        )
        size = len(json.dumps(kwargs, ensure_ascii=False).encode()) + 2048
        reserve = (2.5 * size + 5 * MAX_OUTPUT) / 1e6 * (1 if model == TERRA else 0.1)
        with self.lock:
            if self.stopped or size > 272000 or self.committed + reserve > LIMIT:
                self.stopped = True
                raise RuntimeError("Reserva indisponível")
            self.committed += reserve
        try:
            response = self.measured_create(create, **kwargs)
            usage = response.usage
            details = usage.prompt_tokens_details
            actual = price(
                response.model,
                response.service_tier,
                usage.prompt_tokens,
                usage.completion_tokens,
                details.cached_tokens,
                getattr(details, "cache_write_tokens", 0),
                getattr(
                    getattr(details, "cache_write_tokens_details", None),
                    "ttl_12h_tokens",
                    0,
                ),
            )
            if actual > reserve or not response.model.startswith(model):
                raise RuntimeError("Resposta fora do orçamento ou modelo inesperado")
            with self.lock:
                self.committed += actual - reserve
            return response
        except Exception as exc:
            with self.lock:
                self.stopped = True
            print(type(exc).__name__, getattr(exc, "code", None), flush=True)
            raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executar", type=Path, metavar="DIRETORIO_NOVO")
    output = parser.parse_args().executar
    sample = list(csv.DictReader(SAMPLE.read_text().splitlines()))
    spec = yaml.safe_load(ev.BENCHMARK.read_text())
    ev.validate_cases(spec["cases"])
    cases = {c["id"]: c for c in spec["cases"]}
    ids = [r["id"] for r in sample]
    examples = {ev.normalize(e["question"]) for e in ev.load_schema()["examples"]}
    if (
        len(set(ids)) != 40
        or len(ids) != 40
        or any(ev.normalize(cases[i]["question"]) in examples for i in ids)
    ):
        raise ValueError("Amostra inválida")
    if (ev.settings.sql_model, ev.settings.answer_model) != (LUNA, LUNA):
        raise ValueError("O piloto pressupõe a configuração padrão do Luna")
    db = ev.Database()
    try:
        population = db.run("SELECT count(*) FROM internacao").rows[0][0]
        gold = ev.references(db, [cases[i] for i in ids])
        ev.check_snapshot(spec, population, gold)
        if set(gold) != set(ids):
            raise ValueError("Referências incompletas")
        print("40 referências conferidas", flush=True)
        if not output:
            return
        output.mkdir(mode=0o700, parents=True, exist_ok=False)
        sources = [
            SAMPLE,
            ev.BENCHMARK,
            ev.SNAPSHOT,
            ev.settings.schema_file,
            Path(__file__),
            Path(ev.__file__),
            ROOT / "eval/scoring.py",
            *sorted((ROOT / "src").rglob("*.py")),
        ]
        config = {
            "commit": subprocess.check_output(
                ["git", "rev-parse", "HEAD"], text=True
            ).strip(),
            "population": population,
            "workers": WORKERS,
            "openai": openai.__version__,
            "duckdb": duckdb.__version__,
            "models": [LUNA, TERRA],
            "max_output": MAX_OUTPUT,
            "limit_usd": LIMIT,
            "hashes": {str(p.relative_to(ROOT)): ev.sha(p) for p in sources},
        }
        (output / "config.json").write_text(json.dumps(config, indent=2) + "\n")
        agent = ev.TextToSQLAgent(db=db)
        budget = Budget()
        order = ids.copy()
        random.Random(610).shuffle(order)
        first = {i: pos % 2 for pos, i in enumerate(order)}
        write_lock = Lock()

        def pair(i):
            models = [LUNA, TERRA] if (first[i] + rnd) % 2 else [TERRA, LUNA]
            for pos, model in enumerate(models):
                if budget.stopped:
                    return
                MODEL.set(model)
                rec = ev.evaluate(agent, cases[i], gold[i], examples)
                rec.update(model=model, position=pos + 1, round=rnd)
                with write_lock:
                    with (output / "relatorio.jsonl").open("a") as f:
                        print(
                            json.dumps(rec, default=ev.encode, ensure_ascii=False),
                            file=f,
                        )
                    print(
                        rnd, i, model, rec["status"], rec.get("error", ""), flush=True
                    )

        # Sem repetição silenciosa no SDK. Escopo restrito ao processo do piloto.
        client = llm.client().with_options(max_retries=0)
        with (
            patch.object(llm, "client", return_value=client),
            patch.object(telemetry, "cost", price),
            patch.object(telemetry, "measured_create", budget.call),
            ThreadPoolExecutor(WORKERS) as pool,
        ):
            for rnd in range(1, 4):
                random.Random(610 + rnd).shuffle(order)
                list(pool.map(pair, order))
                print("USD", budget.committed, flush=True)
                if budget.stopped:
                    raise RuntimeError("Piloto interrompido")
    finally:
        db.close()


if __name__ == "__main__":
    main()
