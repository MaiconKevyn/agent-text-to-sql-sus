"""Reavalia as mesmas linhas sem banco ou modelo. Uso: python -m eval.rescore [relatorio.json]"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from eval import resultados  # noqa: E402
from eval.run_eval import CONTROL, SNAPSHOTS, decode, encode, metrics, sha  # noqa: E402
from eval.scoring import score, validate_cases  # noqa: E402
from src.config import settings  # noqa: E402


def replay(report, archived=None):
    if "gold_rows" not in report:
        raise ValueError(
            "Relatório legado sem linhas congeladas. Use o avaliador daquela versão."
        )
    if report["n_cases"] != len(report["results"]):
        raise ValueError("Relatório incompleto")
    source = next(
        (
            p
            for p in (*SNAPSHOTS, settings.ground_truth_file, CONTROL)
            if report["hashes"].get(f"eval/{p.name}") == sha(p)
        ),
        None,
    )
    if (
        source is None
        and archived
        and archived.exists()
        and sha(archived) == report["hashes"].get("eval/ground_truth.yaml")
    ):
        source = archived
    if source is None:
        raise ValueError("O conjunto mudou. Restaure a versão com o hash do relatório.")
    spec = yaml.safe_load(source.read_text(encoding="utf-8"))
    validate_cases(spec["cases"])
    cases = {c["id"]: c for c in spec["cases"]}
    if len({r["id"] for r in report["results"]}) != report["n_cases"]:
        raise ValueError("IDs repetidos")
    rescored = []
    for record in report["results"]:
        key = record["id"]
        case = cases[key]
        if case["question"] != record["question"]:
            raise ValueError(f"Enunciado divergente em {key}")
        copy = {
            k: v
            for k, v in record.items()
            if k
            not in (
                "match_mode",
                "missing_caveats",
                "gold_sample",
                "pred_sample",
                "gold_n_rows",
                "pred_n_rows",
            )
        }
        rescored.append(
            score(case, copy, report["gold_rows"].get(key), record.get("pred_rows"))
        )
    return rescored


def revise(report, path):
    """Produz nova pontuação, preservando a rodada original e todas as predições."""
    source = next(
        (p for p in SNAPSHOTS if f"eval/{p.name}" in report["hashes"]),
        settings.ground_truth_file,
    )
    spec = yaml.safe_load(source.read_text())
    snapshot_path = SNAPSHOTS.get(source, source.with_name("gold_snapshot.json"))
    snap = json.loads(snapshot_path.read_text(), object_hook=decode)
    if snap["sha256"] != sha(source) or snap["internacoes"] != report["base"][0]:
        raise ValueError("Snapshot desatualizado ou de outra população")
    # Exige os mesmos IDs e enunciados em toda a rodada. replay também verifica as perguntas.
    if [c["id"] for c in spec["cases"]] != [r["id"] for r in report["results"]]:
        raise ValueError("A revisão exige o lote completo com os mesmos IDs")
    if any(
        snap["cases"][r["id"]]["action"] != r["expected_action"]
        for r in report["results"]
    ):
        raise ValueError("O tipo de ação mudou")
    data = dict(
        report,
        benchmark=spec["version"],
        source_run=report["run"],
        note=f"Reavaliação offline da execução {report['run']} · mesmas respostas",
        command=f"python -m eval.rescore {path} --revisar",
        timestamp=datetime.now().astimezone().isoformat(timespec="seconds"),
        hashes={
            **report["hashes"],
            f"eval/{source.name}": sha(source),
            "eval/scoring.py": sha(Path(__file__).with_name("scoring.py")),
            "eval/rescore.py": sha(Path(__file__)),
            f"eval/{snapshot_path.name}": sha(snapshot_path),
        },
        gold_rows={
            k: v["rows"] for k, v in snap["cases"].items() if v["action"] == "sql"
        },
    )
    rows = replay(data)
    folder, number = resultados.abrir_execucao()
    data.update(run=number, results=rows, **metrics(rows))
    (folder / "relatorio.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2, default=encode)
    )
    resultados.escrever_resumo(folder, data, data["command"], data["note"])
    resultados.reescrever_indice()
    print("Revisão gravada em", folder)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "path", nargs="?", type=Path, default=resultados.ultimo_relatorio()
    )
    parser.add_argument(
        "--revisar",
        action="store_true",
        help="Reaplica o snapshot atual ao lote completo, em outra pasta.",
    )
    args = parser.parse_args()
    path = args.path
    if not path:
        print("Sem relatório disponível.")
        return 2
    report = json.loads(path.read_text(encoding="utf-8"), object_hook=decode)
    try:
        rows = replay(report, path.with_name("ground_truth.yaml"))
        if args.revisar:
            rows = revise(report, path)
    except (ValueError, KeyError) as exc:
        print(exc)
        return 2
    changed = [
        r["id"]
        for old, r in zip(report["results"], rows)
        if any(
            old.get(k) != r.get(k)
            for k in ("correct", "result_ok", "status", "match_mode")
        )
    ]
    print(metrics(rows))
    print("Casos com pontuação alterada", len(changed), *changed)
    return int(bool(changed) and not args.revisar)


if __name__ == "__main__":
    raise SystemExit(main())
