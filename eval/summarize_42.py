"""Revalida e compara a etapa 4.2 com os resultados locais, sem rede."""

import argparse
from pathlib import Path
from statistics import mean, median

from eval.geografia_42 import MODES, ROOT, cases, gold_rows, order, read, sha
from eval.summarize_pairs import intervals, measure, p95, save, verify
from src.agent import GEOGRAPHY_QUESTION


def turns(folder):
    meta = read(folder / "config.json")
    for name, digest in meta["hashes"].items():
        source = folder / "snapshot_inicial" / name
        if sha(source if source.is_file() else ROOT / name) != digest:
            raise ValueError(f"Arquivo alterado: {name}")
    if sha(folder / "gold.json") != meta["gold_sha"]:
        raise ValueError("Gabarito alterado")
    gold = gold_rows(folder)
    items = [(g, c) for g, cs in cases().items() for c in cs]
    for i, (group, case) in enumerate(items):
        key = case["id"]
        for n in range(3):
            triple = read(folder / f"rodada_{n + 1}/{key}.json")
            if (triple["id"], triple["round"], triple["order"]) != (
                key,
                n + 1,
                order(i, n),
            ):
                raise ValueError(f"Trio inválido: {key}")
            rows = []
            for side in MODES:
                r = triple[side]
                verify(case, r, gold, {}, gold)
                events = r["stages"]
                dm = next((e for e in events if e["stage"] == "decisions"), {})
                generated = any(e["stage"] == "geracao" for e in events)
                asked = r["action"] == "esclarecer"
                if asked and (
                    r.get("predicted_sql") or r["answer"] != GEOGRAPHY_QUESTION
                ):
                    raise ValueError(f"Esclarecimento inválido: {key}")
                if dm:
                    dm["reasoning_tokens"] = 0
                rows.append(
                    dict(
                        group=group,
                        id=key,
                        category=case["category"],
                        round=n + 1,
                        order=triple["order"],
                        side=side,
                        correct=int(r["correct"]),
                        action_ok=int(r["action_ok"]),
                        result_ok=r["result_ok"],
                        status=r.get("error", r["status"]),
                        expected=r["expected_action"],
                        action=r["action"],
                        early=asked and not generated,
                        generated=generated,
                        decision=bool(dm),
                        choice=dm.get("choice"),
                        confidence=dm.get("confidence"),
                        decision_s=dm.get("elapsed_s"),
                        elapsed_s=r["elapsed_s"],
                        **measure(events),
                    )
                )
            known = all(r["cost_usd"] is not None for r in rows)
            for row in rows:
                yield dict(row, complete_cost=known)


def summarize(rows):
    times = [r["elapsed_s"] for r in rows]
    known = [r for r in rows if r["complete_cost"]]
    cost = sum(r["cost_usd"] for r in known)
    return dict(
        n=len(rows),
        correct=sum(r["correct"] for r in rows),
        action_ok=sum(r["action_ok"] for r in rows),
        result_ok=sum(r["result_ok"] is True for r in rows),
        early=sum(r["early"] for r in rows),
        false_early=sum(r["early"] and not r["action_ok"] for r in rows),
        decisions=sum(r["decision"] for r in rows),
        generated=sum(r["generated"] for r in rows),
        mean_s=mean(times),
        median_s=median(times),
        p95_s=p95(times),
        complete=len(known),
        cost_usd=cost,
        per_1k=1000 * cost / len(known),
        per_1k_correct=1000 * cost / sum(r["correct"] for r in known),
    )


def main(folder):
    data = list(turns(folder))
    save(folder / "turnos.csv", data)
    results, bounds = [], []
    for group in ("geografia", "ambiguo", "principal", "controle"):
        subset = [
            r
            for r in data
            if r["group"] == group
            or (
                group == "ambiguo"
                and r["group"] == "geografia"
                and r["expected"] == "esclarecer"
            )
        ]
        for n in (1, 2, 3, "total"):
            for s in MODES:
                rows = [
                    r for r in subset if r["side"] == s and n in ("total", r["round"])
                ]
                results.append(dict(group=group, round=n, side=s, **summarize(rows)))
        for s in "BC":
            pair = [
                dict(r, side="A" if r["side"] == "A" else "B")
                for r in subset
                if r["side"] in ("A", s)
            ]
            values = intervals(pair)
            if any(not r["complete_cost"] for r in pair):
                values = [v for v in values if v["delta"] != "usd_per_turn"]
                values.extend(
                    v
                    for v in intervals([r for r in pair if r["complete_cost"]])
                    if v["delta"] == "usd_per_turn"
                )
            bounds.extend(dict(group=group, side=s, **v) for v in values)
    save(folder / "rodadas.csv", results)
    save(folder / "intervalos.csv", bounds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    main(parser.parse_args().folder)
