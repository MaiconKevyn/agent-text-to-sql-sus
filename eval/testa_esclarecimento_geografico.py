"""Valida o histórico pendente na sessão local e na API de chat."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src import api
from src.agent import ChatSession, GEOGRAPHY_QUESTION, TextToSQLAgent, Turn
from src.chats import Conversas, routes as chat_routes


class GeographyTest(TestCase):
    def setUp(self):
        self.question = "Qual foi o custo médio das internações na região Sul?"
        self.agent = TextToSQLAgent(db=object())
        self.plan = {"answerable": False, "esclarecer_geografia": True, "sql": ""}

    def test_pending_turn_in_session(self):
        with patch.object(self.agent, "generate_sql", return_value=self.plan), patch(
            "src.agent.validate_sql", side_effect=AssertionError
        ):
            session = ChatSession(self.agent)
            response = session.ask(self.question)
            self.assertTrue(response.clarify_geography)
            self.assertEqual(session.history, [Turn(self.question, None, True)])
            self.assertIn(self.question, self.agent._render_history(session.history))
            session.reset()
            self.assertEqual(session.history, [])

    def test_http_history_after_reopening_chat(self):
        with TemporaryDirectory() as temp, patch.object(chat_routes, "conversas", Conversas(temp)), patch.object(
            api, "agente", return_value=self.agent
        ), patch.object(self.agent, "generate_sql", return_value=self.plan) as planner, TestClient(api.app) as client:
            response = client.get("/api/ask", params={"q": self.question})
            events = [json.loads(line[5:]) for line in response.text.splitlines() if line.startswith("data:")]
            kinds = [e["type"] for e in events]
            self.assertIn("clarify_geography", kinds)
            self.assertNotIn("refused", kinds)
            self.assertNotIn("sql", kinds)
            question = "".join(e["text"] for e in events if e["type"] == "token")
            self.assertEqual(question, GEOGRAPHY_QUESTION)
            chat = client.post("/api/chats").json()["id"]
            client.post(f"/api/chats/{chat}/turns", json={
                "question": self.question, "text": question, "clarifyGeography": True,
            }).raise_for_status()
            turns = client.get(f"/api/chats/{chat}").json()["turns"]
            client.get("/api/ask", params={"q": "Pelo hospital.", "history": json.dumps(turns)}).raise_for_status()
            self.assertEqual(planner.call_args.args[2], [Turn(self.question, None, True)])


if __name__ == "__main__":
    main()
