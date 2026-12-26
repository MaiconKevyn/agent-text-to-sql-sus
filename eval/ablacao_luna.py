"""Ablação v3.2. Sem --executar valida as referências e congela o protocolo."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random
from threading import Event
from time import perf_counter
from unittest.mock import patch

import duckdb
import openai
import yaml

from eval import run_eval as ev
from eval import terra_luna_400 as protocol
from eval.filtros import MODEL, TIMEOUT, decision, local
from eval.reparo_filtros import SingleAttempt
from eval.revisao_pareada import execute_plan, review, system, write
from eval.selecao_hibrida import QUOTAS, features, plan
from eval.selecao_revisao import ALERT
from eval.summarize_pairs import read
from eval.terra_luna_400 import RETRIES, SEEDS, flex_request, validate
from eval.triagem_nova import initial, sources
from src import llm, telemetry

OUT = Path(__file__).resolve().parent / "results/ablacao_luna"
BASELINE = "ce1e13e07c5d8839b1261dab558999f017d5d032"
ARMS = "ABC"
WORKERS = 12
LIMITS = {"v32": QUOTAS["v32"]}


def schedule(ids):
    order = sorted(ids)
    Random(6200).shuffle(order)
    start = {i: n % 3 for n, i in enumerate(order)}
    for rnd, seed in enumerate(SEEDS, 1):
        order = sorted(ids)
        Random(seed).shuffle(order)
        for i in order:
            pos = (start[i] + rnd - 1) % 3
            yield rnd, i, ARMS[pos:] + ARMS[:pos]


def config(cases, population):
    s = ev.settings
    if (s.sql_model, s.answer_model, s.max_repair_attempts) != (MODEL, MODEL, 2):
        raise ValueError("Modelo ou limite de reparos divergente")
    if any(x.get("history") for x in cases.values()):
        raise ValueError("Perguntas isoladas apenas")
    examples = {ev.normalize(e["question"]) for e in ev.load_schema()["examples"]}
    hashes = sources() | protocol.sources()
    for name in ("ablacao_luna.py", "ABLACAO_PROTOCOLO.md"):
        hashes["eval/" + name] = ev.sha(OUT.parents[1] / name)
    return {
        "baseline": BASELINE,
        "model": MODEL,
        "tier": "default",
        "workers": WORKERS,
        "max_output": protocol.MAX_OUTPUT,
        "openai": openai.__version__,
        "duckdb": duckdb.__version__,
        "population": population,
        "geography": "current",
        "max_repairs": 2,
        "timeout_s": s.query_timeout_s,
        "default_limit": s.default_limit,
        "max_rows": s.max_rows_to_llm,
        "optional_checks": False,
        "seeds": SEEDS,
        "arms": list(ARMS),
        "quotas": list(LIMITS["v32"]),
        "decision_timeout_s": TIMEOUT,
        "overlap": [
            i for i, c in cases.items() if ev.normalize(c["question"]) in examples
        ],
        "hashes": hashes,
    }


def load_or_run(folder, key, job):
    path = folder / ("_".join(map(str, key)) + ".json")
    if not path.exists():
        if job is None:
            raise ValueError(f"Registro ausente {path.name}")
        protocol.MODEL.set(MODEL)
        RETRIES.set([])
        row = job()
        row["retries"] = RETRIES.get()
        write(path, row)
    row = read(path)
    if row.get("exception") in {
        "AuthenticationError",
        "BadRequestError",
        "NotFoundError",
        "PermissionDeniedError",
        "APIConnectionError",
    } or row.get("status") in {"http_401", "http_403", "http_404", "conexao"}:
        raise RuntimeError((path.name, row.get("exception", row.get("status"))))
    for stage in row.get("stages", [row] if "model" in row else []):
        if "model" in stage and (
            not stage["model"].startswith(MODEL)
            or stage["tier"] not in ("default", "standard", None)
        ):
            raise ValueError("Modelo ou tarifa divergente")
    return row


def seal(folder, execute):
    path = folder.with_suffix(".json")
    hashes = {p.name: ev.sha(p) for p in sorted(folder.glob("*.json"))}
    if execute and not path.exists():
        write(path, hashes)
    if hashes != read(path):
        raise ValueError(f"Coleta divergente em {folder}")


def select(signals, events):
    positive = {
        k for k, e in events.items() if e["status"] == "ok" and e["choice"] in ALERT
    }
    picks = {}
    for arm, mode in (("B", "structure"), ("C", "hybrid")):
        pick, calls, _ = plan(mode, signals[arm], positive, quotas=LIMITS)
        if calls != (set(events) if arm == "C" else set()):
            raise ValueError("Pareceres divergentes")
        picks[arm] = pick
    return picks


def collect(out, cases, db=None):
    execute = db is not None
    private = out / "rodada_local"
    folders = [private / name for name in ("base", "signals", "decisions", "reviews")]
    base, signals, events, reviews = folders
    if execute:
        for folder in folders:
            folder.mkdir(parents=True, exist_ok=True, mode=0o700)
        opts = {
            "geography": "current",
            "semantic_planning": False,
            "semantic_check": False,
            "granularity_check": False,
        }
        agent = ev.TextToSQLAgent(db, **opts)
        single = SingleAttempt(db, **opts)
        client = llm.client().with_options(max_retries=0, timeout=TIMEOUT)
        sys = system()

    stop = Event()

    def run(folder, key, job):
        if stop.is_set():
            raise RuntimeError("Coleta interrompida")
        try:
            return load_or_run(folder, key, job if execute else None)
        except Exception:
            stop.set()
            raise

    def triple(task):
        rnd, i, order = task
        x = {"pergunta": cases[i]["question"], "escolha": ""}
        return {
            (arm, rnd, i): run(base, (arm, rnd, i), lambda: initial(agent, x))
            for arm in order
        }

    def revise(key):
        x = items[key]
        r = review(sys, x, None)
        if r["action"] == "revise":
            r["execution"] = execute_plan(single, x, r["plan"])
        return r

    tasks = list(schedule(cases))
    records = {}
    items = {}
    flags = {"B": {}, "C": {}}
    with ThreadPoolExecutor(WORKERS) as pool:
        for rnd in range(1, 4):
            for n, result in enumerate(
                pool.map(triple, [t for t in tasks if t[0] == rnd]), 1
            ):
                records.update(result)
                if execute and n % 25 == 0:
                    print("base", rnd, n * 3, flush=True)
        seal(base, execute)
        with duckdb.connect() as con:

            def inspect(x):
                start = perf_counter()
                rule = local(con, x)[0]
                risk = features(con, x["sql"])
                return {"rule": rule, "risk": risk, "elapsed_s": perf_counter() - start}

            for (arm, rnd, i), r in records.items():
                if (
                    arm == "A"
                    or r["action"] != "sql"
                    or not r.get("predicted_sql")
                    or r.get("pred_rows") is None
                ):
                    continue
                k = ("v32", i, str(rnd), "", "")
                x = {
                    "pergunta": cases[i]["question"],
                    "escolha": "",
                    "sql": r["predicted_sql"],
                }
                items[arm, k] = x
                s = run(signals, (arm, rnd, i), lambda x=x: inspect(x))
                flags[arm][k] = s["rule"], s["risk"]
                r["signal"] = s
        seal(signals, execute)
        calls = plan("hybrid", flags["C"], set(), quotas=LIMITS)[1]

        def consult(k):
            return k, run(events, (k[2], k[1]), lambda: decision(client, items["C", k]))

        verdicts = {}
        for n, (k, v) in enumerate(pool.map(consult, sorted(calls)), 1):
            verdicts[k] = v
            if execute and n % 50 == 0:
                print("decisions", n, len(calls), flush=True)
        seal(events, execute)
        picks = select(flags, verdicts)

        def selected(key):
            arm, k = key
            return key, run(reviews, (arm, k[2], k[1]), lambda: revise(key))

        jobs = [key for key in items if key[1] in picks[key[0]]]
        Random(6205).shuffle(jobs)
        revised = dict(pool.map(selected, jobs))
        seal(reviews, execute)
    for (arm, k), x in items.items():
        r = records[arm, int(k[2]), k[1]]
        if arm == "C" and k in verdicts:
            r["decision"] = verdicts[k]
        if k in picks[arm]:
            r["priority"] = picks[arm][k]
            r["review"] = revised[arm, k]
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executar", action="store_true")
    parser.add_argument("--out", type=Path, default=OUT)
    args = parser.parse_args()
    db = ev.Database()
    try:
        cases, _, population = validate(
            db, yaml.safe_load(ev.BENCHMARK.read_text()), prevalidated=args.executar
        )
        cfg = config(cases, population)
        path = args.out / "config.json"
        if not args.executar:
            args.out.mkdir(parents=True, exist_ok=True)
            if not path.exists():
                with path.open("x") as f:
                    print(json.dumps(cfg, indent=2), file=f)
        if cfg != read(path):
            raise ValueError("Configuração divergente")
        print(
            "Referências verificadas",
            len(cases),
            population,
            cfg["overlap"],
            flush=True,
        )
        if args.executar:
            measured = telemetry.measured_create

            def call(create, **kwargs):
                return measured(
                    lambda **p: flex_request(create, tier="default", **p), **kwargs
                )

            client = llm.client().with_options(max_retries=0, timeout=900)
            with (
                patch.object(llm, "client", return_value=client),
                patch.object(telemetry, "measured_create", call),
            ):
                rows = collect(args.out, cases, db)
                print("Concluído", len(rows), flush=True)
    finally:
        db.close()


if __name__ == "__main__":
    main()
