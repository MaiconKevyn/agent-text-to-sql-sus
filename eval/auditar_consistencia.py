"""Mede por execução o efeito da revisão no mesmo SQL inicial, sem síntese nem API."""

import argparse
import csv
import json
from pathlib import Path

import yaml

from eval import run_eval as ev
from eval.resumo_terra_luna import turns
from src.consistency import ISSUES

FIELDS = ("id", "round", "issue", "before_ok", "after_ok", "delta")


def audit(folder, output):
    # Confere manifesto, grade pareada e notas gravadas antes de executar o SQL.
    rows = turns(folder, full=True)
    if "verdict" not in rows[0]:
        raise ValueError("Esperada a comparação de consistência semântica")
    expected = {
        (r["id"], r["round"]): r["result_ok"]
        for r in rows
        if r.get("verdict") in ISSUES
    }
    cases = {r["id"]: r for r in yaml.safe_load(ev.BENCHMARK.read_text())["cases"]}
    gold = json.loads(ev.SNAPSHOT.read_text(), object_hook=ev.decode)["cases"]
    db = ev.Database()
    changes = []
    try:
        if db.run("SELECT count(*) FROM internacao").rows[0][0] != 211824495:
            raise ValueError("Base divergente")
        for line in (folder / "relatorio.jsonl").read_text().splitlines():
            item = json.loads(line)
            if (
                item["arm"] != "consistencia"
                or item.get("semantic_review") not in ISSUES
            ):
                continue
            key, rnd = item["id"], item["round"]
            # O candidato original já passou pelos filtros do agente. A execução
            # local repete as proteções do banco e o mesmo limite de linhas.
            original = db.run(item["sql_before_review"])
            before = ev.score(
                cases[key], {"action": "sql"}, gold[key]["rows"], original.rows
            )
            a = int(before["result_ok"])
            b = expected.pop((key, rnd))
            changes.append((key, rnd, item["semantic_review"], a, b, b - a))
    finally:
        db.close()
    if expected:
        raise ValueError("Faltam revisões")
    with output.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(sorted(changes))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    audit(args.folder, args.output)
