"""Avaliação por execução. Use --validar para conferir os gabaritos sem chamar o modelo."""

from __future__ import annotations

import argparse
import hashlib
import json
import shlex
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from statistics import median, quantiles

import duckdb
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval import resultados  # noqa: E402
from eval.scoring import (
    expected_action,
    normalize,
    references,
    results_match as results_match,
    score,
    validate_cases,
)  # noqa: E402
from src.telemetry import collect
from src.agent import TextToSQLAgent, Turn  # noqa: E402
from src.config import settings  # noqa: E402
from src.db import Database  # noqa: E402
from src.schema_context import load_schema  # noqa: E402

V3 = Path(__file__).with_name("sihrd9_v3.yaml")
V31 = V3.with_name("sihrd9_v31.yaml")
BENCHMARK = V3.with_name("sihrd9_v32.yaml")
SNAPSHOT = BENCHMARK.with_name("gold_v32.json")
SNAPSHOTS = {
    V3: V3.with_name("gold_v3.json"),
    V31: V31.with_name("gold_v31.json"),
    BENCHMARK: SNAPSHOT,
}
LEVELS = ("facil", "media", "dificil", "muito_dificil")
CONTROL = Path(__file__).with_name("controle.yaml")


def encode(v):
    if isinstance(v, Decimal):
        return {"decimal": str(v)}
    return str(v)


def decode(obj):
    if set(obj) == {"decimal"}:
        return Decimal(obj["decimal"])
    return obj


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_snapshot(spec, population, gold, path=BENCHMARK):
    """Confere o conjunto inteiro e os resultados do recorte antes da inferência."""
    snapshot = json.loads(SNAPSHOTS[path].read_text(), object_hook=decode)
    frozen = snapshot["cases"]
    if (
        snapshot["sha256"] != sha(path)
        or snapshot["internacoes"] != population
        or snapshot["benchmark"] != spec["version"]
        or set(frozen) != {c["id"] for c in spec["cases"]}
    ):
        raise ValueError("Snapshot v3 desatualizado, incompleto ou de outra população")
    for case in spec["cases"]:
        k = case["id"]
        target = frozen[k]
        if case.get("difficulty") not in LEVELS or not case.get("criterion"):
            raise ValueError(f"Dificuldade ou critério ausente em {k}")
        if target["action"] != expected_action(case) or target["n_rows"] != len(
            target["rows"]
        ):
            raise ValueError(f"Contrato divergente em {k}")
        if k in gold:
            ok, mode = results_match(
                target["rows"],
                gold[k],
                case.get("ordered", False),
                decimal_places=case.get("decimal_places"),
            )
            if not ok or mode != "exato":
                raise ValueError(f"Resultado divergente em {k} ({mode})")


def evaluate(agent, case, gold, examples):
    rec = {k: case.get(k) for k in ("id", "category", "difficulty", "question")}
    rec["expect_answerable"] = expected_action(case) == "sql"
    rec["in_prompt"] = normalize(case["question"]) in examples
    start = time.perf_counter()
    try:
        with collect() as stages:
            rec["stages"] = stages
            if case.get("history"):
                out = agent.ask(
                    case["question"], history=[Turn(**t) for t in case["history"]]
                )
            else:
                out = agent.ask(case["question"])
    except Exception as exc:
        rec.update(
            action="erro",
            error=type(exc).__name__,
            elapsed_s=round(time.perf_counter() - start, 4),
        )
        return score(case, rec, gold)
    elapsed = time.perf_counter() - start
    action = (
        "esclarecer"
        if out.clarify_geography
        else "sql"
        if out.answerable
        else "recusar"
    )
    rec.update(
        action=action,
        elapsed_s=round(elapsed, 4),
        predicted_sql=out.sql,
        answer=out.answer,
        got_answerable=out.answerable,
        attempts=out.attempts,
        errors=out.errors,
    )
    if out.initial_plan is not None:
        rec["initial_plan"] = out.initial_plan
    if out.semantic_review:
        rec["semantic_review"] = out.semantic_review
    if out.granularity_issue:
        rec["granularity_issue"] = out.granularity_issue
    if out.sql_before_review:
        rec["sql_before_review"] = out.sql_before_review
    if out.result is not None:
        rec["pred_columns"] = out.result.columns
        rec["pred_rows"] = out.result.rows
    return score(case, rec, gold, rec.get("pred_rows"))


def metrics(results):
    def rate(group, key="correct"):
        return (
            round(sum(bool(r[key]) for r in group) / len(group), 6) if group else None
        )

    sql = [r for r in results if r["expect_answerable"]]
    refusals = [r for r in results if r["expected_action"] == "recusar"]
    clarifications = [r for r in results if r["expected_action"] == "esclarecer"]
    categories = defaultdict(list)
    for r in results:
        categories[r["category"]].append(r["correct"])
    difficulty = {}
    for label in LEVELS:
        group = [r for r in sql if r.get("difficulty") == label]
        if group:
            difficulty[label] = {
                "n": len(group),
                "result_ok": sum(bool(r["result_ok"]) for r in group),
                "correct": sum(r["correct"] for r in group),
            }
    times = [r["elapsed_s"] for r in results]
    return dict(
        n_cases=len(results),
        accuracy=rate(results),
        execution_accuracy=rate(sql, "result_ok"),
        sql_valid_rate=rate(sql, "sql_executed"),
        refusal_accuracy=rate(refusals),
        clarification_accuracy=rate(clarifications),
        action_accuracy=rate(results, "action_ok"),
        outside_prompt_accuracy=rate([r for r in results if not r["in_prompt"]]),
        sql_by_difficulty=difficulty,
        by_category={k: [sum(v), len(v)] for k, v in sorted(categories.items())},
        median_s=median(times),
        p95_s=quantiles(times, n=100, method="inclusive")[94]
        if len(times) > 1
        else None,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--category")
    ap.add_argument("--nivel", choices=LEVELS)
    ap.add_argument("--acao", choices=("sql", "recusar", "esclarecer"))
    ap.add_argument("--ids", help="IDs separados por vírgula")
    ap.add_argument("--model", help="sobrescreve SQL_MODEL e ANSWER_MODEL")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument(
        "--recusa", choices=("inclui", "exclui", "apenas"), default="inclui"
    )
    ap.add_argument("--nota", default="")
    ap.add_argument(
        "--validar", action="store_true", help="somente pré-validação local"
    )
    group = ap.add_mutually_exclusive_group()
    group.add_argument(
        "--v2", action="store_true", help="desenvolvimento histórico v2.2"
    )
    group.add_argument(
        "--controle", action="store_true", help="controle inicial histórico (12 casos)"
    )
    group.add_argument(
        "--v3", action="store_true", help="versão 3.0 histórica (330 casos)"
    )
    group.add_argument("--v31", action="store_true", help="versão 3.1 histórica (400 casos)")
    group.add_argument(
        "--reserva", action="store_true", help="seis consultas médias da reserva"
    )
    group.add_argument(
        "--comportamento", action="store_true", help="16 recusas e 7 esclarecimentos"
    )
    args = ap.parse_args()
    if args.workers < 1 or (args.limit is not None and args.limit < 1):
        ap.error("workers e limit devem ser positivos")
    if args.model:
        for name in ("sql_model", "answer_model"):
            object.__setattr__(settings, name, args.model)
    path = BENCHMARK
    if args.controle:
        path = CONTROL
    elif args.v31:
        path = V31
    elif args.v2:
        path = settings.ground_truth_file
    elif (
        args.v3
        or args.reserva
        or args.comportamento
        or args.acao in ("recusar", "esclarecer")
        or args.recusa == "apenas"
    ):
        path = V3
    spec = yaml.safe_load(path.read_text(encoding="utf-8"))
    cases = spec["cases"]
    validate_cases(cases)
    benchmark = spec["version"]
    if args.reserva:
        benchmark += "-reserva"
        ids = set(yaml.safe_load(BENCHMARK.read_text())["reserved"])
        cases = [c for c in cases if c["id"] in ids]
        if (
            len(ids) != 6
            or len(cases) != 6
            or any(
                c["difficulty"] != "media" or expected_action(c) != "sql" for c in cases
            )
        ):
            ap.error("Reserva inválida")
    elif args.comportamento:
        benchmark += "-comportamento"
        cases = [c for c in cases if expected_action(c) != "sql"]
    total = len(cases)
    if args.recusa != "inclui":
        cases = [
            c
            for c in cases
            if (expected_action(c) == "recusar") == (args.recusa == "apenas")
        ]
    if args.acao:
        cases = [c for c in cases if expected_action(c) == args.acao]
    if args.nivel:
        cases = [c for c in cases if c.get("difficulty") == args.nivel]
    if args.category:
        cases = [c for c in cases if c["category"] == args.category]
    if args.ids:
        wanted = {s.strip() for s in args.ids.split(",")}
        if missing := wanted - {c["id"] for c in cases}:
            ap.error(f"IDs ausentes no recorte: {sorted(missing)}")
        cases = [c for c in cases if c["id"] in wanted]
    cases = cases[: args.limit]
    if not cases:
        ap.error("recorte sem casos")
    db = Database()
    try:
        print(
            f"Conferindo {len(cases)} casos de {spec['version']} antes da inferência.",
            flush=True,
        )
        examples = {normalize(e["question"]) for e in load_schema()["examples"]}
        overlap = [c["id"] for c in cases if normalize(c["question"]) in examples]
        if args.controle and overlap:
            ap.error(f"Controle usado no prompt: {overlap}")
        root = Path(__file__).resolve().parents[1]
        sources = [
            path,
            *([SNAPSHOTS[path]] if path in SNAPSHOTS else []),
            settings.schema_file,
            Path(__file__),
            Path(__file__).with_name("scoring.py"),
            *sorted((root / "src").rglob("*.py")),
        ]
        hashes = {str(f.relative_to(root)): sha(f) for f in sources}
        db_info = db.run(
            "SELECT count(*),min(dt_saida),max(dt_saida) FROM internacao"
        ).rows[0]
        gold = references(db, cases)
        if path in SNAPSHOTS:
            check_snapshot(spec, db_info[0], gold, path)
            print(f"Resultados conferidos com {SNAPSHOTS[path].name}.", flush=True)
        print(
            f"{len(gold)} referências executadas. Sobreposição literal: {overlap}",
            flush=True,
        )
        if args.validar:
            return 0
        agent = TextToSQLAgent(db=db)
        start = time.perf_counter()
        by_id = {}
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            futures = [
                pool.submit(evaluate, agent, c, gold.get(c["id"]), examples)
                for c in cases
            ]
            for fut in as_completed(futures):
                rec = fut.result()
                by_id[rec["id"]] = rec
                print(
                    f"{len(by_id)}/{len(cases)} {rec['id']} {rec['status']} {rec['elapsed_s']:.2f}s",
                    flush=True,
                )
        results = [by_id[c["id"]] for c in cases]
        elapsed = round(time.perf_counter() - start, 2)
    finally:
        db.close()
    command = shlex.join(["python", "-m", "eval.run_eval", *sys.argv[1:]])
    folder, number = resultados.abrir_execucao()
    data = dict(
        model=settings.sql_model,
        answer_model=settings.answer_model,
        semantic_planning=settings.semantic_planning,
        semantic_check=settings.semantic_check,
        granularity_check=settings.granularity_check,
        workers=args.workers,
        benchmark=benchmark,
        hashes=hashes,
        base=db_info,
        duckdb=duckdb.__version__,
        timestamp=datetime.now().astimezone().isoformat(timespec="seconds"),
        run=number,
        command=command,
        note=args.nota,
        recusa=args.recusa,
        skipped=total - len(results),
        elapsed_s=elapsed,
        gold_rows=gold,
        results=results,
        **metrics(results),
    )
    (folder / "relatorio.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=encode), encoding="utf-8"
    )
    resultados.escrever_resumo(folder, data, command, args.nota)
    resultados.reescrever_indice()
    print(
        f"{folder} · {sum(r['correct'] for r in results)}/{len(results)} · {elapsed}s"
    )
    return 0 if all(r["correct"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
