"""Atualiza o snapshot após validar TODAS as referências. Não chama o modelo.

python -m eval.build_gold
"""

import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eval.run_eval import encode, sha  # noqa: E402
from eval.scoring import expected_action, references  # noqa: E402
from src.config import settings  # noqa: E402
from src.db import Database  # noqa: E402

OUT = Path(__file__).with_name("gold_snapshot.json")


def main():
    path = settings.ground_truth_file
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    cases = spec["cases"]
    db = Database()
    try:
        rows = references(db, cases)
        population = db.run("SELECT count(*) FROM internacao").rows[0][0]
    finally:
        db.close()
    write_snapshot(path, spec, rows, population)


def write_snapshot(path, spec, rows, population):
    cases = spec["cases"]
    if set(rows) != {c["id"] for c in cases if expected_action(c) == "sql"}:
        raise ValueError("Snapshot incompleto")
    snapshot = dict(
        benchmark=spec["version"], sha256=sha(path), internacoes=population, cases={}
    )
    for c in cases:
        data = rows.get(c["id"], [])
        # Preservar a ordem somente se ela faz parte do contrato.
        if not c.get("ordered"):
            data = sorted(data, key=str)
        snapshot["cases"][c["id"]] = dict(
            action=expected_action(c), n_rows=len(data), rows=data
        )
    temp = OUT.with_suffix(".tmp")
    temp.write_text(
        json.dumps(snapshot, default=encode, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    temp.replace(OUT)
    print(f"{len(rows)} consultas em {len(cases)} casos · {OUT.name}")


if __name__ == "__main__":
    main()
