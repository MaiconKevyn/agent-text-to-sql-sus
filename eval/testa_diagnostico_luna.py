import unittest
from collections import Counter

from eval.diagnostico_luna import apply_policies, diagnosis, review_schedule
from eval.revisao_pareada import prompt


class TestDiagnostico(unittest.TestCase):
    def test_only_alerts(self):
        data = {"pergunta": "Taxa?", "escolha": "", "sql": "SELECT 1"}
        for choice in ("populacao", "escopo", "denominador"):
            event = {
                "choice": choice,
                "status": "ok",
                "confidence": 0.7,
                "gold": "proibido",
            }
            text = prompt(data, diagnosis(event))
            self.assertIn("parecer", text)
            self.assertIn(choice, text)
            self.assertNotIn("confidence", text)
            self.assertNotIn("proibido", text)
            self.assertIsNone(diagnosis(dict(event, status="timeout")))
        for choice in ("correto", "incerto", "invalido"):
            self.assertEqual(
                prompt(data, diagnosis({"choice": choice, "status": "ok"})),
                prompt(data),
            )

    def test_shared_candidates(self):
        keys = [("v32", str(i), "1", "", "") for i in range(5)]
        events = {k: {"choice": "escopo", "status": "ok"} for k in keys[:4]}
        picks = {
            "B": {keys[0]: "risk"},
            "C": {k: "alert" if k in events else "direct" for k in keys},
        }
        jobs = dict(review_schedule(picks, events))
        self.assertEqual(Counter(jobs.values()), {"ND": 2, "DN": 2, "N": 1})
        reviews = {
            (k, kind): {"kind": kind} for k, order in jobs.items() for kind in order
        }
        rows = dict(
            apply_policies(
                {k: {"action": "sql"} for k in keys}, {}, events, picks, reviews
            )
        )
        self.assertEqual(len(rows), 20)
        self.assertNotIn("review", rows["A", 1, "0"])
        self.assertIs(rows["B", 1, "0"]["review"], rows["C", 1, "0"]["review"])
        self.assertIs(rows["D", 1, "4"]["review"], rows["C", 1, "4"]["review"])
        for i in range(4):
            self.assertEqual(rows["D", 1, str(i)]["review"]["kind"], "D")
            self.assertEqual(rows["C", 1, str(i)]["review"]["kind"], "N")
