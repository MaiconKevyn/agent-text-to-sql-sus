"""Atalho geográfico com cliente simulado e sem DuckDB."""

from collections import Counter
from unittest import TestCase
from unittest.mock import Mock, patch

from eval.geografia_42 import cases, order
from eval.scoring import expected_action
from src.agent import ChatSession, GEOGRAPHY_QUESTION, TextToSQLAgent, Turn
from src.geography import should_clarify
from src.telemetry import collect


class GeographyShortcutTest(TestCase):
    question = "Mostre o total de internações por UF em julho de 2015."

    def setUp(self):
        self.agent = TextToSQLAgent(db=Mock(), geography="local")
        self.agent._hints = Mock(return_value="")

    @patch("src.agent.complete")
    def test_local_session_and_stream(self, complete):
        session = ChatSession(self.agent)
        answer = session.ask(self.question)
        self.assertTrue(answer.clarify_geography)
        self.assertEqual(answer.answer, GEOGRAPHY_QUESTION)
        self.assertEqual(session.history, [Turn(self.question, None, True)])
        events = list(self.agent.ask_stream(self.question))
        kinds = [e["type"] for e in events]
        self.assertIn("clarify_geography", kinds)
        self.assertNotIn("sql", kinds)
        self.assertNotIn("refused", kinds)
        self.assertIn("done", kinds)
        self.assertEqual(
            "".join(e["text"] for e in events if e["type"] == "token"),
            GEOGRAPHY_QUESTION,
        )
        complete.assert_not_called()
        self.agent.db.run.assert_not_called()
        complete.return_value = {"sql": "SELECT 1"}
        self.agent.generate_sql("Pelo local do hospital.", history=session.history)
        self.assertIn(
            self.question, complete.call_args.kwargs["messages"][0]["content"]
        )

    @patch("src.geography.decide")
    @patch("src.agent.complete", return_value={"sql": "SELECT 1"})
    def test_preserve_plan(self, complete, decision):
        for kwargs in [
            dict(history=[Turn("Onde?", None, True)]),
            dict(history=[Turn("Moradores", "SELECT MUNIC_RES FROM internacao")]),
            dict(contexto_tema="Filtros já confirmados"),
        ]:
            self.agent.geography = "decisions"
            self.agent.generate_sql(self.question, **kwargs)
        self.assertEqual(complete.call_count, 3)
        for q in [
            "Quantas altas de residentes por UF?",
            "Óbitos por cidade do hospital?",
            "Altas em cada estado em 2003?",
            "Quantas internações no país?",
            "Número de municípios cadastrados?",
            "Previsão de internações por UF para 2028?",
            "Internações por UF de residência e UF de atendimento em 2018?",
        ]:
            self.assertFalse(should_clarify("decisions", q, ""))
        self.assertFalse(should_clarify("current", self.question, ""))
        decision.assert_not_called()

    def test_city_hint(self):
        hints = "Municípios:\n  410690 = Curitiba / PR"
        self.assertTrue(should_clarify("local", "Quantas altas em Curitiba?", hints))
        self.assertFalse(should_clarify("local", "Quantas altas em 2021?", hints))

    @patch("src.llm.client")
    @patch("src.agent.complete", return_value={"sql": "SELECT 1"})
    def test_decisions_and_fallback(self, complete, client):
        self.agent.geography = "decisions"
        post = client.return_value.with_options.return_value.post
        for choice, confidence, early in [
            ("esclarecer", 0.65, True),
            ("esclarecer", 0.64, False),
            ("seguir", 0.95, False),
            ("invalido", 1, False),
        ]:
            post.return_value = {
                "answers": [
                    dict(
                        name="geografia",
                        type="choice",
                        choice=choice,
                        confidence=confidence,
                    )
                ]
            }
            complete.reset_mock()
            plan = self.agent.generate_sql(self.question)
            self.assertEqual(plan.get("esclarecer_geografia", False), early)
            self.assertEqual(complete.called, not early)
            self.assertEqual(post.call_args.kwargs["body"]["input"], self.question)
        post.side_effect = TimeoutError()
        with collect() as events:
            plan = self.agent.generate_sql(self.question)
        self.assertEqual(plan["sql"], "SELECT 1")
        self.assertEqual(events[0]["stage"], "decisions")
        self.assertIsNone(events[0]["cost_usd"])

    def test_homonimos_e_indicador_municipal(self):
        hints = "Municípios:\n  230780 = Marco / CE\n  240920 = Passagem / RN"
        for q in [
            "Quantas internações em março de 2018?",
            "Total de altas com indicação de passagem pela UTI?",
            "Em qual município foi maior a mortalidade infantil em 2021?",
        ]:
            self.assertFalse(should_clarify("local", q, hints))
        self.assertTrue(should_clarify("local", "Quantas altas em Marco?", hints))

    def test_benchmark(self):
        new = cases()["geografia"]
        self.assertEqual(
            Counter(map(expected_action, new)), dict(sql=50, esclarecer=30, recusar=10)
        )
        self.assertEqual(sum(bool(c.get("history")) for c in new), 14)
        for n in range(3):
            self.assertEqual(len({order(i, n) for i in range(6)}), 6)
        for i in range(6):
            self.assertEqual({order(i, n)[0] for n in range(3)}, set("ABC"))
