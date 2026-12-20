"""Reexecução local dos planos arquivados. Sem geração, reparo remoto ou síntese."""

from collections import Counter
from hashlib import sha256

import duckdb

from eval.filtros import digest, dump
from eval.perguntas_novas import cases
from eval.resumo_triagem_nova import grade
from eval.summarize_pairs import read
from eval.triagem_nova import OUT, schedule, sealed
from src.agent import TextToSQLAgent, Turn


class ReparoPendente(Exception):
    pass


class AgenteLocal(TextToSQLAgent):
    def repair_sql(self, question, bad_sql, error, *args, **kwargs):
        # Falha de execução não deve virar um alerta semântico no relatório.
        if not error.startswith("ValueError:"):
            raise RuntimeError(error)
        raise ReparoPendente(error)


def replay():
    config = read(OUT / "config.json")
    private = OUT / "rodada_local"
    panel = list(cases())
    if (
        sha256(dump(panel).encode()).hexdigest() != config["panel"]
        or digest(private / "gold.json") != config["gold"]
    ):
        raise ValueError("Perguntas ou referências divergentes do painel congelado")
    rows = sealed(private, "base", schedule())
    gold = read(private / "gold.json")["answers"]
    questions = {c["id"]: c for c in panel}
    counts = Counter()
    agent = AgenteLocal()
    try:
        with duckdb.connect() as con:
            for key, row in rows.items():
                case = questions[key[1]]
                question = case["question"]
                reply = case["reply"]
                history = [Turn(question, None, True)] if reply else []
                before = grade(con, case, gold[key[1]], row)[1]
                try:
                    result = agent.execute_plan(
                        reply or question, {"sql": row["predicted_sql"]}, "", history
                    )
                except ReparoPendente:
                    counts[before, "reparo pendente"] += 1
                    continue
                if result.result is None:
                    raise RuntimeError("Plano sem execução")
                new = dict(row, predicted_sql=result.sql, pred_rows=result.result.rows)
                after = grade(con, case, gold[key[1]], new)[1]
                counts[before, "acerto" if after else "erro"] += 1
    finally:
        agent.db.close()
    return counts


if __name__ == "__main__":
    for (prior, status), total in sorted(replay().items()):
        print("Acerto" if prior else "Erro", "→", status, total)
