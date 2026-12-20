import json
import unittest
from unittest.mock import Mock

from eval.decisions_luna import body, judge, read_choice
from eval.resumo_decisions_luna import metrics


def reply(choice):
    return {
        "answers": [
            {"choice": choice, "name": "veredito", "type": "choice", "confidence": 0.1}
        ]
    }


class DecisionsLunaTest(unittest.TestCase):
    def test_allowlist(self):
        item = {
            "pergunta": "Total?",
            "sql": "SELECT count(*) FROM t",
            "correct": False,
            "id": "segredo",
            "gold_sql": "segredo",
            "pred_rows": ["segredo"],
        }
        req = body(item, "t(x)")
        self.assertEqual(set(req), {"model", "input", "questions"})
        self.assertNotIn("segredo", json.dumps(req))
        self.assertEqual(
            json.loads(req["input"].split("\n\n")[1]),
            {"pergunta": "Total?", "sql": item["sql"]},
        )

    def test_choice_without_cutoff(self):
        self.assertEqual(read_choice(reply("tempo")), ("tempo", 0.1))
        with self.assertRaises(ValueError):
            read_choice(reply("outro"))

    def test_invalid(self):
        client = Mock()
        client.post.return_value = reply("outro")
        event = judge(client, (0, {}))
        self.assertEqual(event["status"], "invalido")
        self.assertEqual(event["choice"], "incerto")
        self.assertIsNone(event["cost_usd"])
        client.post.assert_called_once()

    def test_full_and_result(self):
        rows = [
            {
                "correct": c,
                "result_ok": s,
                "alert": a,
                "choice": v,
                "status": t,
                "cost_usd": None,
                "elapsed_s": 1,
            }
            for c, s, a, v, t in [
                (1, 1, 1, "tempo", "ok"),
                (0, 0, 1, "tempo", "ok"),
                (0, 1, 0, "correto", "ok"),
                (1, 1, 0, "incerto", "timeout"),
            ]
        ]
        full = metrics(rows, "correct")
        sql = metrics(rows, "result_ok")
        self.assertEqual((full["tp"], full["fp"], full["fn"], full["tn"]), (1, 1, 1, 1))
        self.assertEqual((sql["tp"], sql["fp"], sql["fn"], sql["tn"]), (1, 1, 0, 2))
        self.assertEqual(
            (sql["failures"], sql["uncertain"], sql["missing_cost"]), (1, 1, 4)
        )
