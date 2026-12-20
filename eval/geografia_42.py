"""Três rodadas pareadas. --executar faz chamadas pagas ao agente."""

import argparse
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from random import Random

import yaml

from eval.run_eval import encode, evaluate, sha
from eval.scoring import expected_action, normalize, references, validate_cases
from eval.summarize_pairs import read
from src.agent import TextToSQLAgent
from src.config import ROOT, settings
from src.db import Database
from src.schema_context import load_schema

EVAL = ROOT / "eval"
MODES = {"A": "current", "B": "local", "C": "decisions"}
GROUPS = {
    "geografia": ["geografia_42"],
    "principal": ["ground_truth"],
    "controle": ["controle", "controle_24", "controle_32", "controle_33"],
}
GOLD = EVAL / "gold_snapshot.json"
CONTROL = EVAL / "results/etapa_411/controle.json"


def cases():
    groups = {}
    for group, names in GROUPS.items():
        groups[group] = [
            case
            for name in names
            for case in yaml.safe_load((EVAL / f"{name}.yaml").read_text())["cases"]
        ]
    validate_cases(sum(groups.values(), []))
    new = [normalize(c["question"]) for c in groups["geografia"]]
    seen = {
        normalize(c["question"])
        for c in groups["principal"] + groups["controle"] + load_schema()["examples"]
    }
    if len(new) != 90 or len(set(new)) != 90 or set(new) & seen:
        raise ValueError("Conjunto geográfico incompleto ou repetido")
    return groups


def order(i, n):
    # Cada versão passa por cada posição uma vez para a mesma pergunta.
    seq = "ABC" if i % 2 == 0 else "CBA"
    k = (i // 2 + n) % 3
    return seq[k:] + seq[:k]


def gold_rows(folder):
    gold = {
        k: v["rows"] for k, v in read(GOLD)["cases"].items() if v["action"] == "sql"
    }
    gold.update(read(CONTROL))
    gold.update(read(folder / "gold.json"))
    return gold


def run(folder):
    groups = cases()
    examples = {normalize(c["question"]) for c in load_schema()["examples"]}
    db = Database()
    try:
        folder.mkdir(exist_ok=True, parents=True)
        if (
            db.run("SELECT count(*) FROM internacao").rows[0][0]
            != read(GOLD)["internacoes"]
            or sha(settings.ground_truth_file) != read(GOLD)["sha256"]
        ):
            raise ValueError("Base ou gabarito divergente")
        frozen = folder / "gold.json"
        if not frozen.exists():
            refs = references(db, groups["geografia"])
            frozen.write_text(json.dumps(refs, default=encode, indent=2) + "\n")
        gold = gold_rows(folder)
        if set(gold) != {
            c["id"] for c in sum(groups.values(), []) if expected_action(c) == "sql"
        }:
            raise ValueError("Gabaritos incompletos")
        files = [
            Path(__file__),
            GOLD,
            CONTROL,
            settings.schema_file,
            EVAL / "run_eval.py",
            EVAL / "scoring.py",
            *(EVAL / f"{name}.yaml" for names in GROUPS.values() for name in names),
            *sorted((ROOT / "src").rglob("*.py")),
        ]
        meta = dict(
            modes=MODES,
            model=settings.sql_model,
            answer_model=settings.answer_model,
            workers=8,
            gold_sha=sha(frozen),
            hashes={str(f.relative_to(ROOT)): sha(f) for f in files},
        )
        path = folder / "config.json"
        if path.exists() and read(path) != meta:
            raise ValueError("Configuração alterada. Use outra pasta.")
        path.write_text(json.dumps(meta, indent=2) + "\n")
        agents = {s: TextToSQLAgent(db, geography=mode) for s, mode in MODES.items()}

        def triple(i, c, n):
            key = c["id"]
            target = folder / f"rodada_{n + 1}" / f"{key}.json"
            if target.exists():
                return read(target)
            row = dict(id=key, round=n + 1, order=order(i, n))
            for s in row["order"]:
                row[s] = evaluate(agents[s], c, gold.get(key), examples)
            tmp = target.with_suffix(".tmp")
            tmp.write_text(json.dumps(row, default=encode, ensure_ascii=False))
            tmp.replace(target)
            return row

        with ThreadPoolExecutor(meta["workers"]) as pool:
            for n in range(3):
                (folder / f"rodada_{n + 1}").mkdir(exist_ok=True)
                jobs = list(enumerate(sum(groups.values(), [])))
                Random(420 + n).shuffle(jobs)
                scores = dict.fromkeys(MODES, 0)
                for count, job in enumerate(
                    as_completed([pool.submit(triple, i, c, n) for i, c in jobs]), 1
                ):
                    t = job.result()
                    for s in MODES:
                        scores[s] += t[s]["correct"]
                    print(n + 1, count, t["id"], scores, flush=True)
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executar", action="store_true", required=True)
    parser.add_argument("--output", type=Path, required=True)
    run(parser.parse_args().output)
