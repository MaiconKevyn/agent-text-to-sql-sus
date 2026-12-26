"""Simula seletores com revisões neutras congeladas. Não chama a API."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from eval.regras_semanticas import nodes
from eval.selecao_revisao import (
    KEY,
    OUT,
    REVIEW,
    ROOT,
    audit,
    contrast,
    csv_index,
    inputs,
    intervals,
    key,
    resources,
    save,
    sensitivity,
    tiebreak,
)

DEST = ROOT / "selecao_hibrida"
# Mesmas cotas de 124 revisões da comparação anterior. Não dependem dos pareceres.
QUOTAS = {"v32": (22, 19, 22), "geo": (13, 25, 23)}
MODES = ("rules", "confirm", "uncovered", "structure", "hybrid", "all")


def features(con, sql):
    """Sinais estruturais de população, denominador e escopo, sem avaliar resultados."""
    tree = json.loads(
        con.execute(
            "SELECT json_serialize_sql(?,skip_null:=true,skip_empty:=true)", [sql]
        ).fetchone()[0]
    )
    if tree.get("error"):
        return "parse"
    flags = set()
    selects = 0
    for n in nodes(tree):
        selects += n.get("type") == "SELECT_NODE"
        if n.get("type") == "CONJUNCTION_OR":
            flags.add("or")
        if n.get("class") in {"WINDOW", "CASE"}:
            flags.add(n["class"].lower())
        if n.get("function_name") in {"/", "//"}:
            flags.add("ratio")
        if n.get("filter"):
            flags.add("filter")
    if selects > 1:
        flags.add("multiple")
    return "+".join(sorted(flags))


def prepare(out):
    import duckdb

    from eval.revisao_pareada import load

    private = out / "rodada_local"
    private.mkdir(exist_ok=True)
    audit(private)
    if (private / "confianca.csv").read_bytes() != (OUT / "confianca.csv").read_bytes():
        raise ValueError("Pareceres divergentes")
    items, keys, _ = load(REVIEW)
    with duckdb.connect() as con:
        flags = [
            {**dict(zip(KEY, k, strict=True)), "risk": features(con, x["sql"])}
            for k, x in zip(keys, items, strict=True)
            if x["sql"]
        ]
    save(out / "sinais.csv", sorted(flags, key=key))


def decide(mode, rule, risk, verdict):
    """O callback de parecer só é consultado dentro do filtro de cada política."""
    uncertain = rule == "incerto"
    violation = rule not in {"incerto", "correto"}
    if mode == "all":
        return "alert" if verdict() else "other"
    if violation:
        if mode == "confirm":
            return "alert" if verdict() else "excluded"
        return "direct"
    if mode == "uncovered" and uncertain and verdict():
        return "alert"
    if mode in ("structure", "hybrid") and risk:
        if mode == "hybrid" and verdict():
            return "alert"
        return "risk"
    return "uncovered" if uncertain else "other"


def plan(mode, signals, positive, *, quotas=QUOTAS):
    if mode not in MODES:
        raise ValueError(mode)
    calls = set()
    selected = {}
    tiers = defaultdict(list)
    blocks = []

    def consult(k):
        calls.add(k)
        return k in positive

    for k, (rule, risk) in signals.items():
        level = decide(mode, rule, risk, lambda k=k: consult(k))
        tiers[k[0], int(k[2]), level].append(k)
    for group, limits in quotas.items():
        for n, limit in enumerate(limits, 1):
            left = limit
            for level in ("direct", "alert", "risk", "uncovered", "other"):
                pool = tiers[group, n, level]
                take = min(left, len(pool))
                if take:
                    ordered = sorted(pool, key=tiebreak)
                    selected.update(dict.fromkeys(ordered[:take], level))
                    blocks.append((group, n, "rules", sorted(pool), take))
                    left -= take
            if left:
                raise ValueError("Cota incompleta")
    return selected, calls, blocks


def grades(rows, picks, a, b):
    for r in rows:
        item = {f: r[f] for f in KEY}
        for col, mode in zip("ABC", ("base", a, b), strict=True):
            source = "B" if key(r) in picks.get(mode, {}) else "A"
            for suffix in ("", "_sql"):
                item[col + suffix] = r[source + suffix]
        yield item


def summarize(out):
    rows, candidates = inputs(OUT)
    risks = csv_index(out / "sinais.csv")
    if set(risks) != {k for k, _, _ in candidates}:
        raise ValueError("Identidades divergentes")
    signals = {k: (rule, risks[k]["risk"]) for k, rule, _ in candidates}
    positive = {k for k, _, score in candidates if score is not None}
    picks, calls = {}, {}
    metrics, costs, ties, estimates = [], [], [], []
    for mode in MODES:
        pick, remote, blocks = plan(mode, signals, positive)
        picks[mode], calls[mode] = pick, remote
        if len(pick) != 124:
            raise ValueError("Orçamento divergente")
        for result in sensitivity(blocks, rows):
            if result["arm"] == "rules":
                result.pop("arm")
                ties.append({"mode": mode, **result})
        for stage, ids in [("B", pick), ("D", remote)]:
            if ids:
                costs.append(
                    {
                        "mode": mode,
                        **resources([r for r in rows if key(r) in ids], stage),
                    }
                )
        data = list(grades(rows, picks, mode, mode))
        for group in ("total", "v32", "geo"):
            for n in ("total", 1, 2, 3):
                part = [
                    r
                    for r in data
                    if group in ("total", r["group"]) and n in ("total", r["round"])
                ]
                ids = {key(r) for r in part}
                selected = ids & pick.keys()
                review = [r for r in rows if key(r) in selected]
                local = ids & remote
                stages = [r for r in rows if key(r) in local]
                usd = sum(r["B_cost_usd"] for r in review)
                triage = sum(r["D_cost_usd"] for r in stages)
                metrics.append(
                    dict(
                        mode=mode,
                        group=group,
                        round=n,
                        decisions=len(local),
                        missing=sum(r["D_missing"] for r in stages),
                        reviews=len(selected),
                        direct=sum(pick[k] == "direct" for k in selected),
                        alerts=sum(pick[k] == "alert" for k in selected),
                        errors=sum(1 - r["A"] for r in review),
                        changed=sum(r["B_review"] == "revise" for r in review),
                        failed=sum(bool(r["B_error"]) for r in review),
                        **contrast(part, "A", "B"),
                        review_usd=usd,
                        decisions_usd=triage,
                        total_usd=usd + triage,
                        per_1k_usd=(usd + triage) * 1000 / len(part),
                    )
                )
    for a, b in [
        ("rules", "confirm"),
        ("rules", "uncovered"),
        ("structure", "hybrid"),
        ("rules", "hybrid"),
        ("all", "hybrid"),
        ("all", "uncovered"),
    ]:
        data = list(grades(rows, picks, a, b))
        ci = list(intervals(data))
        for name, x, y, interval in [
            (a, "A", "B", ci[0]),
            (b, "A", "C", ci[1]),
            (b, "B", "C", ci[2]),
        ]:
            left = "base" if x == "A" else a
            stat = contrast(data, x, y)
            stat.update(
                {
                    "from": left,
                    "to": name,
                    "low": interval["low"],
                    "high": interval["high"],
                }
            )
            if stat not in estimates:
                estimates.append(stat)
    turns = []
    for r in rows:
        k = key(r)
        if k not in signals:
            continue
        item = {f: r[f] for f in KEY}
        item["rule"] = signals[k][0]
        for mode in MODES:
            item[mode + "_call"] = int(k in calls[mode])
            item[mode] = picks[mode].get(k, "")
        turns.append(item)
    for name, values in [
        ("metricas", metrics),
        ("recursos", costs),
        ("turnos", turns),
        ("contrastes", estimates),
        ("desempates", ties),
    ]:
        save(out / (name + ".csv"), values)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, nargs="?", default=DEST)
    parser.add_argument("--auditar", action="store_true")
    args = parser.parse_args()
    args.out.mkdir(exist_ok=True, parents=True)
    if args.auditar:
        prepare(args.out)
    summarize(args.out)
