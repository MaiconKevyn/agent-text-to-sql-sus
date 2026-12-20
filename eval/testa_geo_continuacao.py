import unittest
from unittest.mock import patch

import duckdb

from eval.geo_continuacao import follow_case, questions, sequence
from eval.geo_pontuacao import comparison, grade, scalar_mentioned
from eval.geo_referencias import CHOICES, TARGETS, reference
from eval.resumo_geo_continuacao import paired
from src.agent import TextToSQLAgent, Turn


class TestGeoContinuacao(unittest.TestCase):
    def test_historia_e_ordem(self):
        self.assertEqual(len(questions()), 37)
        for i, c in enumerate(questions()):
            for p, choice in CHOICES.items():
                case = follow_case(c, p)
                self.assertEqual(case["question"], choice)
                turn = Turn(**case["history"][0])
                self.assertIsNone(turn.sql)
                self.assertIn(c["question"], TextToSQLAgent._render_history([turn]))
                for side in "ABC":
                    self.assertEqual(
                        {sequence(i, n, p).index(side) for n in range(3)}, {0, 1, 2}
                    )

    def test_perspectiva_independe_do_valor(self):
        with duckdb.connect() as con:
            t = TARGETS["geo42_17"]
            for choice in CHOICES:
                r = {
                    "action": "sql",
                    "pred_rows": [[2]],
                    "predicted_sql": reference(t, choice),
                    "answer": "2 dias",
                }
                for p in CHOICES:
                    check = grade(con, t, p, [[2]], r, {})
                    self.assertEqual(check["correct"], int(choice == p))
                    self.assertEqual(check["result_ok"], 1)
                r["answer"] = ""
                self.assertFalse(grade(con, t, choice, [[2]], r, {})["correct"])

    def test_ordem_grupos_e_metrica(self):
        t = TARGETS["geo42_01"]
        gold = [["X", "BA", 12.555], ["Y", "PE", 7.0]]
        self.assertTrue(comparison(t, gold, [["X", 12.56]], {})[0])
        self.assertFalse(comparison(t, gold, [["Y", 7]], {})[0])
        self.assertFalse(comparison(t, gold, [["X", 7], ["Y", 12.56]], {})[0])
        self.assertFalse(comparison(t, gold, [], {})[0])
        self.assertTrue(
            comparison(TARGETS["geo42_14"], [[3, 123]], [["2021-03", 123]], {})[0]
        )

    def test_mencao_do_valor(self):
        self.assertTrue(scalar_mentioned("R$ 1.234,56", 1234.556))
        self.assertFalse(scalar_mentioned("Foram 2.414.", 414))

    @patch("eval.resumo_geo_continuacao.intervals")
    def test_perda_na_primeira_etapa(self, mock):
        mock.return_value = [{"delta": "accuracy_pp"}, {"delta": "median_s"}]
        rows = [
            {
                "id": "x",
                "side": s,
                "round": 1,
                "choice": p,
                "asked": int(s != "A" or p == "H"),
            }
            for s in "ABC"
            for p in CHOICES
        ]
        values = list(paired(rows, "total"))
        self.assertEqual([r["n_per_arm"] for r in values], [2, 1, 2, 1, 2, 2])


class TestDiagnostico(unittest.TestCase):
    def test_ordem_apenas_em_empates(self):
        from eval.geo_divergencias import diagnose

        gold = [["A", "MG", 6], ["B", "MG", 6], ["C", "MG", 4]]
        rows = [["B", 6], ["A", 6], ["C", 4]]
        r = {"answer": "A e B", "pred_rows": rows}
        self.assertEqual(
            diagnose("c24_local_obitos", r, gold, [], {}), "ordem_entre_empates"
        )
        rows.reverse()
        self.assertEqual(
            diagnose("c24_local_obitos", r, gold, [], {}), "outra_divergencia"
        )
