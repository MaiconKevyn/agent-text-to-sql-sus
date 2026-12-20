import unittest

import duckdb

from eval.regras_semanticas import verify_sql


class Regras(unittest.TestCase):
    def test_cobertura(self):
        cases = [
            (
                "Quantas altas de menores de 10 anos?",
                "count(*) from internacao",
                "populacao",
            ),
            (
                "CID F00 a F99",
                "count(*) from internacao where diag_princ between 'F00' and 'F99'",
                "populacao",
            ),
            (
                "CID F00 a F99",
                "count(*) from internacao where left(diag_princ,3) between 'F00' and 'F99'",
                "correto",
            ),
            (
                "Residentes em 2010",
                "municip_mov from internacao where year(dt_saida)=2010",
                "territorio",
            ),
            ("Diárias de acompanhante", "sum(dias_perm) from internacao", "numerador"),
            (
                "Taxa de mortalidade",
                "avg(morte::int) from internacao where morte=true",
                "denominador",
            ),
            ("Taxa de mortalidade", "avg(morte::int) from internacao", "correto"),
            (
                "Altas de 2010",
                "count(*) from internacao where year(dt_inter)=2010 /* DT_SAIDA */",
                "tempo",
            ),
            (
                "Quantas AIHs?",
                "count(*) from internacao join internacao_procedimento using(n_aih)",
                "unidade",
            ),
            (
                "Quantas AIHs?",
                "count(distinct n_aih) from internacao join internacao_procedimento using(n_aih)",
                "correto",
            ),
            ("Quintis", "ntile(4) over(order by v) from t", "agrupamento"),
            (
                "Qual ano teve mais eventos?",
                "count(*) from internacao group by year(dt_saida) order by 1 desc limit 1",
                "agrupamento",
            ),
            ("Os 3 maiores valores", "v from t order by 1 desc limit 2", "ranking"),
            ("Quantidade total", "count(*) from internacao", "incerto"),
            ("Qual o total?", "1 as dt_saida", "incerto"),
            ("Total", "from", "incerto"),
        ]
        with duckdb.connect() as con:
            for q, sql, label in cases:
                with self.subTest(q=q, sql=sql):
                    self.assertEqual(verify_sql(con, q, "select " + sql)[0], label)


class Condicional(unittest.TestCase):
    def test_so_inconclusivo_usa_modelo(self):
        from eval.regras_luna import combine

        self.assertEqual(combine("incerto", "tempo"), "tempo")
        self.assertEqual(combine("incerto", "incerto"), "incerto")
        self.assertEqual(combine("correto", "tempo"), "correto")
        self.assertEqual(combine("unidade", "correto"), "unidade")

    def test_metricas_separam_ressalva(self):
        from eval.regras_luna import summarize

        rows = [
            {"correct": 1, "result_ok": 1, "hybrid": "tempo"},
            {"correct": 0, "result_ok": 1, "hybrid": "incerto"},
            {"correct": 0, "result_ok": 0, "hybrid": "unidade"},
        ]
        for key, expected in [("correct", (1, 1, 1, 0)), ("result_ok", (1, 1, 0, 1))]:
            r = summarize(rows, "hybrid", key)
            self.assertEqual(tuple(r[x] for x in ["tp", "fp", "fn", "tn"]), expected)
