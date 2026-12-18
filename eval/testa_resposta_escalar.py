"""Exercita o caminho síncrono e os eventos usados pela API, sem chamadas externas."""
from decimal import Decimal
from pathlib import Path
import sys
from unittest import TestCase, main
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.agent import TextToSQLAgent, _resposta_escalar
from src.db import QueryResult


class ScalarAnswerTest(TestCase):
    def setUp(self):
        self.plan = dict(answerable=True, sql="select 0 as valor",
                         escalar=dict(coluna="valor", rotulo="Valor nominal autorizado", unidade="reais"),
                         assumptions=["Consideradas as altas no período."])
        self.res = QueryResult(["valor"], [(Decimal("1234.56"),)], 0.01, sql=self.plan["sql"])

    def test_entrypoints_use_database_value_and_keep_caveat(self):
        agent = TextToSQLAgent(db=Mock())
        agent.db.run.return_value = self.res
        with (patch("src.agent.link_values",return_value=""),
              patch.object(agent,"generate_sql",return_value=self.plan),
              patch.object(agent,"synthesize",side_effect=AssertionError),
              patch.object(agent,"synthesize_streaming",side_effect=AssertionError)):
            answer = agent.ask("Qual o valor autorizado?").answer
            events = list(agent.ask_stream("Qual o valor autorizado?"))
            self.assertIn("R$ 1.234,56",answer)
            self.assertIn(self.plan["assumptions"][0],answer)
            self.assertEqual("".join(e["text"] for e in events if e["type"]=="token"),answer)
            self.assertEqual(events[-1]["type"],"done")

    def test_preserves_requested_percentage_precision(self):
        self.plan["escalar"].update(unidade="percentual_0_100", rotulo="Taxa")
        for number, precision, expected in [
            ("4.3", "duas casas decimais", "4,30%"),
            ("0.01", "2 casas decimais", "0,01%"),
            ("3.125", "três casas decimais", "3,125%"),
            ("42.1932", "", "42,1932%"),
        ]:
            self.res.rows = [(Decimal(number),)]
            self.assertIn(expected, _resposta_escalar(self.plan, self.res, 1, precision))
        self.assertIsNone(_resposta_escalar(self.plan, self.res, 1, "999 casas decimais"))

    def test_short_list_matches_stream_and_keeps_caveat(self):
        self.plan["escalar"].update(unidade="contagem", rotulo="Altas por UF de residência")
        self.plan["chart"] = None
        agent = TextToSQLAgent(db=Mock())
        agent.db.run.return_value = QueryResult(
            ["valor", "uf"], [(1021, "RS"), (0, "SC")], 0.01, sql=self.plan["sql"]
        )
        with (
            patch("src.agent.link_values", return_value=""),
            patch.object(agent, "generate_sql", return_value=self.plan),
            patch.object(agent, "synthesize", side_effect=AssertionError),
            patch.object(agent, "synthesize_streaming", side_effect=AssertionError),
        ):
            question = "Quantas altas por UF de residência no RS e em SC?"
            answer = agent.ask(question).answer
            events = list(agent.ask_stream(question))
        self.assertIn("RS (1.021), SC (0)", answer)
        self.assertIn(self.plan["assumptions"][0], answer)
        self.assertEqual("".join(e["text"] for e in events if e["type"] == "token"), answer)
        self.assertFalse(any(e["type"] == "chart" for e in events))

    def test_short_list_requires_complete_distinct_categories(self):
        self.res.columns = ["uf", "valor"]
        for rows in [
            [(None, 1)], [(42054821, 1.75)], [(10530672, 2020)], [(" ", 1)], [(False, 1)], [("RS", None)],
            [("RS", 1), ("RS", 2)], [(str(i), 10) for i in range(6)],
        ]:
            with self.subTest(rows=rows):
                self.res.rows = rows
                self.assertIsNone(_resposta_escalar(self.plan, self.res, 1))
        self.res.rows = [("RS", 5)]
        self.res.extra["hit_injected_limit"] = True
        self.assertIsNone(_resposta_escalar(self.plan, self.res, 1))
        self.res.extra.clear()
        self.assertIsNone(_resposta_escalar(dict(self.plan, escalar=None), self.res, 1))
        self.assertIsNone(_resposta_escalar(dict(self.plan, chart={"kind":"barra"}), self.res, 1))
        self.assertIsNone(_resposta_escalar(self.plan, self.res, 2))
        self.res.columns = ["uf", "valor", "ano"]
        self.res.rows = [("RS", 10, 2024)]
        self.assertIsNone(_resposta_escalar(self.plan, self.res, 1))

    def test_rounds_half_up_without_mutating_the_data(self):
        self.res.rows = [(Decimal("4.305"),)]
        self.assertIn("4,31", _resposta_escalar(self.plan, self.res, 1))
        self.assertEqual(self.res.rows, [(Decimal("4.305"),)])

    def test_falls_back_for_ambiguous_or_incomplete_results(self):
        for cells in [[], [(None,)], [(True,)], [(1,), (2,)], [(float("nan"),)]]:
            with self.subTest(rows=cells):
                self.res.rows = cells
                self.assertIsNone(_resposta_escalar(self.plan,self.res,1))
        self.res.rows = [(0,)]
        self.assertIn("0,00",_resposta_escalar(self.plan,self.res,1))
        self.assertIsNone(_resposta_escalar(self.plan,self.res,2))
        self.assertIsNone(_resposta_escalar(dict(self.plan,chart={"kind":"linha"}),self.res,1))
        self.res.truncated=True
        self.assertIsNone(_resposta_escalar(self.plan,self.res,1))
        self.res.truncated=False
        self.res.columns=["outra"]
        self.assertIsNone(_resposta_escalar(self.plan,self.res,1))


if __name__ == "__main__":
    main()
