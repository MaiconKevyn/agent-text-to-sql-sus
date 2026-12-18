"""Três repetições AB/BA por pergunta contra uma versão anterior verificada."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial
from importlib import import_module
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from time import perf_counter
from types import SimpleNamespace

import duckdb
import yaml

from eval.rescore import decode, replay
from eval.run_eval import encode, evaluate, sha
from eval.scoring import normalize, references, validate_cases
from src import llm, telemetry
from src.agent import TextToSQLAgent
from src.config import ROOT, settings
from src.db import Database
from src.schema_context import load_schema

REFERENCE = ROOT / "eval/results/eval_009/relatorio.json"


def baseline(folder, report, db, *, namespace="original_sih"):
    # Conferir o snapshot antes de importar, inclusive o dicionário anterior.
    for path, digest in report["hashes"].items():
        if path.startswith(("src/", "knowledge/")) and sha(folder / path) != digest:
            raise ValueError(f"Snapshot divergente em {path}")
    spec = spec_from_file_location(namespace, folder / "src/__init__.py")
    package = module_from_spec(spec)
    sys.modules[spec.name] = package
    spec.loader.exec_module(package)
    original = import_module(f"{namespace}.agent")
    provider = import_module(f"{namespace}.llm")
    for name in ("sql_model", "answer_model", "max_repair_attempts", "max_rows_to_llm"):
        if getattr(original.settings, name) != getattr(settings, name):
            raise ValueError(f"Configurações diferentes em {name}")
    # A implementação anterior prepara os próprios parâmetros e faz o parsing.
    # O observador apenas registra a mesma chamada ao SDK usada em B.
    create = partial(telemetry.measured_create, llm.client().chat.completions.create)
    provider._client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=create))
    )
    original.link_values = telemetry.timed("vinculo")(original.link_values)
    return original.TextToSQLAgent(db)


def order(index, iteration):
    return "AB" if (index + iteration) % 2 == 0 else "BA"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--baseline",
        type=Path,
        required=True,
        help="Pasta com src/ e knowledge/ da versão A",
    )
    parser.add_argument(
        "--baseline-config",
        type=Path,
        default=REFERENCE,
        help="Manifesto de hashes da versão A (padrão: relatório 9)",
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--controle", type=Path, help="Conjunto independente em YAML")
    args = parser.parse_args()
    report = json.loads(REFERENCE.read_text(), object_hook=decode)
    manifest = json.loads(args.baseline_config.read_text())
    if manifest.get("reference", sha(REFERENCE)) != sha(REFERENCE):
        raise ValueError("Referência divergente na versão A")
    spec = yaml.safe_load(settings.ground_truth_file.read_text())
    cases = spec["cases"]
    validate_cases(cases)
    if [c["id"] for c in cases] != [r["id"] for r in report["results"]]:
        raise ValueError("Conjunto ou ordem diferentes da baseline")
    path = "eval/ground_truth.yaml"
    if not sha(ROOT / path) == report["hashes"][path] == manifest["hashes"][path]:
        raise ValueError(f"Régua diferente em {path}")
    # A e B usam o mesmo comparador. Exigir paridade antes de aceitar uma correção.
    path = "eval/scoring.py"
    if manifest["hashes"][path] not in (report["hashes"][path], sha(ROOT / path)):
        raise ValueError("Comparador da versão A desconhecido")
    if sha(ROOT / path) != report["hashes"][path]:
        for old, new in zip(report["results"], replay(report), strict=True):
            if any(
                old[k] != new[k]
                for k in ("correct", "result_ok", "action_ok", "status")
            ):
                raise ValueError(f"Pontuação histórica divergente em {old['id']}")
    db = Database()
    try:
        base = db.run(
            "SELECT count(*),min(dt_saida),max(dt_saida) FROM internacao"
        ).rows[0]
        config = dict(
            model=settings.sql_model,
            answer_model=settings.answer_model,
            workers=8,
            benchmark=spec["version"],
            base=list(map(str, base)),
            duckdb=duckdb.__version__,
        )
        if any(config[k] != report[k] for k in config if k != "base") or config[
            "base"
        ] != list(map(str, report["base"])):
            raise ValueError(f"Ambiente diferente da referência: {config}")
        agents = {"A": baseline(args.baseline, manifest, db), "B": TextToSQLAgent(db)}
        examples = {normalize(e["question"]) for e in load_schema()["examples"]}
        gold = report["gold_rows"]
        if args.controle:
            control = args.controle.resolve()
            spec = yaml.safe_load(control.read_text())
            seen = examples | {normalize(c["question"]) for c in cases}
            cases = spec["cases"]
            questions = {normalize(c["question"]) for c in cases}
            if seen & questions or len(questions) != len(cases):
                raise ValueError("Pergunta repetida no controle")
            gold = references(db, cases)
            config.update(
                benchmark=spec["version"], control=str(control.relative_to(ROOT))
            )
        if set(gold) != {c["id"] for c in cases if c.get("gold_sql")}:
            raise ValueError("Gabaritos congelados incompletos")
        files = [
            settings.schema_file,
            settings.ground_truth_file,
            *sorted((ROOT / "src").rglob("*.py")),
            *(
                ROOT / "eval" / name
                for name in ("paired.py", "run_eval.py", "scoring.py")
            ),
        ]
        if args.controle:
            files.append(control)
        config.update(
            reference=sha(REFERENCE),
            baseline_manifest=sha(args.baseline_config),
            hashes={str(f.relative_to(ROOT)): sha(f) for f in files},
        )
        folder = args.output
        folder.mkdir(parents=True, exist_ok=True)
        if args.controle:
            frozen = folder / "gold.json"
            content = (
                json.dumps(gold, default=encode, indent=2, ensure_ascii=False) + "\n"
            )
            if not frozen.exists():
                frozen.write_text(content)
            if frozen.read_text() != content:
                raise ValueError("Gabarito do controle mudou")
            config["gold_sha256"] = sha(frozen)
        meta = folder / "config.json"
        if meta.exists() and json.loads(meta.read_text()) != config:
            raise ValueError("Configuração mudou. Use outra pasta.")
        meta.write_text(json.dumps(config, indent=2, ensure_ascii=False) + "\n")
        with ThreadPoolExecutor(config["workers"]) as pool:
            for n in range(3):
                start = perf_counter()
                raw = folder / f"rodada_{n + 1}"
                raw.mkdir(exist_ok=True)

                def pair(index, case):
                    path = raw / f"{index:03}.json"
                    if path.exists():
                        return json.loads(path.read_text())
                    key = case["id"]
                    record = {"id": key, "round": n + 1, "order": order(index, n)}
                    for side in record["order"]:
                        record[side] = evaluate(
                            agents[side], case, gold.get(key), examples
                        )
                    tmp = path.with_suffix(".tmp")
                    tmp.write_text(
                        json.dumps(record, default=encode, ensure_ascii=False)
                    )
                    tmp.replace(path)
                    return record

                jobs = [pool.submit(pair, i, c) for i, c in enumerate(cases)]
                scores = {"A": 0, "B": 0}
                for count, job in enumerate(as_completed(jobs), 1):
                    r = job.result()
                    for side in scores:
                        scores[side] += r[side]["correct"]
                    print(
                        n + 1,
                        count,
                        r["id"],
                        r["A"]["status"],
                        r["B"]["status"],
                        scores,
                        round(perf_counter() - start, 1),
                        flush=True,
                    )
    finally:
        db.close()


if __name__ == "__main__":
    main()
