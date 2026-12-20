"""Reproduz o contraste de execução dos pares v3.1, sem inferência."""

import csv
import json
import sys
from pathlib import Path

import yaml

from eval.run_eval import SNAPSHOTS, V31, check_snapshot, decode, sha
from eval.scoring import score, validate_cases
from src.agent import _indicadores_pedidos
from src.db import Database, validate_sql

ARQUIVO = Path(__file__).parents[1] / "pares_63.yaml"
CLASSES = {
    "populacao",
    "territorio",
    "numerador",
    "denominador",
    "tempo",
    "unidade",
    "agrupamento",
    "ranking",
}
EXCLUSOES = {"ambiguidade", "sem_alteracao", "bloqueio_previo", "indistinguivel"}


def carregar():
    spec = yaml.safe_load(V31.read_text(encoding="utf-8"))
    validate_cases(spec["cases"])
    dados = yaml.safe_load(ARQUIVO.read_text(encoding="utf-8"))
    if dados["benchmark_sha256"] != sha(V31) or dados["gold_sha256"] != sha(
        SNAPSHOTS[V31]
    ):
        raise ValueError("A v3.1 ou os resultados congelados mudaram")
    ids = {c["id"] for c in spec["cases"]}
    pares = {p["id"]: p for p in dados["casos"]}
    if set(pares) != ids or len(pares) != len(dados["casos"]):
        raise ValueError("IDs ausentes, repetidos ou externos à v3.1")
    for caso in spec["cases"]:
        k = caso["id"]
        p = pares[k]
        if not p["motivo"].strip():
            raise ValueError(f"{k}: falta a justificativa")
        if "exclusao" in p:
            if p["exclusao"] not in EXCLUSOES or set(p) != {"id", "exclusao", "motivo"}:
                raise ValueError(f"{k}: exclusão inválida")
        elif (
            set(p) != {"id", "classe", "motivo", "sql_incorreto"}
            or p["classe"] not in CLASSES
            or validate_sql(p["sql_incorreto"]) == validate_sql(caso["gold_sql"])
        ):
            raise ValueError(f"{k}: par inválido")
    return spec, pares


def contraste(caso, gold, alterado):
    if not alterado or not any(v is not None for row in alterado for v in row):
        raise ValueError("resultado vazio ou inteiramente nulo")
    if len(gold[0]) != len(alterado[0]):
        raise ValueError("largura da projeção alterada")
    nota = score(caso, {"action": "sql"}, gold, alterado)
    if nota["result_ok"]:
        raise ValueError("o comparador aceitou o resultado alterado")
    return nota["match_mode"]


def validar(db, spec, pares):
    total = db.run("SELECT count(*) FROM internacao").rows[0][0]
    check_snapshot(spec, total, {}, V31)
    frozen = json.loads(SNAPSHOTS[V31].read_text(encoding="utf-8"), object_hook=decode)[
        "cases"
    ]
    for caso in spec["cases"]:
        k = caso["id"]
        p = pares[k]
        gold = frozen[k]["rows"]
        if "exclusao" in p:
            yield k, caso["difficulty"], "", len(gold), "", p["exclusao"]
            continue
        pergunta = caso["question"]
        obrigatorias = _indicadores_pedidos(pergunta)
        try:
            for sql in (caso["gold_sql"], p["sql_incorreto"]):
                db.explain(sql, question=pergunta, required_columns=obrigatorias)
            alterado = db.run(p["sql_incorreto"], add_limit=False).rows
            modo = contraste(caso, gold, alterado)
        except Exception as exc:
            raise ValueError(f"{k}: {exc}") from exc
        yield k, caso["difficulty"], p["classe"], len(gold), len(alterado), modo


def main():
    spec, pares = carregar()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        ("id", "nivel", "classe", "linhas_gold", "linhas_alterado", "resultado")
    )
    db = Database()
    try:
        writer.writerows(validar(db, spec, pares))
    finally:
        db.close()


if __name__ == "__main__":
    main()
