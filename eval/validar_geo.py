"""Confere as referências congeladas da etapa 4.2 antes de repetir a coleta."""

import argparse
from pathlib import Path

from eval.geografia_42 import EVAL, GOLD, cases, expected_action, gold_rows, read, sha
from eval.scoring import results_match
from src.db import Database


def validate(folder):
    if (
        sha(folder / "gold.json")
        != read(EVAL / "results/etapa_42/config.json")["gold_sha"]
    ):
        raise ValueError("As referências de Geo-90 mudaram")
    frozen = gold_rows(folder)
    items = [
        c for group in cases().values() for c in group if expected_action(c) == "sql"
    ]
    if len(frozen) != 365 or set(frozen) != {c["id"] for c in items}:
        raise ValueError("Referências incompletas")
    db = Database()
    errors = []
    try:
        if (
            db.run("SELECT count(*) FROM internacao").rows[0][0]
            != read(GOLD)["internacoes"]
        ):
            raise ValueError("Base divergente")
        for c in items:
            rows = db.run(c["gold_sql"], add_limit=False).rows
            ok, mode = results_match(
                frozen[c["id"]],
                rows,
                c.get("ordered", False),
                decimal_places=c.get("decimal_places"),
            )
            if not ok:
                errors.append((c["id"], mode))
    finally:
        db.close()
    if errors:
        raise ValueError(
            f"Referências divergentes, confira empates e critérios: {errors}"
        )
    print(f"{len(frozen)} resultados reproduzidos")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    validate(parser.parse_args().folder)
