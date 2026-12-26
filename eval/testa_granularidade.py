"""Contratos locais e integração sem rede para as regras de granularidade."""

from unittest import TestCase
from unittest.mock import Mock, patch

from eval.terra_luna_400 import run
from src.agent import TextToSQLAgent
from src.db import QueryResult
from src.granularity import detect

JOIN = "FROM internacao a JOIN internacao_procedimento p USING (N_AIH)"
COUNT = "SELECT count(*) " + JOIN
FIX = "SELECT count(DISTINCT a.N_AIH) " + JOIN
QUESTION = "Quantas internações com procedimentos?"
RANK = """
WITH dados AS (
  SELECT ano, codigo, ROW_NUMBER() OVER (PARTITION BY ano ORDER BY volume DESC) AS lugar FROM totais
), novos AS (
  SELECT codigo, lugar AS atual FROM dados WHERE ano = 2023 {cut}
)
SELECT a.codigo, b.atual FROM dados a LEFT JOIN novos b ON a.codigo=b.codigo
WHERE a.ano=2020 AND a.lugar<=8 AND (b.atual>8 OR b.codigo IS NULL)
"""
EXIT = "Quais saíram dos oito primeiros? Mostre as posições nos dois anos."


class TestGranularidade(TestCase):
    def test_chave_de_internacao(self):
        self.assertEqual(detect(QUESTION, COUNT), "aih_repetida")
        self.assertIsNone(detect(QUESTION, FIX))
        self.assertIsNone(detect("Quantas realizações de procedimentos?", COUNT))
        self.assertIsNone(detect(QUESTION, COUNT.replace("JOIN", "SEMI JOIN")))
        self.assertIsNone(
            detect(
                QUESTION,
                "WITH u AS (SELECT DISTINCT N_AIH " + JOIN + ") SELECT count(*) FROM u",
            )
        )

    def test_soma_deduplica_pela_chave(self):
        q = "Some o valor por AIH única"
        prefix = "WITH base AS (SELECT a.N_AIH, a.VAL_TOT " + JOIN + ") "
        for expr in (
            "SUM(VAL_TOT)",
            "SUM(DISTINCT VAL_TOT)",
            "SUM(VAL_TOT) FILTER (WHERE N_AIH IN (SELECT DISTINCT N_AIH FROM base))",
        ):
            self.assertEqual(
                detect(q, prefix + "SELECT " + expr + " FROM base"), "aih_repetida"
            )
        self.assertIsNone(
            detect(
                q,
                prefix
                + "SELECT sum(VAL_TOT) FROM (SELECT DISTINCT N_AIH, VAL_TOT FROM base)",
            )
        )

    def test_posicao_no_periodo_seguinte(self):
        cut = RANK.format(cut="AND lugar <= 8")
        self.assertEqual(detect(EXIT, cut), "posicao_truncada")
        self.assertIsNone(detect(EXIT, RANK.format(cut="")))
        self.assertIsNone(detect("Quais estiveram no top oito nos dois anos?", cut))
        self.assertIsNone(detect(EXIT, cut.replace("a.codigo, b.atual", "a.codigo")))

    def test_extremo(self):
        s = "SELECT CNES, COUNT(*) AS n FROM internacao GROUP BY CNES ORDER BY n DESC"
        q = "Qual hospital tem o maior número de altas?"
        self.assertEqual(detect(q, s), "grupo_unico")
        self.assertIsNone(detect(q, s + " LIMIT 1"))
        self.assertIsNone(detect(q + " Inclua todos os empates.", s))
        self.assertIsNone(detect("Quais hospitais têm mais altas?", s))
        self.assertIsNone(detect(q, "SELECT 'GROUP BY x ORDER BY y'"))

    def test_limite_numerico_e_rotulo_nao_sao_extremos(self):
        sql = "SELECT x, avg(v) AS valor FROM t GROUP BY x ORDER BY valor DESC"
        for question in (
            "Qual a média por sexo com valor maior que zero?",
            "Qual o custo por faixa? Use a menor (até 17) e a adulta.",
            "Qual o total por unidade com a maior de 18 anos?",
            "Qual unidade tem a menor média?",
            "Qual o total por ano? Liste a maior taxa também.",
            "Qual o maior que zero por categoria?",
        ):
            self.assertIsNone(detect(question, sql))
        self.assertEqual(
            detect("Qual unidade tem a menor média?", sql.replace("DESC", "ASC")),
            "grupo_unico",
        )

    def setUp(self):
        self.db = Mock()
        self.db.run.side_effect = lambda sql: QueryResult(["n"], [(2,)], 0.01, sql=sql)
        self.agent = TextToSQLAgent(
            self.db, granularity_check=True, semantic_check=False
        )

    @patch("src.agent.complete", return_value={"sql": FIX})
    @patch("src.consistency.complete", side_effect=AssertionError)
    def test_correcao_somente_com_alerta(self, review, complete):
        for sql in (FIX, COUNT):
            out = self.agent.execute_plan(QUESTION, {"sql": sql}, "")
            self.assertEqual(out.sql, FIX)
        self.assertEqual(out.sql_before_review, COUNT)
        self.assertEqual(out.semantic_review, "aih_repetida")
        self.assertEqual(out.attempts, 2)
        self.assertEqual(self.db.explain.call_count, 3)
        self.assertEqual(complete.call_count, 1)
        self.assertEqual(complete.call_args.kwargs["schema_name"], "correcao_sql")
        review.assert_not_called()

    @patch("src.agent.complete")
    def test_preserva_sql_validado(self, complete):
        for fix in (
            {"sql": COUNT + " "},
            {"sql": "DELETE FROM internacao"},
            {"answerable": False},
        ):
            complete.return_value = fix
            out = self.agent.execute_plan(QUESTION, {"sql": COUNT}, "")
            self.assertEqual(out.sql, COUNT)
            self.assertNotEqual(out.semantic_review, "aih_repetida")
        self.assertEqual(complete.call_count, 3)
        self.assertEqual([c.args[0] for c in self.db.run.call_args_list], [COUNT] * 3)

    @patch("src.agent.complete")
    def test_controle_sem_revisao(self, complete):
        a = TextToSQLAgent(self.db, semantic_check=False, granularity_check=False)
        self.assertEqual(a.execute_plan(QUESTION, {"sql": COUNT}, "").sql, COUNT)
        complete.assert_not_called()
        for args in ({"checking": True}, {"planning": True}):
            with self.assertRaises(ValueError):
                run(self.db, None, grain=True, **args)
