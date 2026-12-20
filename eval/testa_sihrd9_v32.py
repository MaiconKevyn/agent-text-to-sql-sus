"""Compatibilidade da v3.1 e contratos optativos da revisão 5.8."""

from collections import Counter
from unittest import TestCase

import yaml

from eval.run_eval import BENCHMARK, LEVELS, SNAPSHOT, SNAPSHOTS, V31
from eval.scoring import normalize, score, validate_cases
from eval.summarize_pairs import read


class BenchmarkV32(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = yaml.safe_load(BENCHMARK.read_text())
        cls.previous = yaml.safe_load(V31.read_text())
        cls.cases = {c["id"]: c for c in cls.spec["cases"]}
        cls.old = {c["id"]: c for c in cls.previous["cases"]}

    def test_same_references(self):
        validate_cases(self.spec["cases"])
        self.assertEqual(list(self.cases), list(self.old))
        self.assertEqual(self.spec["reserved"], self.previous["reserved"])
        self.assertEqual(read(SNAPSHOT)["cases"], read(SNAPSHOTS[V31])["cases"])
        self.assertEqual(
            Counter(c["difficulty"] for c in self.cases.values()),
            dict.fromkeys(LEVELS, 100),
        )
        self.assertEqual(
            len({normalize(c["question"]) for c in self.cases.values()}), 400
        )
        edits = set()
        for k, c in self.cases.items():
            self.assertEqual(c["gold_sql"], self.old[k]["gold_sql"])
            self.assertEqual(c["difficulty"], self.old[k]["difficulty"])
            if c["question"] != self.old[k]["question"]:
                edits.add(k)
            if ["2025"] in self.old[k].get("answer_must_mention", []):
                self.assertEqual(c["partial_year"], 2025)
        self.assertEqual(edits, {"s54_x42", "s54_x54"})

    def check_score(
        self, key, gold, rows, expected, answer="B342. Dados de 2025 são parciais."
    ):
        result = score(self.cases[key], {"action": "sql", "answer": answer}, gold, rows)
        self.assertEqual(result["correct"], expected, result)

    def test_year_in_context(self):
        for text, ok in [
            ("Dados de 2025 são parciais.", True),
            ("Cobertura parcial de 2025.", True),
            (
                "Em 2025, o total chegou a 1.230. Os dados de 2025 estão incompletos.",
                True,
            ),
            ("2025 está completo. Cobertura parcial de 2024.", False),
            ("2025 não está incompleto.", False),
            (
                "2025 está completo, mas a cobertura parcial de 2024 requer cautela.",
                False,
            ),
            ("Há campos de diagnóstico incompletos em 2025.", False),
            ("2025 teve diagnóstico secundário parcialmente preenchido.", False),
            ("Em 2025 os campos de diagnóstico estão incompletos.", False),
            ("Os dados são parciais.", False),
        ]:
            self.check_score("gt_gt232", [[2025, 1]], [[2025, 1]], ok, text)

    def test_uf_only(self):
        gold = [["0027863", 26, 31, 98.52]]
        rows = [["31", "0027863", 26, 98.52]]
        self.check_score("s54_x35", gold, rows, True)
        self.check_score("s54_x35", gold, [[31, 27863, 26, 98.52]], False)
        self.check_score("s54_x35", gold, [["031", "0027863", 26, 98.52]], False)
        self.check_score("s54_x35", gold, [[31, "0027863", "26", 98.52]], False)
        self.assertFalse(
            score(self.old["s54_x35"], {"action": "sql", "answer": "ok"}, gold, rows)[
                "correct"
            ]
        )

    def test_season(self):
        for label, ok in [("Inverno (jun–ago)", True), ("Inverno (jun–set)", False)]:
            self.check_score("gt_gt203", [[2025, "inverno"]], [[2025, label]], ok)

    def test_series(self):
        gold = [[2024, 30, 4], [2025, 15, 2]]
        rows = [
            [2024, "Óbitos", 4],
            [2025, "Internações", 15],
            [2024, "Internações", 30],
            [2025, "Óbitos", 2],
        ]
        self.check_score("gt_gt182", gold, rows, True)
        self.check_score("gt_gt182", gold, rows, False, "2025 parcial")
        for bad in [
            rows[:-1],
            rows + rows[:1],
            rows[:-1] + [[2024, "Óbitos", 2]],
            rows[:-1] + [[2025, "Mortes evitáveis", 2]],
            rows[:-1] + [[2025, "Óbitos", 3]],
        ]:
            self.check_score("gt_gt182", gold, bad, False)
        self.check_score(
            "gt_gt134", [[1, 2.1, 3.5]], [[1, "MA", 2.1], [1, "RS", 3.5]], False
        )
