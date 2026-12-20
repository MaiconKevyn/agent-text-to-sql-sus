import unittest
from collections import Counter
from unittest.mock import Mock

import duckdb

from eval.triagem_nova import (
    MODES,
    QUOTAS,
    cases,
    eligible,
    grade,
    initial,
    jobs,
    policies,
    schedule,
)


class TestTriagemNova(unittest.TestCase):
    def test_design(self):
        q = schedule()
        self.assertEqual(len(q), 540)
        self.assertEqual(len({x["pergunta"] for x in q.values()}), 180)
        self.assertEqual(Counter(k[3] for k in q), {"": 360, "R": 90, "H": 90})
        self.assertEqual(set(Counter(c["category"] for c in cases()).values()), {6})
        self.assertTrue(all(set(x) == {"pergunta", "escolha"} for x in q.values()))

    def test_sem_sql_fora_da_selecao(self):
        item = next(iter(schedule().items()))
        k, x = item
        db = Mock()
        db.ask.side_effect = ValueError
        self.assertEqual(eligible({k: x}, {k: initial(db, x)}), {})

    def test_selecao_com_alertas_insuficientes_ou_excedentes(self):
        items = {k: dict(x, sql="SELECT 1") for k, x in schedule().items()}
        for label in ["correto", "escopo"]:
            events = {k: {"choice": label, "status": "ok"} for k in items}
            _, plans = policies(items, events)
            self.assertEqual(tuple(plans), MODES)
            for p, _ in plans.values():
                self.assertEqual(
                    Counter((k[0], int(k[2])) for k in p),
                    {
                        (g, n): v
                        for g, limits in QUOTAS.items()
                        for n, v in enumerate(limits, 1)
                    },
                )
            union = jobs(items, plans)
            self.assertEqual(len(union), len(set(union)))
            self.assertEqual(
                set(union), set().union(*(set(p) for p, _ in plans.values()))
            )

    def test_texto_perspectiva_e_escalar(self):
        row = {
            "action": "sql",
            "predicted_sql": "select MUNIC_RES from internacao",
            "pred_rows": [[10]],
            "answer": "10",
        }
        with duckdb.connect() as con:

            def score(side="R", **extra):
                return grade(con, {"choice": side}, [[10]], {**row, **extra})

            self.assertEqual(score(), (1, 1))
            self.assertEqual(score("H"), (0, 0))
            self.assertEqual(score(answer=""), (0, 1))
            self.assertEqual(score(pred_rows=[[11]]), (0, 0))
