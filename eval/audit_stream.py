"""Repete as 24 perguntas da auditoria com ask_stream. Consome API paga."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from eval.scoring import results_match
from src.agent import TextToSQLAgent, Turn
from src.db import Database
from src.telemetry import collect

SOURCE = Path(__file__).parent / "results/auditoria_sihrd9"


def run(agent, item, history):
    action = {"result": "sql", "clarify_geography": "geo", "refused": "recusa"}
    start = perf_counter()
    sql = None
    record = dict(
        id=item["id"],
        expected=item["esperado"],
        action=None,
        text="",
        rows=None,
        chart=None,
        done=False,
    )
    with collect() as stages:
        for event in agent.ask_stream(item["q"], history):
            elapsed = round(perf_counter() - start, 5)
            kind = event["type"]
            if kind in action:
                record["action"] = action[kind]
            if kind == "token":
                record.setdefault("first_token_s", elapsed)
                record["text"] += event["text"]
            elif kind == "result":
                record.update(result_s=elapsed, rows=event["result"]["rows"])
            elif kind == "chart":
                record["chart"] = event["chart"]["kind"]
            elif kind == "sql":
                sql = event["sql"]
            elif kind == "done":
                record["done"] = True
            elif kind == "failure":
                record["failure"] = event["kind"]
    record.update(elapsed_s=round(perf_counter() - start, 5), stages=stages)
    return record, Turn(item["q"], sql, record["action"] == "geo")


def main(output):
    refs = {
        r["id"]: r["rows"]
        for r in map(json.loads, (SOURCE / "refs.jsonl").read_text().splitlines())
    }
    db = Database()
    try:
        agent = TextToSQLAgent(db)
        history = []
        with output.open("x") as f:
            for item in map(
                json.loads, (SOURCE / "sse.jsonl").read_text().splitlines()
            ):
                idx = item["id"]
                r, turn = run(agent, item, history if 9 <= idx <= 11 else [])
                if 8 <= idx <= 10:
                    history.append(turn)
                if idx in refs:
                    gold = refs[idx]
                    if idx == 17:
                        gold = [["Masculino", 4405227], ["Feminino", 6125445]]
                    r["result_ok"] = results_match(
                        gold,
                        r["rows"] or [],
                        idx != 17,
                        decimal_places=2 if idx == 4 else None,
                    )[0]
                print(json.dumps(r, ensure_ascii=False), file=f, flush=True)
                print(idx, r["action"], r.get("result_ok"), r["elapsed_s"], flush=True)
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    main(parser.parse_args().output)
