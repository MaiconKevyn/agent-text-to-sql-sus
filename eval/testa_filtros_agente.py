"""Regressões do chat sobre dados sintéticos, sem geração ou reparo remoto."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

import duckdb

from src.agent import ChatSession, TextToSQLAgent, Turn
from src.db import Database
from src.filters import check_filters
from src.geography import contextual_question


class FiltrosAgente(TestCase):
    pedido = "Quantas internações com diagnóstico principal J189 em Salvador em 2021?"
    hospital = """SELECT count(*) AS total FROM internacao i JOIN hospital h USING (CNES)
        WHERE h.MUNIC_MOV = 292740 AND i.DIAG_PRINC = 'J189' AND year(DT_SAIDA) = 2021"""
    residencia = """SELECT count(*) AS total FROM internacao
        WHERE MUNIC_RES = 292740 AND DIAG_PRINC = 'J189' AND year(DT_SAIDA) = 2021"""

    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        path = str(Path(pasta.name) / "sintetico.duckdb")
        with duckdb.connect(path) as con:
            con.execute("""
                CREATE TABLE hospital AS SELECT * FROM (VALUES (1,292740), (2,330455)) h(CNES,MUNIC_MOV);
                CREATE TABLE internacao AS SELECT * FROM (VALUES
                    ('J189',  0, 14, 1, 330455, DATE '2021-02-01'),
                    ('J189', 20, 15, 1, 292740, DATE '2021-02-02'),
                    ('J189', 21, 16, 1, 330455, DATE '2020-02-03'),
                    ('I219', 21, 16, 2, 330455, DATE '2021-02-04'),
                    ('K939',  1, 17, 2, 330455, DATE '2021-02-05'),
                    ('K940',  2, 18, 2, 330455, DATE '2021-02-06'),
                    ('N990',  3, 19, 2, 330455, DATE '2021-02-07')
                ) i(DIAG_PRINC, DIAS_PERM, IDADE, CNES, MUNIC_RES, DT_SAIDA)
            """)
        self.db = Database(path)
        self.addCleanup(self.db.close)
        self.agent = TextToSQLAgent(self.db)
        self.agent._hints = Mock(return_value="")
        self.agent.repair_sql = Mock(side_effect=AssertionError("Reparo inesperado"))
        self.agent.synthesize = Mock(return_value="Resposta")
        self.agent.synthesize_streaming = Mock(return_value=["Resposta"])

    def count(self, question, condition, expected):
        sql = "SELECT COUNT(*) AS total FROM internacao i WHERE " + condition
        out = self.agent.execute_plan(question, {"sql": sql}, "")
        self.assertEqual(out.result.rows, [(expected,)])
        self.assertEqual(self.db.run(out.sql).rows, out.result.rows)
        self.assertEqual(out.attempts, 1)
        return out

    def test_prefixos_com_filtro_comum_e_alias(self):
        self.count(
            "Diagnóstico principal começando por I ou J, idade até 15 anos",
            "i.DIAG_PRINC LIKE '[IJ]%' AND i.IDADE <= 15",
            2,
        )
        self.count(
            "Diagnóstico principal iniciado por J ou I, idade de 16 anos",
            "i.DIAG_PRINC LIKE '[IJ]%' AND i.IDADE = 16",
            2,
        )

    def test_categoria_final_inclui_subcategorias_sem_vazar(self):
        self.count(
            "CID de K00 a K93 ou N00–N99, incluindo subcategorias",
            "i.DIAG_PRINC BETWEEN 'K00' AND 'K93' OR i.DIAG_PRINC BETWEEN 'N00' AND 'N99'",
            2,
        )
        self.count("CID exato J18.9", "DIAG_PRINC = 'J18.9'", 3)
        self.count("CID exato J18", "DIAG_PRINC = 'J18'", 0)

    def test_filtros_de_cid_incompletos_seguem_para_reparo(self):
        for condition in (
            "DIAG_PRINC LIKE 'I%'",
            "DIAG_PRINC LIKE 'I%' AND DIAG_PRINC LIKE 'J%'",
            "IDADE > 15 AND DIAG_PRINC LIKE 'I%' OR DIAG_PRINC LIKE 'J%'",
        ):
            with (
                self.subTest(condition=condition),
                self.assertRaisesRegex(ValueError, "prefixos"),
            ):
                check_filters(
                    "SELECT * FROM internacao WHERE " + condition,
                    "Diagnóstico principal começando por I ou J",
                )
        with self.assertRaisesRegex(ValueError, "subcategorias"):
            check_filters(
                "SELECT * FROM internacao WHERE DIAG_PRINC < 'N100'", "CID N00 a N99"
            )

    def test_extremos_independentes(self):
        self.count(
            "Permanência zero ou superior a 20 dias",
            "(DIAS_PERM=0 OR DIAS_PERM>=20)",
            3,
        )
        self.count(
            "Menos de 15 anos e permanência de no máximo 20 dias",
            "IDADE <= 15 AND DIAS_PERM < 20",
            1,
        )
        self.count("Permanência de pelo menos 20 dias", "DIAS_PERM > 20", 3)
        self.count("Permanência inferior a 20 dias", "DIAS_PERM <= 20", 4)
        self.count("Permanência de até 20 dias", "DIAS_PERM < 20", 5)
        self.count("Permanência superior a 20 dias", "DIAS_PERM >= 21", 2)

    def test_preserva_expressoes_fora_do_escopo(self):
        sql = """SELECT 'DIAS_PERM >= 20' AS texto, count(*) FILTER (WHERE DIAS_PERM >= 20)
                 FROM internacao WHERE DIAS_PERM >= 5 /* DIAS_PERM >= 20 */"""
        self.assertEqual(check_filters(sql, "Permanência superior a 20 dias"), sql)
        for q in (
            "Permanência não superior a 20 dias",
            "Permanência igual ou superior a 20 dias",
            "Idade superior a 20 anos",
            "Permanência de 20 dias ou mais",
            "Permanência superior a 20 dias ou inferior a 5 dias",
        ):
            sql = "SELECT * FROM internacao WHERE DIAS_PERM >= 20"
            self.assertEqual(check_filters(sql, q), sql)

    def test_calendario_e_alternativa_descartada(self):
        with self.assertRaisesRegex(ValueError, "DT_INTER"):
            check_filters(
                "SELECT * FROM internacao WHERE DIAS_PERM <= 1",
                "Alta no mesmo dia da entrada ou no dia seguinte",
            )
        with self.assertRaisesRegex(ValueError, "OR FALSE"):
            check_filters(
                "SELECT * FROM internacao WHERE DIAS_PERM = 0 OR FALSE",
                "Permanência zero ou superior a 20 dias",
            )

    def test_hospital_e_troca_de_ano_na_sessao(self):
        session = ChatSession(self.agent)
        with patch(
            "src.agent.complete",
            side_effect=[
                {"esclarecer_geografia": True},
                {"sql": self.hospital},
                {"sql": self.hospital.replace("2021", "2020")},
            ],
        ) as planner:
            self.assertTrue(session.ask(self.pedido).clarify_geography)
            self.assertEqual(
                session.ask("Pelo município do hospital.").result.rows, [(2,)]
            )
            self.assertEqual(session.ask("E em 2020?").result.rows, [(1,)])
        for index, year in ((1, "2021"), (2, "2020")):
            resolved = self.pedido.replace("2021", year)
            prompt = planner.call_args_list[index].kwargs["messages"][0]["content"]
            self.assertTrue(prompt.startswith("Pergunta: " + resolved))
            for call in (self.agent._hints, self.agent.synthesize):
                text = call.call_args_list[index - 3].args[0]
                self.assertIn(resolved, text)
                self.assertIn("MUNIC_MOV", text)
        self.assertEqual(session.history[-1].question, "E em 2020?")

    def test_troca_de_ano_nao_perde_cidade_ou_cid(self):
        history = [Turn(self.pedido, None, True), Turn("Hospital", self.hospital)]
        correct = self.hospital.replace("2021", "2020")
        for clause in ("h.MUNIC_MOV = 292740", "i.DIAG_PRINC = 'J189'"):
            self.agent.repair_sql = Mock(return_value={"sql": correct})
            plan = {"sql": correct.replace(clause, "true")}
            with (
                self.subTest(clause=clause),
                patch.object(self.db, "run", wraps=self.db.run) as run,
            ):
                out = self.agent.execute_plan("E em 2020?", plan, "", history)
                run.assert_called_once_with(correct)
                self.assertIn("filtros anteriores", out.errors[0])

    def test_stream_exige_perspectiva_e_preserva_pedido(self):
        self.agent.repair_sql = Mock(return_value={"sql": self.residencia})
        with patch(
            "src.agent.complete",
            return_value={"sql": self.hospital + " /* MUNIC_RES */"},
        ):
            events = {
                e["type"]: e
                for e in self.agent.ask_stream(
                    "Pela residência do paciente.", [Turn(self.pedido, None, True)]
                )
            }
        self.assertEqual(events["result"]["result"]["rows"], [[1]])
        self.assertEqual(events["sql"]["sql"], self.residencia)
        self.assertIn("MUNIC_RES", self.agent.repair_sql.call_args.args[2])
        for call in (
            self.agent._hints,
            self.agent.repair_sql,
            self.agent.synthesize_streaming,
        ):
            self.assertIn(self.pedido, call.call_args.args[0])

    def test_escolha_nao_pede_agrupamento(self):
        history = [Turn(self.pedido, None, True)]
        sql = (
            self.hospital.replace("SELECT count", "SELECT h.MUNIC_MOV, count")
            + " GROUP BY 1"
        )
        self.agent.repair_sql = Mock(return_value={"sql": self.hospital})
        with patch.object(self.db, "run", wraps=self.db.run) as run:
            out = self.agent.execute_plan("Pelo hospital", {"sql": sql}, "", history)
            run.assert_called_once_with(self.hospital)
        self.assertEqual(out.result.rows, [(2,)])
        self.assertIn("escalar", out.errors[0])
        for q in ("Quantas internações por município?", "Qual o total em cada cidade?"):
            self.assertEqual(check_filters(sql, q, "MUNIC_MOV"), sql)

    def test_mudanca_de_perspectiva_e_assunto(self):
        history = [Turn(self.pedido, None, True), Turn("Hospital", self.hospital)]
        self.assertIn("MUNIC_RES", contextual_question("E pela residência?", history))
        for text in (
            "Quantas internações em todo o Brasil?",
            "Pelo hospital, mas apenas em 2019",
        ):
            self.assertEqual(contextual_question(text, history), text)
        self.assertEqual(contextual_question("Hospital", []), "Hospital")

    def test_coorte_comum_exige_os_dois_prefixos_e_todos_os_filtros(self):
        question = "Altas de 2021 com diagnóstico principal começando por I ou J e idade de 15 a 16 anos"
        year = "year(i.DT_SAIDA) = 2021"
        age = "i.IDADE BETWEEN 15 AND 16"
        first = "i.DIAG_PRINC LIKE 'I%'"
        second = "i.DIAG_PRINC LIKE 'J%'"
        for predicate in (
            f"{year} AND {first} AND {age}",
            f"{year} AND {first} AND {second} AND {age}",
            f"{year} AND {first} AND i.DIAG_PRINC NOT LIKE 'I%' AND {age}",
            f"{year} AND {second} OR {first} AND {age}",
            f"{year} AND {second} OR {year} AND {first} AND {age}",
        ):
            with self.subTest(predicate=predicate):
                out = self.count(question, predicate, 2)
                self.assertEqual(check_filters(out.sql, question), out.sql)

    def test_prefixos_preservam_cte_e_agregados_condicionais(self):
        sql = """WITH medidas AS (
            SELECT avg(DIAS_PERM) FILTER (WHERE CNES=1) AS a,
                   avg(DIAS_PERM) FILTER (WHERE CNES=2) AS b
            FROM internacao WHERE DIAG_PRINC LIKE 'J%' AND DIAG_PRINC LIKE 'I%'
              AND IDADE BETWEEN 14 AND 16)
            SELECT round(a-b,2) AS diferenca FROM medidas"""
        out = self.agent.execute_plan(
            "CID principal iniciado por J ou I e idade de 14 a 16 anos",
            {"sql": sql},
            "",
        )
        self.assertEqual(out.result.rows, [(-7.33,)])

    def test_nao_funde_ramos_com_recortes_diferentes(self):
        q = "Em 2021, CID principal iniciado por I ou J e idade de 15 a 16 anos"
        for condition in (
            "CNES=1 AND DIAG_PRINC LIKE 'I%' OR DIAG_PRINC LIKE 'J%' AND IDADE BETWEEN 15 AND 16",
            "year(DT_SAIDA)=2019 AND DIAG_PRINC LIKE 'I%' OR DIAG_PRINC LIKE 'J%' AND IDADE BETWEEN 15 AND 16",
            "DIAG_PRINC LIKE 'I%' AND IDADE BETWEEN 25 AND 30",
        ):
            with (
                self.subTest(condition=condition),
                self.assertRaisesRegex(ValueError, "prefixos"),
            ):
                check_filters("SELECT count(*) FROM internacao WHERE " + condition, q)
        sql = """SELECT count(*) FROM internacao
                 WHERE (DIAG_PRINC LIKE 'I%' OR DIAG_PRINC LIKE 'J%')
                 AND IDADE BETWEEN 15 AND 16"""
        self.assertEqual(check_filters(sql, q), sql)

    def test_tres_prefixos_confirmados_preservam_intersecao(self):
        q = "Diagnóstico principal iniciado por I, J ou K"
        self.count(q, "i.DIAG_PRINC LIKE '[IJK]%' AND i.IDADE >= 16", 4)
        self.count(
            q,
            "i.DIAG_PRINC ILIKE '[IJK]%' AND left(i.DIAG_PRINC,3) BETWEEN 'K00' AND 'K93'",
            1,
        )
        with self.assertRaisesRegex(ValueError, "LIKE"):
            check_filters("SELECT * FROM internacao WHERE DIAG_PRINC LIKE '[IJN]%'", q)

    def test_limite_de_categoria_99_exige_limite_inferior_correspondente(self):
        q = "CID de K00 a K93 ou de N00 a N99, incluindo subcategorias"
        self.count(
            q,
            "(i.DIAG_PRINC >= 'K00' AND i.DIAG_PRINC < 'K94') OR (i.DIAG_PRINC >= 'N00' AND i.DIAG_PRINC < 'N100')",
            2,
        )
        with self.assertRaisesRegex(ValueError, "subcategorias"):
            check_filters(
                "SELECT * FROM internacao WHERE DIAG_PRINC >= 'N12' AND DIAG_PRINC < 'N100'",
                q,
            )

    def test_calendario_usa_datas_e_preserva_periodo(self):
        sql = """SELECT count(*) AS n FROM (VALUES
            (DATE '2020-12-31', DATE '2021-01-01', 3),
            (DATE '2021-02-01', DATE '2021-02-01', 0),
            (DATE '2021-02-01', DATE '2021-02-04', 1),
            (DATE '2021-02-01', DATE '2021-01-30', 1),
            (DATE '2020-01-01', DATE '2020-01-02', 0)
        ) AS i(DT_INTER, DT_SAIDA, DIAS_PERM)
        WHERE year(i.DT_SAIDA)=2021 AND i.DIAS_PERM <= 1"""
        q = "Quantas altas em 2021 no mesmo dia da entrada ou no dia seguinte?"
        out = self.agent.execute_plan(q, {"sql": sql}, "")
        self.assertEqual(out.result.rows, [(2,)])
        self.assertIn("DT_INTER", out.sql.split("WHERE")[-1])
        self.assertEqual(
            check_filters(sql, "Quantas com permanência de até um dia?"), sql
        )

    agrupada = """SELECT h.MUNIC_MOV, {medida}
        FROM internacao i JOIN hospital h USING (CNES)
        JOIN (VALUES (292740, 'BA'), (330455, 'BA')) m(codigo, SG_UF)
        ON m.codigo=h.MUNIC_MOV WHERE m.SG_UF='BA'
        GROUP BY h.MUNIC_MOV"""

    def test_escalar_apos_esclarecimento_recalcula_a_medida_na_uf(self):
        for pedido, medida, esperado in (
            ("Quantas internações na Bahia?", "count(*) AS valor", 7),
            (
                "Qual a média de dias na Bahia?",
                "round(avg(i.DIAS_PERM),2) AS valor",
                9.71,
            ),
            (
                "Qual o percentual na Bahia?",
                """count(*) AS total, count(*) FILTER (WHERE i.CNES=1) AS parte,
                 round(100.0*count(*) FILTER (WHERE i.CNES=1)/count(*),2) AS valor""",
                42.86,
            ),
        ):
            with self.subTest(pedido=pedido):
                sql = (
                    self.agrupada.format(medida=medida)
                    + " ORDER BY valor DESC LIMIT 10000"
                )
                out = self.agent.execute_plan(
                    "Pelo hospital", {"sql": sql}, "", [Turn(pedido, None, True)]
                )
                self.assertEqual(out.result.columns, ["valor"])
                self.assertEqual(out.result.rows, [(esperado,)])
                self.assertEqual(out.attempts, 1)
                self.assertIn("MUNIC_MOV", out.sql)
                self.assertNotIn("GROUP BY", out.sql)
                self.assertEqual(self.db.run(out.sql).rows, out.result.rows)

    def test_percentual_preserva_protecao_do_denominador(self):
        sql = self.agrupada.format(
            medida="""sum(DIAS_PERM) AS dias,
            round(100.0*sum(DIAS_PERM) FILTER (WHERE i.CNES=1)/nullif(sum(DIAS_PERM),0),2) AS valor"""
        )
        q = "Qual o percentual de dias na Bahia?"
        out = self.agent.execute_plan(
            "Hospital",
            {"sql": sql + " HAVING sum(DIAS_PERM)>0"},
            "",
            [Turn(q, None, True)],
        )
        self.assertEqual(out.result.rows, [(60.29,)])
        self.assertIn("HAVING", out.sql)
        for condition in ("sum(DIAS_PERM)>10", "sum(IDADE)>0"):
            with self.assertRaisesRegex(ValueError, "escalar"):
                check_filters(sql + " HAVING " + condition, q, "MUNIC_MOV")

    def test_nao_remove_ranking_quebra_ou_limite_explicito(self):
        sql = self.agrupada.format(medida="count(*) AS total")
        for q in (
            "Quantas por município?",
            "Quais cidades têm mais internações?",
            "Mostre o ranking por cidade",
        ):
            self.assertEqual(check_filters(sql, q, "MUNIC_MOV"), sql)
        for suffix in (" LIMIT 1", ", i.IDADE", " HAVING count(*)>2"):
            with self.assertRaisesRegex(ValueError, "escalar"):
                check_filters(
                    sql + suffix, "Quantas internações na Bahia?", "MUNIC_MOV"
                )

    def test_total_e_limiar_no_mesmo_plano_do_chat(self):
        question = "Na Bahia, quantas tiveram permanência zero ou superior a 20 dias?"
        sql = self.agrupada.format(medida="count(*) AS total").replace(
            "GROUP BY", "AND (i.DIAS_PERM = 0 OR i.DIAS_PERM >= 20) GROUP BY"
        )
        with patch("src.agent.complete", return_value={"sql": sql}) as model:
            events = {
                e["type"]: e
                for e in self.agent.ask_stream(
                    "Pelo município do hospital.", [Turn(question, None, True)]
                )
            }
        model.assert_called_once()
        self.assertEqual(events["result"]["result"]["rows"], [[3]])
        self.assertEqual(self.db.run(events["sql"]["sql"]).rows, [(3,)])
