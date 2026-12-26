"""Ablação sobre SQL inicial comum. Apenas --executar consulta os modelos."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random
from time import perf_counter
from unittest.mock import patch

import duckdb
import yaml

from eval import ablacao_luna as base
from eval import run_eval as ev
from eval.filtros import TIMEOUT, decision, local
from eval.reparo_filtros import SingleAttempt
from eval.revisao_pareada import execute_plan, review, system
from eval.selecao_hibrida import features, plan
from eval.selecao_revisao import ALERT
from eval.summarize_pairs import read
from eval.terra_luna_400 import flex_request, validate
from eval.triagem_nova import initial
from src import llm, telemetry

OUT = base.OUT.with_name("diagnostico_luna")
ARMS = "ABCD"
PAIRS = ("DA", "DC", "DB", "CB", "BA", "CA")


def config(cases, population):
    cfg = base.config(cases, population)
    cfg.update(
        baseline="9f5e9b215c4e322979362e73f70da637586acb73",
        arms=list(ARMS),
        pairs=list(PAIRS),
        shared_initial=True,
        review_seed=6205,
    )
    for name in ("diagnostico_luna.py", "DIAGNOSTICO_PROTOCOLO.md"):
        cfg["hashes"]["eval/" + name] = ev.sha(Path(__file__).with_name(name))
    return cfg


def diagnosis(event):
    if event and event["status"] == "ok" and event["choice"] in ALERT:
        return {"status": "ok", "choice": event["choice"]}
    return None


def review_schedule(picks, events):
    # A mesma revisão neutra serve para todas as políticas que a solicitaram.
    for n in range(1, 4):
        keys = sorted(
            k for k in picks["B"].keys() | picks["C"].keys() if int(k[2]) == n
        )
        Random(6205 + n).shuffle(keys)
        first = n % 2
        for k in keys:
            if k in picks["C"] and diagnosis(events.get(k)):
                yield k, ("DN" if first else "ND")
                first = 1 - first
            else:
                yield k, "N"


def apply_policies(records, signals, events, picks, reviews):
    for k, r in records.items():
        for arm in ARMS:
            row = r.copy()
            if arm != "A" and k in signals:
                row["signal"] = signals[k]
            if arm in "CD" and k in events:
                row["decision"] = events[k]
            priority = picks.get("C" if arm == "D" else arm, {}).get(k)
            if priority:
                guided = arm == "D" and diagnosis(events.get(k)) is not None
                row["priority"] = priority
                row["review"] = reviews[k, "D" if guided else "N"]
                row["diagnosis"] = events[k]["choice"] if guided else ""
            yield (arm, int(k[2]), k[1]), row


def collect(out, cases, db=None):
    live = db is not None
    root = out / "rodada_local"
    if live:
        root.mkdir(parents=True, exist_ok=True, mode=0o700)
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

    def stage(name, keys, job, parallel=True):
        folder = root / name
        if live:
            folder.mkdir(mode=0o700, exist_ok=True)
        if folder.with_suffix(".json").exists():
            base.seal(folder, False)

        def process(k):
            return base.load_or_run(
                folder, (k[2], k[1]), (lambda: job(k)) if live else None
            )

        result = {}
        for n, (k, r) in enumerate(
            zip(
                keys,
                pool.map(process, keys) if parallel else map(process, keys),
                strict=True,
            ),
            1,
        ):
            result[k] = r
            if live and (n % 100 == 0 or n == len(keys)):
                print(name, n, len(keys), flush=True)
        base.seal(folder, live)
        return result

    def inspect(k):
        start = perf_counter()
        rule = local(con, items[k])[0]
        risk = features(con, items[k]["sql"])
        return {"rule": rule, "risk": risk, "elapsed_s": perf_counter() - start}

    def revise(k, kind):
        event = diagnosis(events[k]) if kind == "D" else None
        r = review(sys, items[k], event)
        if r["action"] == "revise":
            r["execution"] = execute_plan(single, items[k], r["plan"])
        return r

    def paired(job):
        k, order = job
        return {
            (k, kind): base.load_or_run(
                folder,
                (kind, k[2], k[1]),
                (lambda kind=kind: revise(k, kind)) if live else None,
            )
            for kind in order
        }

    records = {}
    with ThreadPoolExecutor(base.WORKERS) as pool:
        for n in range(1, 4):
            keys = [
                ("v32", i, str(j), "", "") for j, i, _ in base.schedule(cases) if j == n
            ]
            records.update(
                stage(
                    f"base{n}",
                    keys,
                    lambda k: initial(
                        agent, {"pergunta": cases[k[1]]["question"], "escolha": ""}
                    ),
                )
            )
        items = {
            k: {
                "pergunta": cases[k[1]]["question"],
                "escolha": "",
                "sql": r["predicted_sql"],
            }
            for k, r in records.items()
            if r["action"] == "sql"
            and r.get("pred_rows") is not None
            and r.get("predicted_sql")
        }
        with duckdb.connect() as con:
            signals = stage("signals", list(items), inspect, parallel=False)
        flags = {k: (s["rule"], s["risk"]) for k, s in signals.items()}
        calls = plan("hybrid", flags, set(), quotas=base.LIMITS)[1]
        events = stage("decisions", sorted(calls), lambda k: decision(client, items[k]))
        picks = base.select({"B": flags, "C": flags}, events)
        folder = root / "reviews"
        if live:
            folder.mkdir(mode=0o700, exist_ok=True)
        if folder.with_suffix(".json").exists():
            base.seal(folder, False)
        reviews = {}
        for result in pool.map(paired, review_schedule(picks, events)):
            reviews.update(result)
        base.seal(folder, live)
        if live:
            print("Revisões únicas", len(reviews), flush=True)
    return dict(apply_policies(records, signals, events, picks, reviews))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--executar", action="store_true")
    parser.add_argument(
        "--validado",
        action="store_true",
        help="Após eval.run_eval --validar no mesmo banco",
    )
    args = parser.parse_args()
    db = ev.Database()
    try:
        cases, _, population = validate(
            db,
            yaml.safe_load(ev.BENCHMARK.read_text()),
            prevalidated=args.validado or args.executar,
        )
        cfg = config(cases, population)
        path = args.out / "config.json"
        if not args.executar and not path.exists():
            args.out.mkdir(parents=True, exist_ok=True)
            with path.open("x") as f:
                print(json.dumps(cfg, indent=2), file=f)
        if read(path) != cfg:
            raise ValueError("Manifesto divergente")
        print(len(cases), population, cfg["overlap"], flush=True)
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
                print("Observações", len(collect(args.out, cases, db)), flush=True)
    finally:
        db.close()


if __name__ == "__main__":
    main()
