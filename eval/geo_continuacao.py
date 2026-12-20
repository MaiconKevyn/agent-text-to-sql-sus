"""Continua só os esclarecimentos observados. Apenas --executar chama o agente."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from random import Random

import duckdb

from eval import geo_pontuacao, geo_referencias
from eval.geo_referencias import CHOICES, TARGETS, freeze, questions
from eval.geografia_42 import MODES, ROOT, order, read, sha
from eval.run_eval import encode, evaluate
from src.agent import GEOGRAPHY_QUESTION, TextToSQLAgent
from src.config import settings
from src.db import Database

SEEDS = [430, 431, 432]


def follow_case(case, choice):
    return {
        "id": case["id"],
        "category": "continuacao",
        "question": CHOICES[choice],
        "history": [
            {"question": case["question"], "sql": None, "clarify_geography": True}
        ],
    }


def files(folder):
    return {
        "first": sha(folder / "config.json"),
        "gold": sha(folder / "continuacao_gold.json"),
        "duckdb": duckdb.__version__,
        "choices": CHOICES,
        "seeds": SEEDS,
        "scripts": {
            p.name: sha(p)
            for p in map(
                Path, [__file__, geo_referencias.__file__, geo_pontuacao.__file__]
            )
        },
    }


def validate(folder):
    meta = read(folder / "config.json")
    if (settings.sql_model, settings.answer_model, MODES) != (
        meta["model"],
        meta["answer_model"],
        meta["modes"],
    ):
        raise ValueError("Modelos ou variantes divergentes")
    for rel, digest in meta["hashes"].items():
        if sha(ROOT / rel) != digest:
            raise ValueError(f"Fonte divergente: {rel}")
    if files(folder) != read(folder / "continuacao_config.json"):
        raise ValueError("Configuração divergente")
    gold = read(folder / "continuacao_gold.json")
    if set(gold) != set(TARGETS) or any(
        set(v) != set(CHOICES) or not all(v.values()) for v in gold.values()
    ):
        raise ValueError("Referências incompletas")
    return gold


def first_turn(folder, case, n):
    p = folder / f"rodada_{n + 1}" / (case["id"] + ".json")
    triple = read(p)
    if triple["id"] != case["id"] or triple["round"] != n + 1:
        raise ValueError(p)
    for s in MODES:
        r = triple[s]
        if r["question"] != case["question"] or r["expected_action"] != "esclarecer":
            raise ValueError(p)
        if r["action"] == "esclarecer" and (
            r.get("predicted_sql") or r["answer"] != GEOGRAPHY_QUESTION
        ):
            raise ValueError(p)
    return triple, sha(p)


def jobs(items, n):
    tasks = [(i, c, p) for i, c in enumerate(items) for p in CHOICES]
    Random(SEEDS[n]).shuffle(tasks)
    return tasks


def sequence(i, n, p):
    return order(2 * i + int(p == "H"), n)


def record_path(folder, key, n, p, s):
    return folder / f"rodada_{n + 1}" / "continuacao" / f"{key}_{p}_{s}.json"


def run(folder):
    gold = validate(folder)
    items = questions()
    db = Database()
    try:
        agents = {s: TextToSQLAgent(db, geography=m) for s, m in MODES.items()}

        def triple(i, c, p, n):
            initial, h = first_turn(folder, c, n)
            for s in sequence(i, n, p):
                key = c["id"]
                path = record_path(folder, key, n, p, s)
                if initial[s]["action"] != "esclarecer":
                    continue
                if path.exists():
                    if read(path)["origin"] != h:
                        raise ValueError("Histórico alterado")
                    continue
                # O agente recebe só a escolha e o histórico, como em ChatSession.ask.
                r = evaluate(agents[s], follow_case(c, p), gold[key][p], set())
                tmp = path.with_suffix(".tmp")
                tmp.write_text(
                    json.dumps(
                        {
                            "origin": h,
                            "round": n + 1,
                            "side": s,
                            "choice": p,
                            "record": r,
                        },
                        default=encode,
                        ensure_ascii=False,
                    )
                )
                tmp.replace(path)
            return c["id"], p

        with ThreadPoolExecutor(8) as pool:
            for n in range(3):
                (folder / f"rodada_{n + 1}" / "continuacao").mkdir(exist_ok=True)
                tasks = [pool.submit(triple, i, c, p, n) for i, c, p in jobs(items, n)]
                for j, f in enumerate(as_completed(tasks), 1):
                    print(n + 1, j, *f.result(), flush=True)
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--executar", action="store_true")
    args = parser.parse_args()
    if args.executar:
        run(args.folder)
    else:
        if not (args.folder / "continuacao_gold.json").exists():
            freeze(args.folder)
        with (args.folder / "continuacao_config.json").open("x") as f:
            json.dump(files(args.folder), f, indent=2, ensure_ascii=False)
            print(file=f)
        validate(args.folder)
