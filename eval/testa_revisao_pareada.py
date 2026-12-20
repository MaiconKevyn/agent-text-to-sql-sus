import json
import unittest
from unittest.mock import Mock, patch

from eval.resumo_revisao_pareada import contrast, intervals
from eval.revisao_pareada import execute_plan, order, prompt, review


class TestRevisaoPareada(unittest.TestCase):
    def setUp(self):
        self.x = {
            "pergunta": "Quantas altas em 2019?",
            "sql": "select count(*) from internacao",
            "escolha": "Pela residência do paciente.",
            "regra": "correto",
            "motivo": "sigiloso",
            "answer": "sigiloso",
            "gold_sql": "sigiloso",
            "id": "sigiloso",
            "correct": 1,
        }

    def test_unica_diferenca(self):
        b = prompt(self.x)
        c = prompt(self.x, {"status": "ok", "choice": "populacao", "confidence": 0.765})
        self.assertEqual(b.splitlines()[0], c.splitlines()[0])
        data = json.loads(c.splitlines()[-1])
        self.assertEqual(data.pop("parecer")["classe"], "populacao")
        self.assertEqual(data, json.loads(b.splitlines()[-1]))
        self.assertNotIn("sigiloso", b + c)
        self.assertNotIn("0.765", c)

    def test_sem_parecer_em_falha(self):
        self.assertEqual(
            prompt(self.x, {"status": "http_503", "choice": "incerto"}), prompt(self.x)
        )

    def test_rotacao(self):
        keys = [("geo", "q", n, "H", "C") for n in (1, 2, 3, 4)]
        items = [self.x] * 3 + [dict(self.x, sql=None)]
        jobs = dict(order(items, keys))
        self.assertEqual(set(jobs), {0, 1, 2})
        self.assertEqual(jobs[0], jobs[2])
        self.assertEqual(jobs[0], jobs[1][::-1])

    @patch("eval.revisao_pareada.llm.complete")
    def test_manter(self, complete):
        for sql, expected in [
            ("", "keep"),
            ("  " + self.x["sql"], "keep"),
            ("SELECT 2", "revise"),
        ]:
            complete.return_value = {"sql": sql}
            self.assertEqual(review("sys", self.x, None)["action"], expected)

    def test_recuperacao_erro(self):
        agent = Mock()
        agent.execute_plan.side_effect = ValueError("erro")
        r = execute_plan(agent, self.x, {"sql": "SELECT 2"})
        self.assertEqual(r["action"], "error")
        agent.synthesize.assert_not_called()

    def test_historico(self):
        agent = Mock()
        result = agent.execute_plan.return_value
        result.answer = "42"
        result.result.rows = [(42,)]
        r = execute_plan(agent, self.x, {"sql": "SELECT 42"})
        self.assertEqual(r["pred_rows"], [(42,)])
        question, _, _, history = agent.execute_plan.call_args.args
        self.assertEqual(question, self.x["escolha"])
        self.assertEqual(history[0].question, self.x["pergunta"])

    def test_transicoes(self):
        rows = [
            {
                "group": "geo",
                "id": "q",
                "A": a,
                "B": b,
                "C": c,
                "A_sql": a,
                "B_sql": b,
                "C_sql": c,
            }
            for a, b, c in [(0, 1, 1), (1, 0, 1), (1, 1, 0), (0, 0, 1)]
        ]
        self.assertEqual(contrast(rows, "A", "B")["net"], 0)
        r = contrast(rows, "B", "C")
        self.assertEqual((r["gains"], r["losses"], r["passes"]), (2, 1, 3))
        self.assertEqual(
            list(intervals(rows))[-1], {"contrast": "BC", "low": 25.0, "high": 25.0}
        )
