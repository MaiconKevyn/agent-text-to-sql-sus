"""Contrato da etapa 5.4. Usa apenas os arquivos versionados."""

import json
import re
from collections import Counter
from itertools import combinations
from unittest import TestCase

import yaml

from eval.auditoria.auditar import inputs
from eval.auditoria.validar_54 import contraprovas
from eval.rescore import replay
from eval.run_eval import (
    BENCHMARK,
    LEVELS,
    SNAPSHOT,
    SNAPSHOTS,
    V3,
    check_snapshot,
    decode,
    sha,
)
from eval.scoring import normalize, results_match, validate_cases
from src.schema_context import load_schema


def text_key(case):
    return " ".join(re.findall("[a-z0-9]+", normalize(case["question"])))


def sql_key(case):
    sql = case.get("gold_sql") or case.get("query") or case.get("sql") or ""
    return "".join(sql.lower().split()).rstrip(";")


class BenchmarkV31(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = yaml.safe_load(BENCHMARK.read_text())
        validate_cases(cls.spec["cases"])
        cls.active = {c["id"]: c for c in cls.spec["cases"]}
        cls.previous = yaml.safe_load(V3.read_text())["cases"]
        cls.new = [c for c in cls.active.values() if c["source"] == "etapa_54"]
        cls.gold = json.loads(SNAPSHOT.read_text(), object_hook=decode)["cases"]

    def test_balance_and_reserve(self):
        previous = {c["id"]: c for c in self.previous if c.get("gold_sql")}
        ids = self.spec["reserved"]
        self.assertEqual(len(ids), 6)
        self.assertEqual(len(set(ids)), 6)
        self.assertTrue(all(previous[k]["difficulty"] == "media" for k in ids))
        self.assertEqual(previous.keys() - self.active.keys(), set(ids))
        self.assertEqual(
            self.active.keys() - previous.keys(), {c["id"] for c in self.new}
        )
        self.assertEqual(
            Counter(c["difficulty"] for c in self.new),
            {"facil": 29, "dificil": 16, "muito_dificil": 54},
        )
        self.assertEqual(
            Counter(c["difficulty"] for c in self.active.values()),
            dict.fromkeys(LEVELS, 100),
        )
        self.assertTrue(all(c["gold_sql"] for c in self.active.values()))
        frozen = json.loads(SNAPSHOTS[V3].read_text(), object_hook=decode)["cases"]
        inherited = {}
        for k in self.active.keys() & previous.keys():
            self.assertEqual(previous[k], self.active[k])
            inherited[k] = frozen[k]["rows"]
        check_snapshot(self.spec, 211824495, inherited)

    def test_unique_questions_and_queries(self):
        old, _ = inputs()
        root = BENCHMARK.parent
        history = [
            *old,
            *self.previous,
            *load_schema()["examples"],
            *yaml.safe_load((root / "geografia_42.yaml").read_text())["cases"],
            *json.loads((root / "legacy/ground_truth_228.json").read_text()),
        ]
        for key in (text_key, sql_key):
            self.assertEqual(len(set(map(key, self.active.values()))), 400)
            self.assertFalse(set(map(key, self.new)).intersection(map(key, history)))
        for query in contraprovas(self.spec["cases"]):
            self.assertNotEqual(sql_key(query), sql_key(self.active[query["id"]]))

    def test_replay_new_cases(self):
        rows = {c["id"]: self.gold[c["id"]]["rows"] for c in self.new}
        report = {
            "hashes": {"eval/" + BENCHMARK.name: sha(BENCHMARK)},
            "n_cases": len(rows),
            "gold_rows": rows,
            "results": [
                {
                    "id": k,
                    "question": self.active[k]["question"],
                    "action": "sql",
                    "answer": "ok",
                    "pred_rows": values,
                }
                for k, values in rows.items()
            ],
        }
        self.assertTrue(all(r["correct"] for r in replay(report)))

    def test_equal_results_are_reviewed(self):
        # Três universos municipais e três indicadores distintos de valor zero.
        reviewed = [
            ("trap_municipios_validos", "gt_gt006", "gt_gt162"),
            ("gt_gt057", "gt_gt159", "c24_cid_discordante"),
        ]
        pairs = set()
        for a, b in combinations(self.active, 2):
            x, y = self.gold[a]["rows"], self.gold[b]["rows"]
            if len(x) != len(y) or len(x[0]) != len(y[0]):
                continue
            if results_match(
                x, y, False, decimal_places=self.active[a].get("decimal_places")
            )[0]:
                pairs.add(frozenset((a, b)))
        self.assertEqual(
            pairs, {frozenset(p) for ids in reviewed for p in combinations(ids, 2)}
        )
