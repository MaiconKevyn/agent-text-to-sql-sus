"""Reanálise local da seleção de revisões neutras. Sem chamadas a modelos."""

import argparse
import csv
from collections import defaultdict
from hashlib import sha256
from pathlib import Path
from random import Random
from statistics import mean, median

from eval.resumo_revisao_pareada import contrast, intervals, public
from eval.summarize_pairs import p95, save

ROOT = Path(__file__).parent / "results"
REVIEW = ROOT / "revisao_pareada"
RULES = ROOT / "reparo_filtros"
OUT = ROOT / "selecao_revisao"
KEY = ("group", "id", "round", "choice", "side")
SEED = 6204
ALERT = {"populacao", "denominador", "escopo"}


def key(r):
    return tuple(str(r[k]) for k in KEY)


def index(rows):
    result = {}
    for r in rows:
        if key(r) in result:
            raise ValueError("Chave repetida")
        result[key(r)] = r
    return result


def csv_index(path):
    with path.open() as f:
        return index(csv.DictReader(f))


def audit(out):
    """Reconstruir os sinais privados, conferir as revisões e publicar só a confiança."""
    import duckdb

    from eval.filtros import local
    from eval.resumo_revisao_pareada import checked, collect, load, read

    saved = index(public(REVIEW))
    if index(collect(REVIEW)) != saved:
        raise ValueError("Notas ou telemetria divergentes")
    items, keys, events = load(REVIEW)
    private = REVIEW / "rodada_local"
    seal = read(private / "seal.json")
    scores = []
    with duckdb.connect() as con:
        for i, (x, k, e) in enumerate(zip(items, keys, events, strict=True)):
            if local(con, x) != (x["regra"], x["motivo"]):
                raise ValueError("Regra divergente")
            if x["sql"] and not e:
                e = checked(private / f"extra_{i}.json", seal)
            if e and e["choice"] in ALERT:
                scores.append(
                    {**dict(zip(KEY, k, strict=True)), "confidence": e["confidence"]}
                )
    save(out / "confianca.csv", sorted(scores, key=key))


def inputs(out):
    for folder, expected in [
        (RULES, "64c4d2772f1454935e21785baacc4065c994494610ffa45a416a925886462c4a"),
        (REVIEW, "70262bd23e5b22853f14a3741cd4d451405fe79b7e493fe19fdddd6ad66fbff0"),
    ]:
        if sha256((folder / "turnos.csv").read_bytes()).hexdigest() != expected:
            raise ValueError("Coleta alterada")
    rules = csv_index(RULES / "turnos.csv")
    scores = csv_index(out / "confianca.csv")
    rows = public(REVIEW)
    if rules.keys() != index(rows).keys() or scores.keys() != {
        key(r) for r in rows if r["diagnosis"] in ALERT and r["status"] == "ok"
    }:
        raise ValueError("Conjuntos de sinais divergentes")
    candidates = []
    for r in rows:
        k = key(r)
        if not r["order"]:
            continue
        rule = rules[k]["rule"]
        score = float(scores[k]["confidence"]) if k in scores else None
        if score is not None and not 0 <= score <= 1:
            raise ValueError("Confiança inválida")
        candidates.append((k, rule, score))
    if len(candidates) != 1861 or len(scores) != 124:
        raise ValueError("Cobertura divergente")
    return rows, candidates


def pools(candidates, budget):
    """Separar inclusões certas e empates na fronteira, sem consultar as notas."""
    strata = defaultdict(list)
    for k, rule, score in candidates:
        strata[k[0], k[2]].append((k, rule, score))
    for (group, n), items in sorted(strata.items()):
        local = defaultdict(list)
        decisions = defaultdict(list)
        for k, rule, score in items:
            local[{"incerto": 1, "correto": 2}.get(rule, 0)].append(k)
            if score is not None:
                decisions[-score].append(k)
        quota = len(local[0]) if budget == 4 else sum(map(len, decisions.values()))
        for arm, tiers in [("rules", local), ("decisions", decisions)]:
            remaining = quota
            for priority, keys in sorted(tiers.items()):
                if not remaining:
                    break
                take = min(remaining, len(keys))
                yield group, n, arm, sorted(keys), take
                remaining -= take
            if remaining:
                raise ValueError("Alertas insuficientes")


def tiebreak(k):
    return sha256("|".join((str(SEED), *k)).encode()).digest()


def select(blocks):
    selected = {"rules": set(), "decisions": set()}
    for _, _, arm, keys, take in blocks:
        selected[arm].update(sorted(keys, key=tiebreak)[:take])
    return selected


def replay(rows, selected):
    # A = original, B = regras, C = Decisions. O único revisor é B da coleta anterior.
    for r in rows:
        k = key(r)
        record = {f: r[f] for f in KEY}
        for suffix in ("", "_sql"):
            record["A" + suffix] = r["A" + suffix]
            for a, arm in [("B", "rules"), ("C", "decisions")]:
                pick = k in selected[arm]
                record[arm] = int(pick)
                record[a + suffix] = r[("B" if pick else "A") + suffix]
        yield record


def sensitivity(blocks, rows, repetitions=10000):
    source = index(rows)
    rng = Random(SEED)
    for arm in ("rules", "decisions"):
        draws = []
        fixed = []
        for _, _, side, keys, take in blocks:
            if arm != side:
                continue
            effects = [source[k]["B"] - source[k]["A"] for k in keys]
            if len(effects) == take:
                fixed.extend(effects)
            else:
                draws.append((effects, take))
        samples = []
        for _ in range(repetitions if draws else 1):
            effects = fixed.copy()
            for pool, take in draws:
                effects.extend(rng.sample(pool, take))
            samples.append((effects.count(1), effects.count(-1), sum(effects)))
        for metric, values in zip(
            ("gains", "losses", "net"), zip(*samples), strict=True
        ):
            v = sorted(values)
            yield {
                "arm": arm,
                "metric": metric,
                "draws": len(v),
                "mean": mean(v),
                "p025": v[int(0.025 * len(v))],
                "p975": v[int(0.975 * len(v))],
            }


def resources(rows, arm):
    times = [r[arm + "_s"] for r in rows]
    return dict(
        stage=arm,
        n=len(times),
        mean=mean(times),
        median=median(times),
        p95=p95(times),
        **{
            m: sum(r[arm + "_" + m] for r in rows)
            for m in ("calls", "missing", "input_tokens", "output_tokens", "cost_usd")
        },
    )


def report(out):
    rows, candidates = inputs(out)
    turns, metrics, cis, ties, costs = [], [], [], [], []
    costs.append(
        dict(
            budget="both",
            selector="decisions",
            **resources([r for r in rows if r["order"]], "D"),
        )
    )
    for budget in (4, 124):
        blocks = list(pools(candidates, budget))
        selected = select(blocks)
        for arm, chosen in selected.items():
            if len(chosen) != budget:
                raise ValueError("Orçamento divergente")
            costs.append(
                dict(
                    budget=budget,
                    selector=arm,
                    **resources([r for r in rows if key(r) in chosen], "B"),
                )
            )
        data = list(replay(rows, selected))
        turns.extend(
            dict(budget=budget, **r) for r in data if r["rules"] or r["decisions"]
        )
        ties.extend(dict(budget=budget, **r) for r in sensitivity(blocks, rows))
        for group in ("total", "v32", "geo"):
            subset = [r for r in data if group in ("total", r["group"])]
            cis.extend(dict(budget=budget, group=group, **c) for c in intervals(subset))
            for n in ("total", 1, 2, 3):
                part = [r for r in subset if n in ("total", r["round"])]
                counts = {s: sum(r[s] for r in part) for s in selected}
                if counts["rules"] != counts["decisions"]:
                    raise ValueError("Cotas divergentes")
                for a, b in ("AB", "AC", "BC"):
                    metrics.append(
                        dict(
                            budget=budget,
                            group=group,
                            round=n,
                            reviews=counts["rules"],
                            overlap=sum(r["rules"] * r["decisions"] for r in part),
                            **{
                                s + "_errors": sum(r[s] * (1 - r["A"]) for r in part)
                                for s in selected
                            },
                            **contrast(part, a, b),
                        )
                    )
    for name, values in [
        ("selecionados", turns),
        ("metricas", metrics),
        ("intervalos", cis),
        ("desempates", ties),
        ("recursos", costs),
    ]:
        save(out / (name + ".csv"), values)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, nargs="?", default=OUT)
    parser.add_argument("--auditar", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if args.auditar:
        audit(args.out)
    report(args.out)
