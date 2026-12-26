"""Recalcula as notas e custos do piloto e exporta somente métricas."""

import argparse
import csv
import json
from pathlib import Path
from unittest.mock import patch

import yaml

from eval import run_eval as ev
from eval import summarize_pairs as pairs
from eval.terra_luna import LUNA, ROOT, SAMPLE, TERRA, price
from src import consistency, granularity


def turns(folder, *, full=False):
    config = pairs.read(folder / "config.json")
    for name, digest in config["hashes"].items():
        if ev.sha(ROOT / name) != digest:
            raise ValueError(f"Fonte alterada: {name}")
    cases = {r["id"]: r for r in yaml.safe_load(ev.BENCHMARK.read_text())["cases"]}
    gold = {
        i: r["rows"]
        for i, r in json.loads(ev.SNAPSHOT.read_text(), object_hook=ev.decode)[
            "cases"
        ].items()
    }
    sample = {
        r["id"]: r["grupo"] for r in csv.DictReader(SAMPLE.read_text().splitlines())
    }
    cost = price
    arms = (LUNA, TERRA)
    experiment = "arms" in config
    checking = grain = False
    if full:
        from eval.terra_luna_400 import (
            CHECK_ARMS,
            GRAIN_ARMS,
            PLAN_ARMS,
            flex_price,
            schedule,
        )
        from src import telemetry

        grain = tuple(config.get("arms", ())) == GRAIN_ARMS
        checking = grain or tuple(config.get("arms", ())) == CHECK_ARMS

        if (
            config.get("tier") != ("default" if checking else "flex")
            or len(cases) != 400
        ):
            raise ValueError("Esperado conjunto completo na tarifa prevista")
        if experiment:
            arms = GRAIN_ARMS if grain else CHECK_ARMS if checking else PLAN_ARMS
            if tuple(config["arms"]) != arms or config["models"] != [LUNA]:
                raise ValueError("Braços ou modelos inesperados")
        cost = telemetry.cost if checking else flex_price
        sample = {i: c["difficulty"] for i, c in cases.items()}
        expected = {
            (i, n, m): p
            for n, i, models in schedule(cases, arms)
            for p, m in enumerate(models, 1)
        }
    data = {}
    for line in (folder / "relatorio.jsonl").read_text().splitlines():
        r = json.loads(line, object_hook=ev.decode)
        key = (r["id"], r["round"], r["arm"] if experiment else r["model"])
        if full and expected.get(key) != r["position"]:
            raise ValueError(f"Par fora do plano: {key}")
        if key in data:
            raise ValueError(f"Turno duplicado: {key}")
        data[key] = r
    if len(data) != len(sample) * 6:
        raise ValueError("Coleta incompleta")
    rows = []
    for i, group in sorted(sample.items()):
        first = data[i, 1, arms[0]]["position"]
        for rnd in range(1, 4):
            pos = first if rnd != 2 else 3 - first
            for side, arm, position in [("A", arms[0], pos), ("B", arms[1], 3 - pos)]:
                r = data[i, rnd, arm]
                model = LUNA if experiment else arm
                if r["model"] != model or (
                    experiment and arm != "plano" and "initial_plan" in r
                ):
                    raise ValueError(f"Intervenção divergente: {i} {rnd} {arm}")
                pairs.verify(cases[i], r, gold, {}, gold)
                calls = [e for e in r["stages"] if "model" in e]
                if (
                    position not in (1, 2)
                    or r["position"] != position
                    or not calls
                    or any(
                        not e["model"].startswith(model)
                        or e["reasoning_effort"]
                        != ("low" if e["stage"] == "geracao" else None)
                        for e in calls
                    )
                ):
                    raise ValueError(f"Condição inválida: {i} {rnd} {model}")
                with patch.object(pairs, "cost", cost):
                    usage = pairs.measure(calls)
                if checking:
                    verdict = r.get("semantic_review", "")
                    reviews = sum(c["stage"] == "consistencia" for c in calls)
                    if (
                        reviews > 1
                        or (side == "A" and (reviews or verdict))
                        or (
                            side == "B"
                            and r["action"] == "sql"
                            and r["sql_executed"]
                            and not verdict
                        )
                        or any(c["tier"] not in (None, "default") for c in calls)
                    ):
                        raise ValueError(f"Revisão incompatível: {i} {rnd} {arm}")
                    if grain:
                        issue = r.get("granularity_issue", "")
                        if (
                            reviews
                            or (
                                issue
                                and (side != "B" or issue not in granularity.ISSUES)
                            )
                            or (bool(issue) != bool(r.get("sql_before_review")))
                            or (verdict in granularity.ISSUES and verdict != issue)
                            or (
                                issue and not any(c["stage"] == "reparo" for c in calls)
                            )
                        ):
                            raise ValueError(f"Alerta incompatível: {i} {rnd} {arm}")
                        usage.update(granularity_issue=issue)
                    usage.update(reviews=reviews, verdict=verdict)
                if experiment:
                    usage.update(
                        arm=arm,
                        source=cases[i]["source"],
                        has_plan=int(bool(r.get("initial_plan"))),
                        known_usd=round(
                            sum(
                                e["cost_usd"]
                                for e in calls
                                if e["cost_usd"] is not None
                            ),
                            10,
                        ),
                        error=r.get("error", ""),
                        **{
                            f"known_{key}": sum(
                                e[key] for e in calls if e[key] is not None
                            )
                            for key in ("input_tokens", "output_tokens")
                        },
                    )
                rows.append(
                    {
                        "id": i,
                        "group": group,
                        "round": rnd,
                        "side": side,
                        "position": position,
                        "model": model,
                        "action": r["action"],
                        "status": r["status"],
                        "match": r.get("match_mode", ""),
                        **{
                            k: int(r[k])
                            for k in (
                                "action_ok",
                                "sql_executed",
                                "result_ok",
                                "correct",
                            )
                        },
                        "elapsed_s": r["elapsed_s"],
                        "repairs": sum(e["stage"] == "reparo" for e in calls),
                        "synthesis": sum(e["stage"] == "sintese" for e in calls),
                        **(
                            {
                                "in_prompt": int(r["in_prompt"]),
                                "retries": len(r["retries"]),
                                "retry_sleep_s": sum(
                                    delay for _, delay in r["retries"]
                                ),
                            }
                            if full
                            else {}
                        ),
                        **usage,
                    }
                )
    return rows


def summarize(rows, groups=("total", "erro", "controle"), *, bootstrap=True):
    summaries, intervals = [], []
    for group in groups:
        subset = [r for r in rows if group == "total" or r["group"] == group]
        for metric in ("correct", "result_ok") if bootstrap else ():
            for ci in pairs.intervals([r | {"correct": r[metric]} for r in subset]):
                if metric == "result_ok" and ci["delta"] != "accuracy_pp":
                    continue
                intervals.append(
                    {
                        "group": group,
                        **ci,
                        "delta": "result_pp" if metric == "result_ok" else ci["delta"],
                    }
                )
        for rnd in range(4):
            for side in "AB":
                selection = [
                    r for r in subset if r["side"] == side and rnd in (0, r["round"])
                ]
                s = pairs.summarize(selection)
                if "reviews" in selection[0]:
                    issues = consistency.ISSUES
                    if "granularity_issue" in selection[0]:
                        issues = granularity.ISSUES
                        s["alerts"] = sum(
                            bool(r["granularity_issue"]) for r in selection
                        )

                    s.update(
                        reviews=sum(r["reviews"] for r in selection),
                        changes=sum(r["verdict"] in issues for r in selection),
                        fallbacks=sum(
                            r["verdict"].startswith("fallback_") for r in selection
                        ),
                    )
                if "arm" in selection[0]:
                    s.update(
                        arm=selection[0]["arm"],
                        has_plan=sum(r["has_plan"] for r in selection),
                        known_usd=round(sum(r["known_usd"] for r in selection), 10),
                        known_input_tokens=sum(
                            r["known_input_tokens"] for r in selection
                        ),
                        known_output_tokens=sum(
                            r["known_output_tokens"] for r in selection
                        ),
                        retries=sum(r["retries"] for r in selection),
                        retry_sleep_s=sum(r["retry_sleep_s"] for r in selection),
                        refusals=sum(r["action"] == "recusar" for r in selection),
                        clarifications=sum(
                            r["action"] == "esclarecer" for r in selection
                        ),
                        exceptions=sum(r["action"] == "erro" for r in selection),
                    )
                summaries.append(
                    {
                        "group": group,
                        "round": rnd,
                        "side": side,
                        **{
                            k: sum(r[k] for r in selection)
                            for k in (
                                "action_ok",
                                "sql_executed",
                                "result_ok",
                                "correct",
                                "repairs",
                                "synthesis",
                            )
                        },
                        "exact": sum(r["match"] == "exato" for r in selection),
                        **s,
                        "mean_s": round(s["total_s"] / s["n"], 5),
                        "usd_per_1000": round(s["cost_usd"] * 1000 / s["n"], 6)
                        if s["cost_usd"] is not None
                        else None,
                    }
                )
    return summaries, intervals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    rows = turns(args.folder)
    summaries, intervals = summarize(rows)
    args.output.mkdir(parents=True, exist_ok=True)
    for name, table in [
        ("turnos", rows),
        ("rodadas", summaries),
        ("intervalos", intervals),
    ]:
        pairs.save(args.output / f"{name}.csv", table)
