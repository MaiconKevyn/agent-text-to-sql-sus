"""Reexecução local do conjunto histórico, sem chamar o agente ou atualizar o gold."""

import json
import re
from collections import Counter
from hashlib import sha256

import duckdb
import yaml

from eval.auditoria.perfil import DIC, OUT, save
from eval.rescore import decode
from eval.scoring import expected_action, normalize, results_match, validate_cases
from src.config import settings
from src.db import validate_sql

EVAL = OUT.parent
SOURCES = ["ground_truth", "controle", "controle_24", "controle_32", "controle_33"]
REFERENCE = EVAL / "results/etapa_411"


def read(path):
    return json.loads(path.read_text(), object_hook=decode)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inputs():
    conf = read(REFERENCE / "config.json")
    snap = read(EVAL / "gold_snapshot.json")
    hashes = conf["hashes"]
    cases = []
    for source in SOURCES:
        path = EVAL / f"{source}.yaml"
        assert digest(path) == hashes[f"eval/{path.name}"], path
        for c in yaml.safe_load(path.read_text())["cases"]:
            cases.append(dict(c, source=source))
    validate_cases(cases)
    assert digest(EVAL / "gold_snapshot.json") == hashes["eval/gold_snapshot.json"]
    assert digest(REFERENCE / "controle.json") == conf["control_sha"]
    assert snap["sha256"] == digest(settings.ground_truth_file)
    main = snap["cases"]
    assert set(main) == {c["id"] for c in cases if c["source"] == "ground_truth"}
    gold = read(REFERENCE / "controle.json")
    for c in cases:
        k = c["id"]
        if k in main:
            assert main[k]["action"] == expected_action(c)
            if c.get("gold_sql"):
                gold[k] = main[k]["rows"]
    assert len(cases) == 338 and len(gold) == 315
    assert set(gold) == {c["id"] for c in cases if c.get("gold_sql")}
    return cases, gold


def nodes(tree):
    if isinstance(tree, list):
        for item in tree:
            yield from nodes(item)
    elif isinstance(tree, dict):
        yield tree
        for value in tree.values():
            yield from nodes(value)


def sources(db, sql):
    tree = json.loads(db.execute("SELECT json_serialize_sql(?)", [sql]).fetchone()[0])
    assert not tree["error"], tree
    tables, columns = set(), set()
    for node in nodes(tree):
        if node.get("type") == "BASE_TABLE":
            tables.add(node["table_name"].lower())
        if node.get("class") == "COLUMN_REF":
            columns.add(node["column_names"][-1].upper())
        columns.update(name.upper() for name in node.get("using_columns", []))
    return sorted(tables.intersection(DIC["tables"])), sorted(columns)


def run(db):
    cases, gold = inputs()
    population = db.execute("SELECT count(*) FROM internacao").fetchone()[0]
    assert population == read(EVAL / "gold_snapshot.json")["internacoes"]
    examples = {normalize(c["question"]) for c in DIC["examples"]}
    rows = []
    for i, c in enumerate(cases, 1):
        k, sql = c["id"], c.get("gold_sql", "")
        data = {
            "n": i,
            "id": k,
            "origem": c["source"],
            "categoria": c["category"],
            "nivel": c.get("difficulty", ""),
            "acao": expected_action(c),
            "no_prompt": int(normalize(c["question"]) in examples),
            "ordem": int(c.get("ordered", False)),
            "casas": c.get("decimal_places", ""),
            "ressalva": int(bool(c.get("answer_must_mention"))),
            "enunciado": c["question"],
        }
        if sql:
            validate_sql(sql)
            tables, columns = sources(db, sql)
            assert tables and not any(t.startswith("stg_") for t in tables), k
            cur = db.execute(sql)
            fields = [x[0] for x in cur.description]
            result = cur.fetchall()
            ok, mode = results_match(
                gold[k],
                result,
                c.get("ordered", False),
                decimal_places=c.get("decimal_places"),
            )
            if not ok:
                print(k, mode, flush=True)
            assert result and any(v is not None for row in result for v in row), k
            if c.get("count_total"):
                assert sum(row[1] for row in result) == population, k
            data.update(
                tabelas="|".join(tables),
                referencias="|".join(columns),
                campos_saida="|".join(fields),
                linhas=len(result),
                confere=int(ok),
                comparacao=mode,
                joins=len(re.findall(r"\bjoin\b", sql, re.IGNORECASE)),
                janela=int(bool(re.search(r"\bover\s*\(", sql, re.IGNORECASE))),
                cte=int(bool(re.search(r"\bwith\b", sql, re.IGNORECASE))),
                agrupa=int(bool(re.search(r"\bgroup\s+by\b", sql, re.IGNORECASE))),
                limite=int(bool(re.search(r"\blimit\s+\d+", sql, re.IGNORECASE))),
            )
        rows.append(data)
        if i % 50 == 0:
            print(i, flush=True)
    save("casos", rows)
    print(Counter(r.get("comparacao", "sem SQL") for r in rows))


if __name__ == "__main__":
    with duckdb.connect(settings.database_path, read_only=True) as db:
        db.execute("SET threads=6")
        run(db)
