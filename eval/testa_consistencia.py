"""A revisão semântica não pode contornar validações nem mudar o controle."""

import json
from unittest import TestCase
from unittest.mock import Mock, patch

from eval.terra_luna_400 import CHECK_ARMS, schedule
from src.agent import TextToSQLAgent
from src.consistency import needs_review
from src.db import QueryResult

SQL = "SELECT count(*) FROM internacao i JOIN internacao_procedimento p USING (N_AIH)"
FIX = SQL.replace("count(*)", "count(DISTINCT i.N_AIH)")


class TestConsistencia(TestCase):
    def setUp(self):
        self.db = Mock()
        self.db.run.side_effect = lambda sql: QueryResult(["n"], [(2,)], 0.1, sql=sql)
        self.agent = TextToSQLAgent(self.db, semantic_check=True)
        self.plan = {"sql": SQL, "assumptions": ["antiga"], "reasoning": "inicial"}

    def run_plan(self):
        return self.agent.execute_plan(
            "Quantas internações com procedimentos?", self.plan, ""
        )

    def test_selecao(self):
        for sql in (
            SQL,
            "SELECT 1/2",
            "SELECT rank() OVER ()",
            "WITH t AS (SELECT 1 AS n) SELECT sum(n) FROM t",
        ):
            self.assertTrue(needs_review("Quantas?", sql))
        self.assertFalse(needs_review("Total?", "SELECT count(*) FROM internacao"))
        self.assertFalse(needs_review("Total?", "SELECT 'a/b' AS texto"))
        self.assertTrue(
            needs_review("Qual a proporção?", "SELECT count(*) FROM internacao")
        )

    @patch("src.consistency.complete")
    def test_controle_e_acoes_sem_consulta(self, complete):
        control = TextToSQLAgent(self.db, semantic_check=False)
        out = control.execute_plan("Total?", self.plan, "")
        self.assertEqual(out.sql, SQL)
        self.assertEqual(out.semantic_review, "")
        for plan in ({"answerable": False}, {"esclarecer_geografia": True}):
            self.assertFalse(self.agent.execute_plan("Onde?", plan, "").answerable)
        self.assertEqual(
            self.agent.execute_plan("Total?", {"sql": "SELECT 1"}, "").semantic_review,
            "dispensada",
        )
        complete.assert_not_called()

    @patch("src.consistency.complete")
    def test_correcao_revalidada_sem_metadados_antigos(self, complete):
        complete.return_value = {
            "veredito": "multiplicacao",
            "divergencia": "AIH repetida",
            "sql_corrigido": FIX,
        }
        out = self.run_plan()
        self.assertEqual((out.sql_before_review, out.sql, out.attempts), (SQL, FIX, 2))
        self.assertEqual(out.semantic_review, "multiplicacao")
        self.assertEqual((out.assumptions, out.reasoning), ([], ""))
        self.assertEqual(self.db.explain.call_count, 2)
        self.db.run.assert_called_once_with(FIX)
        complete.assert_called_once()
        args = complete.call_args.kwargs
        self.assertEqual(args["schema_name"], "consistencia")
        self.assertEqual(
            set(json.loads(args["messages"][0]["content"])),
            {"pergunta", "historico", "sql"},
        )

    @patch("src.consistency.complete")
    def test_recusa_da_alteracao(self, complete):
        for issue, sql in [
            ("incerto", FIX),
            ("manter", FIX),
            ("granularidade", "DELETE FROM internacao"),
            ("denominador", "SELECT 1; SELECT 2"),
        ]:
            complete.return_value = {
                "veredito": issue,
                "divergencia": "motivo",
                "sql_corrigido": sql,
            }
            self.assertEqual(self.run_plan().sql, SQL)
        complete.side_effect = TimeoutError
        self.assertEqual(self.run_plan().semantic_review, "fallback_TimeoutError")
        self.assertEqual([c.args[0] for c in self.db.run.call_args_list], [SQL] * 5)

    @patch("src.consistency.complete")
    def test_falha_em_execucao_da_revisao(self, complete):
        complete.return_value = {
            "veredito": "granularidade",
            "divergencia": "contagem",
            "sql_corrigido": FIX,
        }
        self.db.run.side_effect = [
            ValueError(),
            QueryResult(["n"], [(3,)], 0.1, sql=SQL),
        ]
        out = self.run_plan()
        self.assertEqual((out.sql, out.semantic_review), (SQL, "fallback_ValueError"))
        self.assertEqual(complete.call_count, 1)

    @patch("src.consistency.complete")
    def test_respeita_limite_de_reparos(self, complete):
        self.db.explain.side_effect = [ValueError(), ValueError(), None]
        with patch.object(self.agent, "repair_sql", return_value=self.plan) as repair:
            self.assertEqual(self.run_plan().semantic_review, "sem_orcamento")
            self.assertEqual(repair.call_count, 2)
        complete.assert_not_called()

    def test_pares(self):
        plan = list(schedule(range(400), CHECK_ARMS))
        self.assertEqual(len(plan), 1200)
        for n in range(1, 4):
            self.assertEqual(
                sum(order == CHECK_ARMS for rnd, _, order in plan if n == rnd), 200
            )


class TestNumerosNaoFinitos(TestCase):
    def test_previsao_falha_referencia_invalida_continua_bloqueando(self):
        from eval.scoring import NonFiniteValue, results_match

        for v in (float("nan"), float("inf"), float("-inf")):
            self.assertEqual(results_match([(1,)], [(v,)], True), (False, "não finito"))
            with self.assertRaises(NonFiniteValue):
                results_match([(v,)], [(1,)], True)
