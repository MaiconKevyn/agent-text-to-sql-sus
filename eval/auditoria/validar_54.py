"""Compara os 99 cálculos alternativos da etapa 5.4 com o snapshot ativo."""

from pathlib import Path

import yaml

from eval.run_eval import BENCHMARK, check_snapshot
from eval.scoring import references
from src.db import Database


def contraprovas(cases):
    by_id = {c["id"]: c for c in cases if c["source"] == "etapa_54"}
    path = Path(__file__).with_name("contraprovas_54.sql")
    queries = []
    for block in path.read_text(encoding="utf-8").strip().split("\n\n"):
        header, sql = block.split("\n", 1)
        key = header.removeprefix("-- ")
        if key not in by_id:
            raise ValueError(f"Contraprova desconhecida ou repetida em {key}")
        queries.append(dict(by_id.pop(key), gold_sql=sql))
    if by_id or len(queries) != 99:
        raise ValueError(f"Contraprovas incompletas. Faltam {sorted(by_id)}")
    return queries


def main():
    spec = yaml.safe_load(BENCHMARK.read_text(encoding="utf-8"))
    cases = contraprovas(spec["cases"])
    db = Database(threads=4)
    try:
        population = db.run("SELECT count(*) FROM internacao").rows[0][0]
        rows = references(db, cases)
    finally:
        db.close()
    check_snapshot(spec, population, rows)
    print(f"{len(rows)} contraprovas conferidas em {population} internações.")


if __name__ == "__main__":
    main()
