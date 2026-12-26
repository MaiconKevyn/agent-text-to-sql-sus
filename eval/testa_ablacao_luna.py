import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from eval.ablacao_luna import ARMS, LIMITS, schedule, seal, select
from eval.resumo_ablacao_luna import intervals, turn
from eval.selecao_revisao import tiebreak


class TestAblacao(unittest.TestCase):
    def test_positions(self):
        tasks = list(schedule(range(400)))
        self.assertEqual(len(tasks), 1200)
        self.assertEqual(len({(n, i) for n, i, _ in tasks}), 1200)
        self.assertEqual(
            Counter(
                (i, arm, order.index(arm)) for _, i, order in tasks for arm in order
            ),
            {(i, a, p): 1 for a in ARMS for i in range(400) for p in range(3)},
        )

    def test_selection(self):
        signals = {
            ("v32", str(i), str(n), "", ""): ("correto", "or")
            for i in range(40)
            for n in range(1, 4)
        }
        last = max(signals, key=tiebreak)
        events = {
            k: {"status": "ok", "choice": "populacao" if k == last else "incerto"}
            for k in signals
        }
        pair = {"B": signals, "C": signals}
        picks = select(pair, events)
        for arm in "BC":
            self.assertEqual(
                Counter(int(k[2]) for k in picks[arm]),
                dict(enumerate(LIMITS["v32"], 1)),
            )
        self.assertNotIn(last, picks["B"])
        self.assertEqual(picks["C"][last], "alert")
        events[last]["status"] = "timeout"
        picks = select(pair, events)
        self.assertEqual(picks["C"], picks["B"])
        with self.assertRaises(ValueError):
            select(pair, {})

    def test_grading_and_fallback(self):
        case = {
            "difficulty": "media",
            "question": "Total?",
            "gold_sql": "select 1",
            "partial_year": 2025,
        }
        x = {"action": "sql", "pred_rows": [[1]], "answer": "1"}
        record = {
            "action": "sql",
            "pred_rows": [[0]],
            "answer": "0",
            "review": {"action": "revise", "execution": x},
        }
        key = ("B", 1, "id")
        result = turn(key, case, [[1]], record)
        self.assertEqual((result["sql"], result["full"]), (1, 0))
        record["review"]["execution"] = {"action": "error"}
        result = turn(key, case, [[1]], record)
        self.assertEqual((result["sql"], result["full"]), (0, 0))

    def test_seal(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp) / "base"
            folder.mkdir()
            path = folder / "x.json"
            path.write_text("{}")
            seal(folder, True)
            path.write_text("[]")
            with self.assertRaises(ValueError):
                seal(folder, False)

    def test_intervals(self):
        rows = [
            {
                "id": "x",
                "round": n,
                "arm": a,
                "difficulty": "facil",
                "full": int(a == "C"),
                "sql": 1,
            }
            for a in ARMS
            for n in (1, 2, 3)
        ]
        pair = list(intervals(rows, reps=100))
        self.assertEqual(
            (pair[0]["lower"], pair[0]["upper"], pair[1]["delta_pp"]), (100, 100, 0)
        )
        with self.assertRaises(ValueError):
            list(intervals(rows[1:]))
