"""Síntese de contagens com resultados controlados, sem modelo ou banco externo."""

from unittest import TestCase
from unittest.mock import Mock

from src.agent import AgentResult, TextToSQLAgent, Turn, _resposta_contagens
from src.db import QueryResult
from src.telemetry import collect


class ContagensTest(TestCase):
    def setUp(self):
        self.rows = [
            (2025, 1),
            (2021, 23000),
            (2023, 0),
            (2024, 3),
            (2020, 5000),
            (2022, 8),
        ]
        self.result = QueryResult(["ano", "internacoes"], self.rows, 0, sql="SELECT 1")
        self.plan = dict(
            sql="SELECT 1",
            assumptions=["Por ano da alta."],
            chart=dict(kind="linha", x="ano", y="internacoes"),
        )
        self.agent = TextToSQLAgent(db=Mock())
        self.agent.db.run.return_value = self.result
        self.agent._hints = Mock(return_value="")
        self.agent.generate_sql = Mock(return_value=self.plan)
        self.agent.synthesize = Mock(return_value="síntese")
        self.agent.synthesize_streaming = Mock(return_value=iter(["síntese"]))

    def test_serie_mesmo_texto_no_stream_sem_segunda_chamada(self):
        question = "Internações por ano?"
        with collect() as events:
            out = self.agent.ask(question)
        self.assertEqual([e["stage"] for e in events], ["sintese_local"])
        self.assertEqual(events[0]["cost_usd"], 0)
        stream = list(self.agent.ask_stream(question))
        self.assertEqual(
            out.answer, "".join(e["text"] for e in stream if e["type"] == "token")
        )
        self.assertEqual(
            [e["chart"] for e in stream if e["type"] == "chart"], [out.chart]
        )
        self.assertEqual(stream[-1]["type"], "done")
        for text in [
            "2020 (5.000)",
            "2025 (1)",
            "2021 (23.000)",
            "Por ano da alta.",
            "cobertura de 2025 é parcial",
        ]:
            self.assertIn(text, out.answer)
        self.assertEqual(self.rows[0], (2025, 1))
        self.agent.synthesize.assert_not_called()
        self.agent.synthesize_streaming.assert_not_called()

    def test_contexto_e_pedidos_analiticos_mantem_sintese(self):
        self.assertEqual(
            self.agent.ask("E depois?", history=[Turn("Q", "SELECT 1")]).answer,
            "síntese",
        )
        self.assertEqual(self.agent.ask("Explique a tendência.").answer, "síntese")
        stream = list(self.agent.ask_stream("Por ano?", contexto_tema="um bloco"))
        self.assertEqual(
            [e["text"] for e in stream if e["type"] == "token"], ["síntese"]
        )
        self.agent.synthesize_streaming.assert_called_once()

    def test_codigos_e_contagens_nao_se_confundem(self):
        rows = [(1500, "0000023", "Hospital A"), (0, "0000345", "Hospital B")]
        out = AgentResult(
            "Óbitos por hospital?",
            "",
            result=QueryResult(["obitos", "cnes", "hospital"], rows, 0),
        )
        self.assertEqual(
            _resposta_contagens(out),
            "Óbitos: 0000023 / Hospital A (1.500), 0000345 / Hospital B (0).",
        )

    def test_codigo_ja_presente_no_rotulo(self):
        rows = [("J189", "J189 — Pneumonia", 1234), ("I64", "AVC", 5)]
        res = QueryResult(["cid", "diagnostico", "internacoes"], rows, 0)
        out = AgentResult("Diagnósticos mais frequentes?", "", result=res)
        self.assertEqual(
            _resposta_contagens(out),
            "Internações: J189 — Pneumonia (1.234), I64 / AVC (5).",
        )
        self.assertEqual(res.rows[0], ("J189", "J189 — Pneumonia", 1234))

    def test_geografia_exige_perspectiva(self):
        res = QueryResult(["uf", "internacoes"], [("SC", 12), ("RS", 0)], 0)
        out = AgentResult("Internações por UF?", "", result=res)
        for sql in ["SELECT 1", "SELECT MUNIC_MOV, MUNIC_RES"]:
            res.sql = sql
            self.assertIsNone(_resposta_contagens(out))
        for name, expected in [("munic_res", "residência"), ("MUNIC_MOV", "hospital")]:
            res.sql = f"SELECT {name}"
            self.assertIn(expected, _resposta_contagens(out))

    def test_top_tres_por_valor_e_sem_perder_pedido_de_lista_completa(self):
        rows = [(f"Grupo {i}", i) for i in range(12)]
        out = AgentResult(
            "Maiores grupos?", "", result=QueryResult(["capitulo", "obitos"], rows, 0)
        )
        self.assertIn(
            "Grupo 11 (11), Grupo 10 (10), Grupo 9 (9)", _resposta_contagens(out)
        )
        for q in ["Quero todos os grupos", "Menores grupos?"]:
            out.question = q
            self.assertIsNone(_resposta_contagens(out))

    def test_resultados_inseguros(self):
        cols = ["ano", "internacoes"]
        for result in [
            QueryResult(cols, [], 0),
            QueryResult(cols, self.rows, 0, truncated=True),
            QueryResult(cols, self.rows, 0, extra={"hit_injected_limit": True}),
            QueryResult(["ano", "taxa"], self.rows, 0),
            QueryResult(["internacoes", "obitos"], self.rows, 0),
            QueryResult(["ano", "internacoes", "media"], [(2023, 2, 1)], 0),
            QueryResult(["ano", "ano", "internacoes"], [(2023, 2023, 2)], 0),
            QueryResult(cols, [(2023, 2), (2023, 1)], 0),
            *[QueryResult(cols, [(2022, v)], 0) for v in (None, True, -1, 0.5, "5")],
            *[QueryResult(cols, [(v, 1)], 0) for v in (None, " ", False, 0, 2030)],
        ]:
            with self.subTest(result=result):
                self.assertIsNone(
                    _resposta_contagens(AgentResult("Q", "", result=result))
                )
        out = AgentResult("Q", "", attempts=2, result=self.result)
        self.assertIsNone(_resposta_contagens(out))
        out.attempts = 1
        out.chart = dict(kind="linha", series="sexo", y="internacoes")
        self.assertIsNone(_resposta_contagens(out))
