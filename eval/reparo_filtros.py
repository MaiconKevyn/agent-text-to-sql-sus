"""Uma revisão semântica sobre o SQL final salvo. Só --executar usa a API."""

import argparse
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

import duckdb

from eval.filtros import (
    LABELS,
    MODEL,
    NO_ALERT,
    REPAIR,
    TIMEOUT,
    WORKERS,
    decision,
    digest,
    dump,
    eligible,
    inputs,
    local,
    read,
)
from eval.run_eval import encode
from src import llm, telemetry
from src.agent import TextToSQLAgent, Turn
from src.db import Database

DETAILS = {
    "idade": "Verifique se o recorte etário pede idade do paciente ou outro conceito.",
    "intervalo_cid": "Confira se o limite final inclui as subcategorias pedidas da CID.",
}


def first(out, items):
    d = out / "rodada_local"
    seal = read(d / "selo.json")
    if set(seal) != {str(i) for i, item in enumerate(items) if eligible(item)}:
        raise ValueError("Triagem incompleta")
    for i, x in enumerate(items):
        if not eligible(x):
            yield None
            continue
        p = d / f"decisoes/{i}.json"
        if digest(p) != seal[str(i)]:
            raise ValueError("Resposta alterada")
        yield read(p)


def trigger(x, e):
    if not x["sql"] or x["tentativas"] > 2:
        return None
    if x["regra"] not in NO_ALERT:
        return "regra", x["regra"]
    if e["choice"] not in NO_ALERT:
        return "decisions", e["choice"]
    return None


def pending(out):
    items = inputs(out)
    events = list(first(out, items))
    for i, (x, e) in enumerate(zip(items, events, strict=True)):
        alert = trigger(x, e)
        if alert:
            yield i, x, alert


def manifest(out):
    return {
        "config": digest(out / "config.json"),
        "decisoes": digest(out / "rodada_local/selo.json"),
        "script": digest(Path(__file__)),
        "regras": DETAILS,
        "schema": "correcao_sql",
        "repeticao_decisions": 0,
        "repeticao_sdk_gerador": 1,
        "esforco": "padrão do Luna para correcao_sql",
    }


class SingleAttempt(TextToSQLAgent):
    def repair_sql(self, *args, **kwargs):
        # execute_plan normalmente repetiria a geração se o novo SQL fosse inválido.
        raise ValueError("Falha técnica no reparo único")


def prompt(x, alert):
    origin, label = alert
    detail = DETAILS[x["motivo"]] if origin == "regra" else LABELS[label]
    return (
        REPAIR
        + f"\nAlerta de {label}: {detail}\n"
        + dump({k: x[k] for k in ("pergunta", "escolha", "sql")})
    )


def repair(agent, client, x, alert):
    start = perf_counter()
    history = [Turn(x["pergunta"], None, True)] if x["escolha"] else []
    question = x["escolha"] or x["pergunta"]
    record = {
        "action": "erro",
        "origin": alert[0],
        "label": alert[1],
        "repeat": None,
        "blocked": True,
    }
    with telemetry.collect() as stages:
        try:
            plan = llm.complete(
                model=MODEL,
                system=agent._system,
                messages=[{"role": "user", "content": prompt(x, alert)}],
                schema=llm.SQL_SCHEMA_COM_HISTORICO if history else llm.SQL_SCHEMA,
                schema_name="correcao_sql",
                reasoning_effort="medium",
            )
            result = agent.execute_plan(question, plan, "", history)
            if result.result is None:
                record["action"] = (
                    "esclarecer" if result.clarify_geography else "recusar"
                )
            else:
                candidate = {**x, "sql": result.sql}
                with duckdb.connect() as con:
                    check, reason = local(con, candidate)
                if check in NO_ALERT and alert[0] == "decisions":
                    record["repeat"] = decision(client, candidate)
                    check = record["repeat"]["choice"]
                answer = result.answer or agent.synthesize(
                    question, result.result, result.assumptions
                )
                record.update(
                    action="sql",
                    predicted_sql=result.sql,
                    pred_rows=result.result.rows,
                    answer=answer,
                    check=check,
                    reason=reason,
                    blocked=check not in NO_ALERT,
                    changed=result.sql.strip() != x["sql"].strip(),
                )
        except Exception as exc:  # noqa: BLE001 - falhas entram no denominador
            record["exception"] = type(exc).__name__
    record["stages"] = stages
    record["elapsed_s"] = perf_counter() - start
    return record


def run(out, execute):
    tasks = list(pending(out))
    config = out / "reparo.json"
    print(Counter(t[2] for t in tasks), flush=True)
    if not execute:
        with config.open("x") as f:
            print(json.dumps(manifest(out), ensure_ascii=False, indent=2), file=f)
        return
    if read(config) != manifest(out):
        raise ValueError("Configuração de reparo alterada")
    folder = out / "rodada_local/reparos"
    folder.mkdir(exist_ok=True)
    client = llm.client().with_options(timeout=TIMEOUT, max_retries=0)
    db = Database(threads=4)
    try:
        agent = SingleAttempt(db)

        def job(task):
            i, x, alert = task
            f = folder / f"{i}.json"
            if not f.exists():
                record = repair(agent, client, x, alert)
                tmp = f.with_suffix(".tmp")
                tmp.write_text(json.dumps(record, default=encode, ensure_ascii=False))
                tmp.replace(f)
            return read(f)["action"]

        tally = Counter()
        with ThreadPoolExecutor(WORKERS) as pool:
            for action in pool.map(job, tasks):
                tally[action] += 1
                print(sum(tally.values()), tally, flush=True)
        (folder.parent / "fim.json").write_text(
            dump({str(i): digest(folder / f"{i}.json") for i, _, _ in tasks})
        )
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--executar", action="store_true")
    args = parser.parse_args()
    run(args.out, args.executar)
