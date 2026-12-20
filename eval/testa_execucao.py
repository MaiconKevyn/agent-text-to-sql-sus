"""Paridade dos planos, reparos e chamadas do cliente sem usar a rede."""

from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch

import duckdb

from src import llm, telemetry
from src.agent import GEOGRAPHY_QUESTION, TextToSQLAgent, Turn
from src.config import settings
from src.db import Database
from src.investigation.models import Etapa
from src.investigation.phases import Executor
from src.schema_context import build_schema_prompt


class ExecucaoTest(TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        arquivo = str(Path(pasta.name) / "teste.duckdb")
        duckdb.connect(arquivo).close()
        self.db = Database(arquivo)
        self.addCleanup(self.db.close)
        self.agente = TextToSQLAgent(self.db)
        self.agente._hints = Mock(return_value="CID encontrado")
        self.agente.synthesize = Mock(return_value="Resposta")
        self.agente.synthesize_streaming = Mock(return_value=["Resposta"])
        self.inicial = dict(sql="select campo_antigo", assumptions=["Antes"])
        self.final = dict(
            sql="select 2020 as ano, 19 as total",
            assumptions=["Depois"],
            reasoning="Plano válido",
            continuidade={"tipo": "acompanhamento", "herdado": ["2020"]},
            chart={"kind": "barra", "x": "ano", "y": "total"},
        )

    def test_obitos_sem_indicador_repara_antes_de_executar(self):
        tabela = ' from (values (true), (false)) i("MORTE")'
        plano = dict(
            sql="select count(*) AS morte, 'MORTE' as rotulo" + tabela + " /* MORTE */",
            assumptions=["Filtro MORTE aplicado"],
        )
        corrigido = dict(sql='select count(*) filter(where i."MORTE")' + tabela)
        self.agente.repair_sql = Mock(return_value=corrigido)
        with patch.object(self.db, "run", wraps=self.db.run) as run:
            out = self.agente.execute_plan("Quantos óbitos?", plano, "")
            run.assert_called_once_with(corrigido["sql"])
        self.assertIn("MORTE", out.errors[0])
        self.assertEqual(out.result.rows, [(1,)])
        self.assertEqual(out.assumptions, [])

    def test_obitos_municipais_nao_exigem_morte_hospitalar(self):
        self.agente.repair_sql = Mock(side_effect=AssertionError("Reparo indevido"))
        for pergunta, coluna in (
            ("Some os óbitos infantis por UF.", "QT_OBITOS_INFANTIS"),
            ("Quantos obitos no transito por município?", "QT_OBITOS_TRANSITO"),
            ("Taxa de óbitos de trânsito. Use óbitos e população.", "QT_OBITOS_TRANSITO"),
            ("Qual a taxa de mortes no trânsito cadastrada?", "VL_MORT_TRANSITO_100K"),
        ):
            with self.subTest(pergunta=pergunta):
                sql = f"SELECT sum({coluna}) FROM (VALUES (1), (2)) s({coluna})"
                out = self.agente.execute_plan(pergunta, {"sql": sql}, "")
                self.assertEqual(out.result.rows, [(3,)])
                self.assertEqual(out.attempts, 1)

    def test_obitos_em_internacoes_continuam_exigindo_morte(self):
        plano = {"sql": "select sum(qt_obitos_infantis) from (values (3)) s(qt_obitos_infantis)"}
        self.agente.repair_sql = Mock(return_value=plano)
        for pergunta in (
            "Quantos óbitos infantis nas internações de 2021?",
            "Quantos óbitos no trânsito ocorreram no hospital?",
            "Compare óbitos hospitalares e óbitos infantis do cadastro municipal.",
            "Quantos óbitos por município de residência?",
        ):
            with self.subTest(pergunta=pergunta):
                out = self.agente.execute_plan(pergunta, plano, "")
                self.assertIsNone(out.result)
                self.assertIn("MORTE", out.errors[0])

    def test_indicadores_distintos(self):
        for question in (
            "Quantas internações com CID de óbito preenchido?",
            "Qual o custo médio de UTI?",
            "Qual a mortalidade infantil cadastrada?",
        ):
            out = self.agente.execute_plan(question, {"sql": "select 1"}, "")
            self.assertEqual(out.errors, [])
        bad = {"sql": "select count(*) from (values (10)) i(val_uti) where val_uti > 0"}
        self.agente.repair_sql = Mock(return_value=bad)
        out = self.agente.execute_plan(
            "Quantas internações com passagem por UTI?", bad, ""
        )
        self.assertIsNone(out.result)
        self.assertEqual(len(out.errors), settings.max_repair_attempts + 1)
        self.assertIn("MARCA_UTI", out.errors[0])

    def test_grafico_preserva_soma_decimal_do_duckdb(self):
        plan = dict(
            sql="SELECT uf, sum(valor::DECIMAL(18,2)) AS total "
            "FROM (VALUES ('RS',1.10), ('RS',2.25), ('SC',5.45)) t(uf,valor) "
            "GROUP BY uf ORDER BY uf",
            chart={"kind": "barra", "x": "uf", "y": "total"},
        )
        result = self.agente.execute_plan("Qual o total por UF?", plan, "")
        self.assertEqual(result.result.rows[0], ("RS", Decimal("3.35")))
        self.assertEqual(result.chart["y"], "total")

    def tres_caminhos(self, reparo):
        self.agente.generate_sql = Mock(return_value=self.inicial)
        self.agente.repair_sql = Mock(return_value=reparo)
        resposta = self.agente.ask("Total?")
        eventos = list(self.agente.ask_stream("Total?"))
        achado = Executor(self.agente, com_definicao=False).uma(
            Etapa("Total?", "Contar")
        )
        return resposta, {e["type"]: e for e in eventos}, achado

    def test_reparo_atualiza_resultado_e_metadados(self):
        resposta, eventos, achado = self.tres_caminhos(self.final)
        self.assertEqual((resposta.attempts, len(resposta.errors)), (2, 1))
        self.assertEqual(resposta.result.rows, [(2020, 19)])
        self.assertEqual(achado.resultado.rows, resposta.result.rows)
        self.assertEqual(eventos["result"]["result"]["rows"], [[2020, 19]])
        self.assertEqual(eventos["sql"]["sql"], achado.sql)
        self.assertEqual(eventos["chart"]["chart"], achado.chart)
        self.assertEqual(achado.chart["y"], "total")
        self.assertEqual(eventos["continuity"]["continuity"]["kept"], ["2020"])
        self.assertEqual(eventos["assumptions"]["assumptions"], ["Depois"])
        self.assertEqual(achado.suposicoes, ["Depois"])
        for sintese in (self.agente.synthesize, self.agente.synthesize_streaming):
            self.assertEqual(sintese.call_args.args[2], ["Depois"])

    def test_reparo_sem_sql_encerra_imediatamente(self):
        for evento, texto in [
            ("refused", "Indisponível"),
            ("clarify_geography", GEOGRAPHY_QUESTION),
        ]:
            with self.subTest(evento=evento):
                plano = dict(
                    answerable=False,
                    refusal=texto,
                    sql="",
                    esclarecer_geografia=evento == "clarify_geography",
                )
                resposta, eventos, achado = self.tres_caminhos(plano)
                self.assertEqual(self.agente.repair_sql.call_count, 3)
                self.assertFalse(resposta.answerable)
                self.assertEqual(
                    (resposta.answer, achado.erro, resposta.attempts), (texto, texto, 1)
                )
                self.assertIn(evento, eventos)
                self.assertIn("done", eventos)
                self.assertNotIn("sql", eventos)
                self.assertNotIn("failure", eventos)
                self.agente.synthesize.assert_not_called()
                self.agente.synthesize_streaming.assert_not_called()

    def test_limite_de_reparos(self):
        resposta, eventos, achado = self.tres_caminhos(self.inicial)
        self.assertEqual(len(resposta.errors), settings.max_repair_attempts + 1)
        self.assertEqual(
            self.agente.repair_sql.call_count, 3 * settings.max_repair_attempts
        )
        self.assertFalse(achado.ok)
        self.assertEqual(eventos["failure"]["kind"], "sql")
        self.assertNotIn("done", eventos)

    def test_dicionario_completo_na_geracao_e_no_reparo(self):
        with patch("src.agent.complete", return_value=self.final) as modelo:
            self.agente.ask("Quantas internações?")
            self.agente.repair_sql("Quantas internações?", "select erro", "erro")
            eventos = list(self.agente.ask_stream("Quantas internações?"))
        sistema = modelo.call_args_list[0].kwargs["system"]
        self.assertIn(build_schema_prompt(), sistema)
        self.assertEqual([c.kwargs["system"] for c in modelo.call_args_list], [sistema] * 3)
        self.assertIn(sistema, [e["entry"]["body"] for e in eventos if e["type"] == "trace"])

    def test_contexto_no_reparo(self):
        with patch(
            "src.agent.complete", side_effect=[self.inicial, self.final]
        ) as modelo:
            list(
                self.agente.ask_stream(
                    "E em 2020?", [Turn("Antes?", "select 7")], "Tema A"
                )
            )
        args = modelo.call_args.kwargs
        self.assertEqual(args["schema"], llm.SQL_SCHEMA_COM_HISTORICO)
        for trecho in ["select 7", "Tema A", "CID encontrado", "campo_antigo"]:
            self.assertIn(trecho, args["messages"][0]["content"])

    def test_limites_do_stream_e_da_sintese(self):
        self.agente.generate_sql = Mock(
            return_value={"sql": "select * from range(501) limit 501"}
        )
        resposta = self.agente.ask("Lista?")
        eventos = {e["type"]: e for e in self.agente.ask_stream("Lista?")}
        self.assertEqual(len(resposta.result.rows), 501)
        self.assertEqual(len(eventos["result"]["result"]["rows"]), 500)
        self.assertTrue(eventos["result"]["result"]["truncated"])
        payload = self.agente._payload_resposta("Lista?", resposta.result, [])
        self.assertIn(f"+{501 - settings.max_rows_to_llm} linhas omitidas", payload)


class ClienteTest(TestCase):
    @patch("src.llm.client")
    def test_luna_envia_low_so_na_geracao_inicial(self, client):
        create = client.return_value.chat.completions.create
        mensagem = SimpleNamespace(content="{}")
        create.return_value = SimpleNamespace(choices=[SimpleNamespace(message=mensagem)])
        agente = TextToSQLAgent(Mock())
        modelo = SimpleNamespace(sql_model="gpt-6-luna")
        with patch("src.agent.settings", modelo), telemetry.collect() as eventos:
            agente.generate_sql("Quantas internações?")
            agente.generate_sql("E em 2020?", history=[Turn("Antes?", "select 7")])
            agente.repair_sql("Quantas internações?", "select erro", "erro")
        chamadas = [c.kwargs for c in create.call_args_list]
        self.assertEqual([c.get("reasoning_effort") for c in chamadas], ["low", "low", None])
        self.assertNotIn("reasoning_effort", chamadas[-1])
        self.assertEqual([e["reasoning_effort"] for e in eventos], ["low", "low", None])

    @patch("src.llm.client")
    def test_corpos_e_numero_de_chamadas(self, client):
        create = client.return_value.chat.completions.create
        retorno = SimpleNamespace(content='{"ok":true}')
        escolha = SimpleNamespace(message=retorno, delta=retorno)
        trecho = SimpleNamespace(choices=[escolha])
        args = dict(model="gpt-6-luna", system="S", messages=[], reasoning_effort="low")
        schema = {"type": "object"}
        create.return_value = trecho
        self.assertEqual(llm.complete(**args, schema=schema), {"ok": True})
        esperado = dict(
            model=args["model"], messages=[{"role": "system", "content": "S"}]
        )
        formato = {
            "type": "json_schema",
            "json_schema": {"name": "resposta", "strict": True, "schema": schema},
        }
        create.assert_called_once_with(**esperado, response_format=formato)
        create.return_value = [SimpleNamespace(choices=[]), trecho]
        self.assertEqual(
            list(llm.complete_json_streaming(**args, schema=schema)), [retorno.content]
        )
        create.assert_called_with(**esperado, response_format=formato, stream=True)
        self.assertEqual(list(llm.complete_streaming(**args)), [retorno.content])
        create.assert_called_with(**esperado, stream=True)
        self.assertEqual(create.call_count, 3)
