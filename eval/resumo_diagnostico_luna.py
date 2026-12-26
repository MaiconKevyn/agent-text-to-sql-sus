"""Confere a ablação do diagnóstico sem chamadas aos modelos."""

import argparse
from collections import Counter
from pathlib import Path

import yaml

from eval import run_eval as ev
from eval.ablacao_luna import LIMITS
from eval.diagnostico_luna import ARMS, OUT, collect, config
from eval.resumo_ablacao_luna import reports, turn, verify
from eval.selecao_revisao import ALERT
from eval.summarize_pairs import read, save


def audit(rows):
    by_key = {(r["arm"], r["round"], r["id"]): r for r in rows}
    ids = {r["id"] for r in rows}
    if len(by_key) != 4800 or len(rows) != 4800 or len(ids) != 400:
        raise ValueError("Grade incompleta")
    counts = Counter((r["arm"], r["round"]) for r in rows if r["review"])
    if counts != {(a, j): q for a in "BCD" for j, q in enumerate(LIMITS["v32"], 1)}:
        raise ValueError("Cota divergente")
    for i in ids:
        for n in range(1, 4):
            a, b, c, d = [by_key[arm, n, i] for arm in ARMS]
            if (
                a["decision"]
                or b["decision"]
                or a["review"]
                or c["priority"] != d["priority"]
                or c["decision"] != d["decision"]
            ):
                raise ValueError("Intervenções divergentes")
            if any(r["diagnosis"] for r in (a, b, c)) or (d["diagnosis"] in ALERT) != (
                d["priority"] == "alert"
            ):
                raise ValueError("Parecer fora do tratamento")
            for r in (a, b, c, d):
                if (r["initial"], r["initial_sql"]) != (a["full"], a["sql"]):
                    raise ValueError("Original divergente")
                if r["execution"] != "sql" and (r["full"], r["sql"]) != (
                    a["full"],
                    a["sql"],
                ):
                    raise ValueError("Alteração sem execução")
            if not d["diagnosis"] and any(c[k] != d[k] for k in c if k != "arm"):
                raise ValueError("Revisão neutra não compartilhada")


def main(out):
    spec = yaml.safe_load(ev.BENCHMARK.read_text())
    cases = {c["id"]: c for c in spec["cases"]}
    snapshot = read(ev.SNAPSHOT)
    cfg = read(out / "config.json")
    if cfg != config(cases, snapshot["internacoes"]):
        raise ValueError("Manifesto divergente")
    gold = {i: g["rows"] for i, g in snapshot["cases"].items()}
    ev.check_snapshot(spec, snapshot["internacoes"], gold)
    records = collect(out, cases)
    rows = [
        {
            **turn(key, cases[key[2]], gold[key[2]], r),
            "diagnosis": r.get("diagnosis", ""),
        }
        for key, r in sorted(records.items())
    ]
    audit(rows)
    save(out / "turnos.csv", rows)
    for name, summary in reports(rows, cfg):
        save(out / name, summary)
    # Contabilizar cada chamada uma única vez, inclusive as execuções das edições.
    calls = []
    for name in ("base1", "base2", "base3", "decisions", "reviews"):
        for p in (out / "rodada_local" / name).glob("*.json"):
            r = read(p)
            calls.extend(
                s
                for s in r.get("stages", [r]) + r.get("execution", {}).get("stages", [])
                if "model" in s
            )
    print(
        "Chamadas medidas",
        len(calls),
        "sem custo",
        sum(s["cost_usd"] is None for s in calls),
        "USD conhecidos",
        round(sum(s["cost_usd"] or 0 for s in calls), 9),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=OUT)
    parser.add_argument("--conferir", action="store_true")
    args = parser.parse_args()
    if args.conferir:
        verify(args.out, arms=ARMS, audit=audit)
    else:
        main(args.out)
