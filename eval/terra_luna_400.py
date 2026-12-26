"""Comparação pareada no SIHRD9 v3.2 com três rodadas. Sem --executar só valida."""

import argparse
import json
import random
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from threading import Event, Lock
from unittest.mock import patch

import openai
import yaml

from eval import run_eval as ev
from eval.terra_luna import LUNA, MAX_OUTPUT, MODEL, ROOT, TERRA, WORKERS, price
from src import llm, telemetry

RETRIES = ContextVar("retries")
SEEDS = [6201, 6202, 6203]
PLAN_ARMS = ("baseline", "plano")
CHECK_ARMS = ("baseline", "consistencia")
GRAIN_ARMS = ("baseline", "granularidade")


def flex_price(model, tier, *usage):
    if tier is None:
        return None
    if tier != "flex":
        raise ValueError(f"Tarifa inesperada: {tier}")
    return price(model, "standard", *usage) / 2


def retry_delay(headers, attempt):
    for name, factor in (("retry-after-ms", 0.001), ("retry-after", 1)):
        try:
            delay = float(headers[name]) * factor
            if delay >= 0:
                return delay
        except (KeyError, ValueError):
            pass
    try:
        when = parsedate_to_datetime(headers["retry-after"])
        return max(0, (when - datetime.now(timezone.utc)).total_seconds())
    except (KeyError, ValueError, TypeError):
        return 2**attempt + random.random()


def flex_request(create, *, tier="flex", **params):
    # Os parâmetros do agente já incluem low apenas na geração inicial.
    params.update(
        model=MODEL.get(), service_tier=tier, max_completion_tokens=MAX_OUTPUT
    )
    deadline = time.monotonic() + 900
    for attempt in range(6):
        try:
            return create(**params)
        except openai.RateLimitError as exc:
            headers = exc.response.headers
            if (
                exc.code not in ("flex_unavailable", "rate_limit_exceeded")
                or headers.get("x-should-retry") == "false"
                or attempt == 5
            ):
                raise
            delay = retry_delay(headers, attempt)
            if time.monotonic() + delay >= deadline:
                raise
            RETRIES.get().append([exc.code, delay])
            time.sleep(delay)


def schedule(ids, arms=(LUNA, TERRA)):
    # Mantém o mesmo primeiro braço em R1 e R3 e inverte em R2.
    order = sorted(ids)
    random.Random(6200).shuffle(order)
    first = {i: n % 2 for n, i in enumerate(order)}
    for rnd, seed in enumerate(SEEDS, 1):
        order = sorted(ids)
        random.Random(seed).shuffle(order)
        for i in order:
            yield rnd, i, arms if (first[i] + rnd) % 2 else arms[::-1]


def sources():
    paths = [
        ev.BENCHMARK,
        ev.SNAPSHOT,
        ev.settings.schema_file,
        Path(__file__),
        ROOT / "eval/terra_luna.py",
        Path(ev.__file__),
        ROOT / "eval/scoring.py",
        *sorted((ROOT / "src").rglob("*.py")),
    ]
    return {str(p.relative_to(ROOT)): ev.sha(p) for p in paths}


def validate(db, spec, *, prevalidated=False):
    ev.validate_cases(spec["cases"])
    cases = {c["id"]: c for c in spec["cases"]}
    if len(cases) != 400 or Counter(c["difficulty"] for c in cases.values()) != {
        d: 100 for d in ev.LEVELS
    }:
        raise ValueError("Conjunto inesperado")
    population = db.run("SELECT count(*) FROM internacao").rows[0][0]
    if prevalidated:
        # Para execução imediatamente após eval.run_eval --validar no mesmo banco.
        snapshot = json.loads(ev.SNAPSHOT.read_text(), object_hook=ev.decode)
        gold = {i: r["rows"] for i, r in snapshot["cases"].items()}
    else:
        gold = ev.references(db, list(cases.values()))
    ev.check_snapshot(spec, population, gold)
    if set(gold) != set(cases) or population != 211824495:
        raise ValueError("Referências incompletas ou base divergente")
    return cases, gold, population


def completed(output, config, cases):
    """Cada posição registrada, inclusive uma falha, consome uma tentativa."""
    previous = json.loads((output / "config.json").read_text())
    if previous != {**config, "commit": previous["commit"]}:
        raise ValueError("Configuração ou fontes divergentes na retomada")
    expected = {
        (rnd, i, arm): pos
        for rnd, i, arms in schedule(cases, config.get("arms", PLAN_ARMS))
        for pos, arm in enumerate(arms, 1)
    }
    done = set()
    totals = Counter()
    with (output / "relatorio.jsonl").open() as f:
        for line in f:
            if not line.endswith("\n"):
                raise ValueError("Registro incompleto")
            rec = json.loads(line)
            key = (rec["round"], rec["id"], rec["arm"])
            if (
                key in done
                or expected.get(key) != rec["position"]
                or rec["model"] != LUNA
                or rec["question"] != cases[rec["id"]]["question"]
            ):
                raise ValueError(f"Registro incompatível ou duplicado: {key}")
            done.add(key)
            account(totals, rec)
    return done, totals


def account(totals, rec):
    calls = [s for s in rec["stages"] if "model" in s]
    totals["turns"] += 1
    totals["usd"] += sum(s["cost_usd"] for s in calls if s["cost_usd"] is not None)
    totals["missing"] += sum(s["cost_usd"] is None for s in calls)
    totals["retries"] += len(rec["retries"])
    return calls


def run(
    db,
    output,
    *,
    prevalidated=False,
    planning=False,
    checking=False,
    grain=False,
    resume=False,
):
    if sum((planning, checking, grain)) > 1:
        raise ValueError("Escolha somente uma intervenção")
    experiment = planning or checking or grain
    tier = "default" if checking or grain else "flex"
    hashes = sources()
    cases, gold, population = validate(
        db, yaml.safe_load(ev.BENCHMARK.read_text()), prevalidated=prevalidated
    )
    examples = {ev.normalize(e["question"]) for e in ev.load_schema()["examples"]}
    overlap = [i for i, c in cases.items() if ev.normalize(c["question"]) in examples]
    print(len(gold), "referências conferidas. Sobreposição:", overlap, flush=True)
    if not output:
        return
    if (ev.settings.sql_model, ev.settings.answer_model) != (
        LUNA,
        LUNA,
    ) or hashes != sources():
        raise ValueError("Fontes ou configuração divergentes")
    arms = (LUNA, TERRA)
    if experiment:
        arms = GRAIN_ARMS if grain else CHECK_ARMS if checking else PLAN_ARMS
    config = {
        "commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "population": population,
        "workers": WORKERS,
        "openai": openai.__version__,
        "duckdb": ev.duckdb.__version__,
        "models": [LUNA] if experiment else [LUNA, TERRA],
        "tier": tier,
        "seeds": SEEDS,
        "max_output": MAX_OUTPUT,
        "overlap": overlap,
        "hashes": hashes,
    }
    if experiment:
        config.update(
            arms=list(arms),
            geography="current",
            max_repairs=ev.settings.max_repair_attempts,
            timeout_s=ev.settings.query_timeout_s,
            default_limit=ev.settings.default_limit,
            max_rows=ev.settings.max_rows_to_llm,
        )
    if resume:
        if not experiment:
            raise ValueError("Retomada apenas para intervenções no Luna")
        done, totals = completed(output, config, cases)
        print("Preservando", dict(totals), flush=True)
    else:
        done, totals = set(), Counter()
        output.mkdir(mode=0o700, parents=True, exist_ok=False)
        (output / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    agents = {
        arm: ev.TextToSQLAgent(
            db=db,
            semantic_planning=(arm == "plano"),
            semantic_check=(arm == "consistencia"),
            granularity_check=(arm == "granularidade"),
        )
        for arm in arms
    }
    client = llm.client().with_options(max_retries=0, timeout=900)
    measured = telemetry.measured_create
    lock = Lock()
    stop = Event()

    def call(create, **kwargs):
        def send(**params):
            return flex_request(create, tier=tier, **params)

        kwargs["model"] = MODEL.get()
        return measured(send, **kwargs)

    def pair(item):
        rnd, i, order = item
        for position, arm in enumerate(order, 1):
            if stop.is_set():
                return
            if (rnd, i, arm) in done:
                continue
            model = LUNA if experiment else arm
            MODEL.set(model)
            RETRIES.set([])
            rec = ev.evaluate(agents[arm], cases[i], gold[i], examples)
            if experiment:
                rec["arm"] = arm
            rec.update(model=model, position=position, round=rnd, retries=RETRIES.get())
            with lock:
                with (output / "relatorio.jsonl").open("a") as f:
                    print(
                        json.dumps(rec, default=ev.encode, ensure_ascii=False), file=f
                    )
                calls = account(totals, rec)
                print(
                    totals["turns"],
                    rnd,
                    i,
                    arm,
                    rec["status"],
                    rec.get("error", ""),
                    round(totals["usd"], 6),
                    totals["retries"],
                    flush=True,
                )
                if (
                    not calls
                    or any(
                        s["tier"] not in (tier, None)
                        or not s["model"].startswith(model)
                        for s in calls
                    )
                    or rec.get("error")
                    in {
                        "AuthenticationError",
                        "BadRequestError",
                        "PermissionDeniedError",
                        "NotFoundError",
                    }
                    or totals["missing"] >= 8
                ):
                    stop.set()
                    raise RuntimeError(
                        "Coleta interrompida por falha na API ou na telemetria"
                    )

    plan = list(schedule(cases, arms))
    with (
        patch.object(llm, "client", return_value=client),
        patch.object(
            telemetry, "cost", telemetry.cost if tier == "default" else flex_price
        ),
        patch.object(telemetry, "measured_create", call),
        ThreadPoolExecutor(WORKERS) as pool,
    ):
        for rnd in range(1, 4):
            list(pool.map(pair, [item for item in plan if item[0] == rnd]))
            print("Rodada", rnd, dict(totals), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executar", type=Path, metavar="DIRETORIO_NOVO")
    intervention = parser.add_mutually_exclusive_group()
    intervention.add_argument(
        "--granularidade",
        action="store_true",
        help="Comparar Luna com e sem regras de granularidade em Standard",
    )
    intervention.add_argument(
        "--consistencia",
        action="store_true",
        help="Comparar Luna com e sem revisão semântica em Standard",
    )
    intervention.add_argument(
        "--planejamento",
        action="store_true",
        help="Comparar Luna com e sem plano semântico, sem chamar Terra",
    )
    parser.add_argument(
        "--retomar",
        action="store_true",
        help="Preservar posições já gravadas no diretório de uma intervenção",
    )
    args = parser.parse_args()
    if args.retomar and not (
        (args.planejamento or args.consistencia or args.granularidade) and args.executar
    ):
        parser.error("--retomar requer uma intervenção e --executar")
    database = ev.Database()
    try:
        run(
            database,
            args.executar,
            planning=args.planejamento,
            checking=args.consistencia,
            grain=args.granularidade,
            resume=args.retomar,
        )
    finally:
        database.close()
