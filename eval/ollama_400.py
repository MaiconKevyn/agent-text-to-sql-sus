"""SIHRD9 v3.2 em três rodadas locais. Só substitui a geração do agente no avaliador."""

import argparse
import csv
import fcntl
import json
import time
from pathlib import Path
from unittest.mock import patch

import httpx
import yaml

from eval import run_eval as ev
from eval.terra_luna_400 import MAX_OUTPUT, SEEDS, schedule, sources, validate
from src import agent, llm

HOST = "http://127.0.0.1:11434/api/"
OPTIONS = {"num_ctx": 32768, "num_predict": MAX_OUTPUT, "temperature": 0.2}
STAGES = {
    "geracao_sql": "generation",
    "correcao_sql": "repair",
    "resposta": "synthesis",
}


class Local:
    def __init__(self, client, model):
        self.client = client
        self.model = model
        self.events = []
        self.seed = 0

    def begin(self, rnd, position):
        self.seed = rnd * 100000 + position * 10
        self.events = []

    def complete(
        self,
        *,
        system,
        messages,
        model,
        schema=None,
        schema_name="resposta",
        reasoning_effort=None,
    ):
        stage = STAGES[schema_name]
        if (stage == "synthesis") != (schema is None):
            raise ValueError("Contrato inesperado")
        req = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, *messages],
            "stream": False,
            "think": False,
            "options": {**OPTIONS, "seed": self.seed + len(self.events)},
        }
        if schema is not None:
            req["format"] = schema
        event = {"stage": stage, "seed": req["options"]["seed"]}
        self.events.append(event)
        start = time.perf_counter()
        try:
            response = self.client.post("chat", json=req)
            response.raise_for_status()
            result = response.json()
            for key in (
                "prompt_eval_count",
                "prompt_eval_cached_count",
                "eval_count",
                "done_reason",
                "load_duration",
            ):
                event[key] = result.get(key)
            if result.get("model") != self.model or not result.get("done"):
                raise RuntimeError("Resposta de outro modelo ou incompleta")
            if result.get("done_reason") != "stop":
                raise ValueError("Saída interrompida")
            content = result["message"]["content"]
            return llm.carrega(content) if schema is not None else content
        except Exception as error:
            event["error"] = type(error).__name__
            raise
        finally:
            event["elapsed_s"] = round(time.perf_counter() - start, 4)


def get(client, path):
    result = client.get(path)
    result.raise_for_status()
    return result.json()


def identify(client, model):
    (item,) = [m for m in get(client, "tags")["models"] if m["name"] == model]
    if item.get("remote_host") or item.get("remote_model") or "cloud" in model:
        raise ValueError("Somente pesos locais")
    return {k: item[k] for k in ("name", "digest", "size", "details")}


def row_for(rec, events, rnd, position):
    row = {
        "id": rec["id"],
        "group": rec["difficulty"],
        "round": rnd,
        "position": position,
        "action": rec["action"],
        "status": rec["status"],
        "error": rec.get("error", ""),
        "elapsed_s": rec["elapsed_s"],
        "calls": len(events),
    }
    for field in ("action_ok", "sql_executed", "result_ok", "correct", "in_prompt"):
        row[field] = int(rec[field])
    for stage in STAGES.values():
        calls = [v for v in events if v["stage"] == stage]
        row[stage] = len(calls)
        row[stage + "_s"] = round(sum(v["elapsed_s"] for v in calls), 4)
    for metric in ("prompt_eval_count", "eval_count"):
        counts = [v.get(metric) for v in events]
        row[metric] = sum(counts) if counts and None not in counts else ""
    row["decisions"] = sum(v["stage"] == "decisions" for v in rec["stages"])
    return row


def run(db, client, model, out, prevalidated=False):
    spec = yaml.safe_load(ev.BENCHMARK.read_text())
    hashes = sources()
    hashes["eval/ollama_400.py"] = ev.sha(Path(__file__))
    cases, gold, population = validate(db, spec, prevalidated=prevalidated)
    examples = {ev.normalize(e["question"]) for e in ev.load_schema()["examples"]}
    info = identify(client, model)
    cfg = {
        "model": info,
        "ollama": get(client, "version")["version"],
        "benchmark": spec["version"],
        "population": population,
        "hashes": hashes,
        "max_repairs": ev.settings.max_repair_attempts,
        "timeout_s": ev.settings.query_timeout_s,
        "default_limit": ev.settings.default_limit,
        "max_rows": ev.settings.max_rows_to_llm,
        "duckdb": ev.duckdb.__version__,
        "round_seeds": SEEDS,
        "options": OPTIONS,
        "think": False,
        "geography": "current",
        "workers": 1,
        "cost_usd": None,
        "backend": "ollama",
        "stages": list(STAGES.values()),
        "seed": "100000 * round + 10 * position + call_index (zero-based)",
    }
    meta = out / "config.json"
    if meta.exists():
        if json.loads(meta.read_text()) != cfg:
            raise ValueError("Modelo, fontes ou configuração divergentes")
    else:
        with meta.open("x") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
            f.write("\n")
    private = out / "rodada_local"
    private.mkdir(exist_ok=True, mode=0o700)
    local = Local(client, model)
    bot = ev.TextToSQLAgent(db=db)
    rows = []
    for idx, (rnd, key, _) in enumerate(schedule(cases)):
        pos = idx % len(cases) + 1
        path = private / f"{rnd}-{pos:03d}.json"
        if path.exists():
            row = json.loads(path.read_text())["row"]
            if (row["round"], row["position"], row["id"]) != (rnd, pos, key):
                raise ValueError("Ordem divergente")
        else:
            if identify(client, model) != info:
                raise ValueError("Modelo alterado")
            local.begin(rnd, pos)
            with patch.object(agent, "complete", local.complete):
                rec = ev.evaluate(bot, cases[key], gold[key], examples)
            row = row_for(rec, local.events, rnd, pos)
            # Uma indisponibilidade local não pode consumir o resto do painel.
            if row["error"] in {"ConnectError", "HTTPStatusError", "RuntimeError"}:
                raise RuntimeError(
                    f"Ollama indisponível em {rnd}/{pos}: {row['error']}"
                )
            if row["generation"] != 1 or row["decisions"]:
                raise RuntimeError("Rota de geração inesperada")
            temp = path.with_suffix(".tmp")
            temp.write_text(
                json.dumps(
                    {
                        "row": row,
                        "events": local.events,
                        "sql": rec.get("predicted_sql"),
                    },
                    ensure_ascii=False,
                )
            )
            temp.replace(path)
            print(rnd, pos, key, row["status"], row["elapsed_s"], flush=True)
        rows.append(row)
        if pos == len(cases):
            temp = out / "turnos.tmp"
            with temp.open("w", newline="") as f:
                writer = csv.DictWriter(
                    f, fieldnames=list(rows[0]), lineterminator="\n"
                )
                writer.writeheader()
                writer.writerows(rows)
            temp.replace(out / "turnos.csv")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--executar", type=Path, required=True)
    parser.add_argument(
        "--prevalidado",
        action="store_true",
        help="Só após eval.run_eval --validar na mesma base e versão",
    )
    args = parser.parse_args()
    args.executar.mkdir(mode=0o700, parents=True, exist_ok=True)
    (args.executar / "rodada_local").mkdir(mode=0o700, exist_ok=True)
    with (args.executar / "rodada_local" / ".lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        db = ev.Database()
        try:
            with httpx.Client(base_url=HOST, trust_env=False, timeout=480) as client:
                run(db, client, args.model, args.executar, args.prevalidado)
        finally:
            db.close()


if __name__ == "__main__":
    main()
