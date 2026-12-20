"""Diagnósticos posteriores. Não altera o gabarito nem a classificação principal."""

import argparse
import csv
from dataclasses import replace
from pathlib import Path

from eval.geo_continuacao import CHOICES, TARGETS, read, record_path, validate
from eval.geo_pontuacao import comparison, label, locations, scalar_mentioned
from eval.geo_referencias import CITY, reference
from eval.scoring import normalize
from eval.summarize_pairs import save
from src.db import Database


def means_close(rows, gold, cities):
    # Mesmo conjunto de municípios e mesma coluna de valores para todas as linhas.
    expected = {normalize(city): v for city, _, v in gold}
    for i, column in enumerate(zip(*rows, strict=True)):
        names = [normalize(str(label(c, CITY, cities))) for c in column]
        if len(names) != len(expected) or set(names) != set(expected):
            continue
        for j, values in enumerate(zip(*rows, strict=True)):
            if i == j:
                continue
            try:
                if all(
                    abs(float(v) - expected[k]) <= 0.00500001
                    for k, v in zip(names, values, strict=True)
                ):
                    return True
            except (ValueError, TypeError):
                continue
    return False


def diagnose(key, r, gold, both, cities):
    rows = r.get("pred_rows")
    if not rows or not r.get("answer"):
        return "sem_resultado"
    text = normalize(r["answer"])
    if key == "geo42_24" and len(rows) == 1:
        values = {normalize(name): v for name, _, v in gold}
        diff = values["curitiba"] - values["maringa"]
        if (
            all(city in text for city in values)
            and scalar_mentioned(text, abs(diff))
            and any(scalar_mentioned(str(v), abs(diff)) for v in rows[0])
        ):
            return "diferenca_das_medias"
    if key == "ctrl_municipio" and means_close(rows, gold, cities):
        return "tolerancia_meio_centavo"
    if (
        key == "c32_capitais"
        and comparison(TARGETS[key], both, rows, cities)[0]
        and normalize(gold[0][0]) in text
        and scalar_mentioned(text, gold[0][-1])
    ):
        return "duas_capitais"
    if key == "c24_local_obitos" and len(rows) <= len(gold):
        # O enunciado não especifica como desempatar municípios de mesma contagem.
        prefix = gold[: len(rows)]
        counts = [x[-1] for x in prefix]
        ordered = any(list(col) == counts for col in zip(*rows, strict=True))
        if (
            ordered
            and comparison(replace(TARGETS[key], ranking=0), prefix, rows, cities)[0]
        ):
            return "ordem_entre_empates"
    if key == "geo42_26":
        # Aceitar somente linhas extras com região nula, mantendo as demais intactas.
        nonnull = [row for row in rows if None not in row]
        if (
            len(nonnull) < len(rows)
            and comparison(TARGETS[key], gold, nonnull, cities)[0]
        ):
            return "regiao_nula_extra"
    return "outra_divergencia"


def main(folder):
    gold = validate(folder)
    db = Database(threads=2)
    try:
        cities = locations(db)
        t = replace(TARGETS["c32_capitais"], ranking=2)
        both = {p: db.run(reference(t, p), add_limit=False).rows for p in CHOICES}
    finally:
        db.close()
    output = []
    with (folder / "continuacao.csv").open() as f:
        for row in csv.DictReader(f):
            if int(row["correct"]):
                continue
            key, p, s, n = row["id"], row["choice"], row["side"], int(row["round"])
            if row["asked"] == "0":
                reason = "sem_esclarecimento"
            elif row["perspective_ok"] == "0":
                reason = "perspectiva_ou_sem_sql"
            else:
                r = read(record_path(folder, key, n - 1, p, s))["record"]
                reason = diagnose(key, r, gold[key][p], both[p], cities)
            output.append(
                {
                    "id": key,
                    "round": n,
                    "choice": p,
                    "side": s,
                    "match": row["match"],
                    "diagnosis": reason,
                }
            )
    if output:
        save(folder / "divergencias.csv", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
