import unittest
from unittest.mock import Mock, patch

import duckdb

from eval.filtros import body, decision, eligible, local
from eval.reparo_filtros import prompt, repair, trigger
from eval.resumo_reparo_filtros import summary


class TestFiltros(unittest.TestCase):
    def setUp(self):
        self.x = {
            "pergunta": "Qual a taxa de mortalidade nas altas em Salvador em 2021?",
            "escolha": "Pela residência do paciente.",
            "sql": "select avg(morte::int) from internacao where year(dt_saida)=2021 and munic_res=292740",
            "regra": "correto",
            "tentativas": 1,
            "motivo": "alta",
            "gabarito": "SEGREDO",
            "id": "SEGREDO",
            "answer": "SEGREDO",
        }

    def test_sem_gabarito(self):
        for text in (str(body(self.x)), prompt(self.x, ("decisions", "escopo"))):
            self.assertNotIn("SEGREDO", text)
            for k in ("pergunta", "escolha", "sql"):
                self.assertIn(self.x[k], text)

    def test_parcial_nao_impede_revisao(self):
        with duckdb.connect() as con:
            self.assertEqual(local(con, self.x)[0], "correto")
        self.assertTrue(eligible(self.x))
        self.assertEqual(
            trigger(self.x, {"choice": "denominador"}), ("decisions", "denominador")
        )
        self.assertIsNone(trigger(self.x, {"choice": "incerto"}))

    def test_orcamento_e_prioridade(self):
        for x in (dict(self.x, sql=None), dict(self.x, tentativas=3)):
            self.assertFalse(eligible(x))
            self.assertIsNone(trigger(x, None))
        x = dict(self.x, regra="populacao")
        self.assertFalse(eligible(x))
        self.assertEqual(trigger(x, None), ("regra", "populacao"))

    def test_escolha_invalida(self):
        client = Mock()
        client.post.return_value = {
            "answers": [
                {
                    "name": "veredito",
                    "type": "choice",
                    "choice": "tempo",
                    "confidence": 0.9,
                }
            ]
        }
        self.assertEqual(decision(client, self.x)["status"], "invalido")
        self.assertEqual(client.post.call_count, 1)

    @patch("eval.reparo_filtros.decision", return_value={"choice": "populacao"})
    @patch("eval.reparo_filtros.llm.complete")
    def test_veto_apos_execucao(self, complete, recheck):
        agent = Mock()
        r = agent.execute_plan.return_value
        r.result.rows = [(0.3,)]
        r.sql = self.x["sql"]
        r.answer = "30%"
        rec = repair(agent, None, self.x, ("decisions", "populacao"))
        self.assertTrue(rec["blocked"])
        self.assertEqual(rec["pred_rows"], [(0.3,)])
        self.assertFalse(rec["changed"])
        self.assertEqual(complete.call_count, 1)
        self.assertEqual(recheck.call_count, 1)

    def test_contribuicao_incremental(self):
        rows = [
            {"origin": k, "before": b, "candidate": c, "final": f, "blocked": c - f}
            for k, b, c, f in [
                ("regra", 1, 1, 0),
                ("decisions", 0, 1, 1),
                ("decisions", 1, 1, 0),
                ("", 1, 1, 1),
            ]
        ]
        direct = summary(rows, "decisions", "candidate")
        final = summary(rows, "decisions", "final")
        all_rules = summary(rows, "ambos", "final")
        self.assertEqual((direct["gains"], direct["losses"]), (1, 0))
        self.assertEqual((final["gains"], final["losses"]), (1, 1))
        self.assertEqual((all_rules["gains"], all_rules["losses"]), (1, 2))

    def test_disjuncao_de_diagnosticos(self):
        from eval.resumo_reparo_filtros import asymmetric_dates

        q = "Quantas altas em 2019?"
        a = "diag_princ='A' OR diag_princ='B'"

        def check(predicate):
            return asymmetric_dates(
                con, q, "SELECT count(*) FROM internacao WHERE " + predicate
            )

        with duckdb.connect() as con:
            self.assertTrue(check(f"{a} AND year(dt_saida)=2019"))
            self.assertFalse(check(f"({a}) AND year(dt_saida)=2019"))
            self.assertFalse(check("year(dt_saida)=2019 OR year(dt_inter)=2019"))
