"""Coleta pareada com seis políticas congeladas. Só --executar consulta a API."""

import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from pathlib import Path
from random import Random
from time import perf_counter

import duckdb

from eval.filtros import MODEL, TIMEOUT, body, decision, digest, dump, local
from eval.geo_pontuacao import perspective
from eval.perguntas_novas import BASE, cases, validate
from eval.reparo_filtros import SingleAttempt
from eval.revisao_pareada import execute_plan, review, system, write
from eval.scoring import normalize, score
from eval.selecao_hibrida import MODES, QUOTAS, features, plan
from eval.selecao_revisao import ALERT
from eval.summarize_pairs import read
from src import llm, telemetry
from src.agent import TextToSQLAgent, Turn
from src.config import settings
from src.db import Database

BASELINE = "52fcf370c7ab461013799723c1cf05cb013bf5c9"
OUT = BASE / "results/triagem_nova"
WORKERS = 12
SEED = 7130


def sources():
    files = [
        BASE / (m + ".py")
        for m in (
            "perguntas_novas",
            "triagem_nova",
            "selecao_hibrida",
            "selecao_revisao",
            "decisions_luna",
            "regras_semanticas",
            "reparo_filtros",
            "revisao_pareada",
            "scoring",
            "geo_pontuacao",
            "geo_referencias",
            "filtros",
            "summarize_pairs",
            "resumo_reparo_filtros",
            "resumo_revisao_pareada",
            "run_eval",
        )
    ]
    files += [
        settings.schema_file,
        BASE / "auditoria/colunas.csv",
        BASE / "rubrica_641.txt",
        *sorted((BASE.parent / "src").rglob("*.py")),
    ]
    return {str(f.relative_to(BASE.parent)): digest(f) for f in files}


def freeze(out, local_gold):
    private = out / "rodada_local"
    private.mkdir(exist_ok=True, parents=True)
    gold = private / "gold.json"
    if not local_gold:
        write(
            gold, {"source": digest(BASE / "perguntas_novas.py"), "answers": validate()}
        )
    if read(gold)["source"] != digest(BASE / "perguntas_novas.py"):
        raise ValueError("Código de referência divergente")
    panel = list(cases())
    if set(read(gold)["answers"]) != {x["id"] for x in panel} or len(panel) != 180:
        raise ValueError("Painel incompleto")
    if any(normalize(x["question"]) in normalize(system()) for x in panel):
        raise ValueError("Pergunta presente no prompt")
    template = body({"pergunta": "X", "sql": "SELECT 1", "escolha": ""})
    return {
        "baseline": BASELINE,
        "model": MODEL,
        "workers": WORKERS,
        "seed": SEED,
        "rounds": 3,
        "modes": list(MODES),
        "quotas": {k: list(v) for k, v in QUOTAS.items()},
        "ids": [x["id"] for x in panel],
        "hashes": sources(),
        "gold": digest(gold),
        "panel": sha256(dump(panel).encode()).hexdigest(),
        "prompts": sha256((system() + dump(template)).encode()).hexdigest(),
        "scoring": "Um escalar conferido pelo comparador da v3.2, texto não vazio e perspectiva nas continuações. Correções e perdas contra o original em 540 turnos. IC por família dentro de cada conjunto, 10000 réplicas. Custos com e sem geração comum.",
    }


def guard(out):
    config = read(out / "config.json")
    if config != freeze(out, True):
        raise ValueError("Congelamento divergente")
    if (settings.sql_model, settings.answer_model, settings.max_repair_attempts) != (
        MODEL,
        MODEL,
        2,
    ):
        raise ValueError("Configuração do agente divergente")


def schedule():
    result = {}
    for n in range(1, 4):
        panel = list(cases())
        Random(SEED + n).shuffle(panel)
        for c in panel:
            # v32 é a chave histórica de cota, não a origem destas perguntas.
            k = ("geo" if c["choice"] else "v32", c["id"], str(n), c["choice"], "")
            result[k] = {"pergunta": c["question"], "escolha": c["reply"]}
    return result


def initial(agent, x):
    started = perf_counter()
    history = [Turn(x["pergunta"], None, True)] if x["escolha"] else []
    with telemetry.collect() as stages:
        try:
            result = agent.ask(x["escolha"] or x["pergunta"], history)
            action = (
                "esclarecer"
                if result.clarify_geography
                else ("sql" if result.answerable else "recusar")
            )
            row = {
                "action": action,
                "predicted_sql": result.sql,
                "answer": result.answer,
                "attempts": result.attempts,
                "pred_rows": result.result.rows if result.result is not None else None,
            }
        except Exception as exc:  # noqa: BLE001 - manter o turno e registrar falha
            row = {"action": "erro", "exception": type(exc).__name__}
    return dict(row, stages=stages, elapsed_s=perf_counter() - started)


def grade(con, case, gold, row):
    g = score(case, row.copy(), gold, row.get("pred_rows"))
    ok = bool(g["result_ok"])
    if case["choice"] and ok:
        ok = perspective(con, row.get("predicted_sql")) == case["choice"]
    return int(ok and g["correct"]), int(ok)


def file(folder, k):
    return folder / f"{k[1]}_{k[2]}.json"


def batch(private, name, keys, job):
    folder = private / name
    folder.mkdir(exist_ok=True)
    seal = private / (name + "_seal.json")

    def process(k):
        path = file(folder, k)
        if not path.exists():
            write(path, job(k))
        row = read(path)
        return row.get("action", row.get("status"))

    if not seal.exists():
        counts = Counter()
        with ThreadPoolExecutor(WORKERS) as executor:
            tasks = [executor.submit(process, k) for k in keys]
            for i, future in enumerate(as_completed(tasks), 1):
                counts[future.result()] += 1
                if i % 25 == 0 or i == len(keys):
                    print(name, i, len(keys), dict(counts), flush=True)
        write(seal, {file(folder, k).name: digest(file(folder, k)) for k in keys})
    return sealed(private, name, keys)


def sealed(private, name, keys):
    folder = private / name
    if read(private / (name + "_seal.json")) != {
        file(folder, k).name: digest(file(folder, k)) for k in keys
    }:
        raise ValueError(name)
    return {k: read(file(folder, k)) for k in keys}


def eligible(questions, original):
    return {
        k: dict(questions[k], sql=row["predicted_sql"])
        for k, row in original.items()
        if row["action"] == "sql"
        and row.get("pred_rows") is not None
        and row.get("predicted_sql")
    }


def policies(items, events):
    signals = {}
    with duckdb.connect() as con:
        for k, x in items.items():
            signals[k] = (local(con, x)[0], features(con, x["sql"]))
    positive = {
        k for k, e in events.items() if e["status"] == "ok" and e["choice"] in ALERT
    }
    plans = {mode: plan(mode, signals, positive)[:2] for mode in MODES}
    if any(len(p) != 124 for p, _ in plans.values()):
        raise ValueError("Orçamento divergente")
    return signals, plans


def jobs(items, plans):
    union = set().union(*(p.keys() for p, _ in plans.values()))
    order = [k for k in items if k in union]
    Random(SEED + 4).shuffle(order)
    return order


def run(out):
    guard(out)
    d = out / "rodada_local"
    db = Database()
    try:
        agent = TextToSQLAgent(db, geography="current")
        questions = schedule()
        client = llm.client().with_options(max_retries=0, timeout=TIMEOUT)
        records = batch(d, "base", questions, lambda k: initial(agent, questions[k]))
        items = eligible(questions, records)
        events = batch(d, "decisions", items, lambda k: decision(client, items[k]))
        _, plans = policies(items, events)
        order = jobs(items, plans)
        sys = system()
        reviews = batch(d, "review", order, lambda k: review(sys, items[k], None))
        single = SingleAttempt(db)
        changes = [k for k, r in reviews.items() if r["action"] == "revise"]
        batch(
            d,
            "execution",
            changes,
            lambda k: execute_plan(single, items[k], reviews[k]["plan"]),
        )
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, nargs="?", default=OUT)
    parser.add_argument("--executar", action="store_true")
    args = parser.parse_args()
    if args.executar:
        run(args.out)
    else:
        cfg = args.out / "config.json"
        if cfg.exists():
            guard(args.out)
        else:
            config = freeze(args.out, False)
            with cfg.open("x") as f:
                print(json.dumps(config, ensure_ascii=False, indent=2), file=f)
