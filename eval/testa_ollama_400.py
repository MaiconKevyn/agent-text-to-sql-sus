"""Testes da coleta local e da consolidação, sem rede ou inferência."""

import json
import unittest
from unittest.mock import Mock, patch

from eval.ollama_400 import Local, agent, identify, llm, row_for
from eval.resumo_ollama_400 import check, rates


class TestLocal(unittest.TestCase):
    def setUp(self):
        self.client = Mock()
        self.local = Local(self.client, "modelo:4b")
        self.local.begin(2, 7)
        self.reply = {
            "model": "modelo:4b",
            "done": True,
            "done_reason": "stop",
            "message": {"content": json.dumps({"sql": "select 1"})},
            "prompt_eval_count": 50,
            "eval_count": 10,
        }
        self.client.post.return_value.json.return_value = self.reply
        self.args = {
            "system": "abc",
            "messages": [{"role": "user", "content": "q"}],
            "model": "base",
        }

    def test_only_generative_stages(self):
        schema = {"type": "object"}
        decision, original = llm.decide, agent.complete
        with patch.object(agent, "complete", self.local.complete):
            for name in ("geracao_sql", "correcao_sql"):
                self.assertEqual(
                    agent.complete(**self.args, schema=schema, schema_name=name),
                    {"sql": "select 1"},
                )
            self.reply["message"]["content"] = "texto"
            self.assertEqual(agent.complete(**self.args), "texto")
            self.assertIs(llm.decide, decision)
            with self.assertRaises(KeyError):
                agent.complete(**self.args, schema_name="decisions")
        self.assertIs(agent.complete, original)
        calls = [c.kwargs["json"] for c in self.client.post.call_args_list]
        self.assertEqual(
            [x["options"]["seed"] for x in calls], [200070, 200071, 200072]
        )
        self.assertEqual([x.get("format") for x in calls], [schema, schema, None])
        self.assertTrue(
            all(x["model"] == "modelo:4b" and not x["think"] for x in calls)
        )
        self.assertEqual(calls[0]["messages"][0], {"role": "system", "content": "abc"})
        self.local.begin(2, 8)
        self.assertEqual(self.local.events, [])

    def test_rejects_remote(self):
        self.client.get.return_value.json.return_value = {
            "models": [{"name": "modelo:4b", "remote_host": "https://example.org"}]
        }
        with self.assertRaises(ValueError):
            identify(self.client, "modelo:4b")

    def test_truncated(self):
        self.reply["done_reason"] = "length"
        with self.assertRaises(ValueError):
            self.local.complete(**self.args)
        self.assertEqual(self.local.events[0]["error"], "ValueError")

    def test_complete_panel(self):
        rec = {
            "id": "x",
            "difficulty": "facil",
            "action": "sql",
            "status": "OK",
            "elapsed_s": 1,
            "action_ok": True,
            "sql_executed": True,
            "result_ok": True,
            "correct": True,
            "in_prompt": False,
            "stages": [],
            "predicted_sql": "select 1",
            "answer": "privado",
        }
        events = [{"stage": "generation", "elapsed_s": 0.8}]
        rows = [row_for(rec, events, rnd, 1) for rnd in range(1, 4)]
        cases = {"x": rec}
        self.assertNotIn("answer", rows[0])
        self.assertNotIn("predicted_sql", rows[0])
        self.assertEqual(rows[0]["eval_count"], "")
        check(rows, cases)
        with self.assertRaises(ValueError):
            check(rows[:2], cases)
        with self.assertRaises(ValueError):
            check([rows[0], rows[0], rows[2]], cases)
        rows[0]["decisions"] = 1
        with self.assertRaises(ValueError):
            check(rows, cases)

    def test_sample_sd(self):
        rounds = [
            {
                "runs": 400,
                "correct": c,
                "action_ok": 400,
                "result_ok": 390,
                "sql_executed": 400,
            }
            for c in (380, 384, 388)
        ]
        result = rates("total", rounds)
        self.assertEqual(result["correct_mean_pct"], 96)
        self.assertEqual(result["correct_sd_pp"], 1)
        self.assertEqual(result["result_ok_sd_pp"], 0)
