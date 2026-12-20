"""Contrato da etapa 5.3. Usa os gabaritos versionados e dados locais de teste."""

import json
from collections import Counter
from unittest import TestCase

import duckdb
import yaml

from eval.auditoria.auditar import inputs
from eval.rescore import replay
from eval.run_eval import (
    BENCHMARK,
    LEVELS,
    SNAPSHOT,
    check_snapshot,
    decode,
    metrics,
    sha,
)
from eval.scoring import (
    expected_action,
    normalize,
    results_match,
    score,
    validate_cases,
)
from src.db import enforce_limit


class BenchmarkV3(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec = yaml.safe_load(BENCHMARK.read_text())
        validate_cases(cls.spec["cases"])
        cls.cases = {c["id"]: c for c in cls.spec["cases"]}
        cls.frozen = json.loads(SNAPSHOT.read_text(), object_hook=decode)["cases"]
        original, cls.gold = inputs()
        cls.original = {c["id"]: c for c in original}

    def test_lineage(self):
        merged = self.spec["merged_into"]
        self.assertEqual(len(merged), 8)
        self.assertEqual(self.original.keys() - self.cases.keys(), merged.keys())
        self.assertFalse(self.cases.keys() - self.original.keys())
        self.assertEqual(
            len({normalize(c["question"]) for c in self.cases.values()}), 330
        )
        for alias, target in merged.items():
            self.assertIn(target, self.cases)
            self.assertEqual(
                results_match(
                    self.gold[alias], self.gold[target], False, decimal_places=2
                ),
                (True, "exato"),
            )
        for k, c in self.cases.items():
            self.assertEqual(c["source"], self.original[k]["source"])
            self.assertEqual(expected_action(c), expected_action(self.original[k]))
            self.assertIn(c["difficulty"], LEVELS)
            self.assertTrue(c["criterion"].strip())
        self.assertEqual(
            Counter(map(expected_action, self.cases.values())),
            {"sql": 307, "recusar": 16, "esclarecer": 7},
        )

    def test_reference_delta(self):
        changed = set()
        check_snapshot(self.spec, 211824495, {})
        for k, c in self.cases.items():
            if not c.get("gold_sql"):
                self.assertEqual(self.frozen[k]["rows"], [])
                continue
            rows = self.frozen[k]["rows"]
            self.assertTrue(rows)
            _, limit = enforce_limit(c["gold_sql"])
            if limit:
                self.assertLess(len(rows), limit, k)
            if c.get("ordered"):
                self.assertGreater(len(rows), 1, k)
            if k in {"gt_gt082", "gt_gt204"}:
                self.assertTrue(all(row[1] for row in rows))
                rows = [[r[0], *r[2:]] for r in rows]
            if results_match(
                self.gold[k],
                rows,
                self.original[k].get("ordered", False),
                decimal_places=c.get("decimal_places"),
            ) != (True, "exato"):
                changed.add(k)
        self.assertEqual(changed, {"trap_municipios_validos", "gt_gt028"})
        self.assertEqual(self.frozen["trap_municipios_validos"]["rows"], [[5570]])
        self.assertEqual(
            self.frozen["gt_gt028"]["rows"][-1][:2], ["MG", "Senador José Bento"]
        )
        leitos = self.frozen["unans_leitos"]["rows"]
        self.assertEqual(len(leitos), 5570)
        self.assertEqual(sum(r[1] is None for r in leitos), 2130)

    def test_order_and_coverage(self):
        key = "gt_gt205"
        rows = self.frozen[key]["rows"]
        self.assertEqual(rows, sorted(rows, key=lambda r: (-r[2] / r[1], r[0])))
        with self.assertRaisesRegex(ValueError, key):
            check_snapshot(self.spec, 211824495, {key: rows[::-1]})
        self.assertFalse(
            score(self.cases[key], {"action": "sql", "answer": "ok"}, rows, rows[::-1])[
                "correct"
            ]
        )
        mandatory = 0
        for k, c in self.cases.items():
            if ["2025"] not in c.get("answer_must_mention", []):
                continue
            mandatory += 1
            res = self.frozen[k]["rows"]
            bad = score(c, {"action": "sql", "answer": "2025 B342"}, res, res)
            self.assertFalse(bad["correct"], k)
            good = score(c, {"action": "sql", "answer": "2025 parcial B342"}, res, res)
            self.assertTrue(good["correct"], k)
        self.assertEqual(mandatory, 20)

    def test_district_and_cutoff(self):
        with duckdb.connect(":memory:") as db:
            db.execute("CREATE TABLE internacao(munic_res INTEGER, morte BOOLEAN)")
            db.execute(
                "INSERT INTO internacao VALUES (530010,false),(530020,false),(530030,true),(410690,true)"
            )
            self.assertEqual(
                db.execute(
                    self.cases["trap_municipios_validos"]["gold_sql"]
                ).fetchone(),
                (2,),
            )
            db.execute(
                "CREATE TABLE municipios(co_municipio_6d INTEGER,sg_uf VARCHAR,no_municipio VARCHAR)"
            )
            # Mesmo percentual exibido. A ordenação alfabética sozinha escolheria A.
            db.execute(
                "INSERT INTO municipios SELECT i,'RS',i::VARCHAR FROM range(1,10) t(i)"
            )
            db.execute("INSERT INTO municipios VALUES (10,'RS','A'),(11,'RS','B')")
            db.execute(
                "INSERT INTO internacao SELECT i,true FROM range(1,10) t(i),range(101)"
            )
            db.execute("INSERT INTO internacao SELECT 10,i<682 FROM range(8539) t(i)")
            db.execute("INSERT INTO internacao SELECT 11,i<150 FROM range(1877) t(i)")
            rows = db.execute(self.cases["gt_gt028"]["gold_sql"]).fetchall()
            self.assertEqual(rows[-1], ("RS", "B", 1877, 150, 7.99))

    def test_equivalences(self):
        for k, position, raw, label in [
            ("gt_gt072", 0, "MA", "Maranhão"),
            ("gt_gt120", 0, 1, "1º trimestre"),
            ("gt_gt133", 1, 10, "outubro"),
            ("gt_gt213", 1, "eletiva", "Eletivo"),
        ]:
            c = self.cases[k]
            pred = [row.copy() for row in self.frozen[k]["rows"]]
            original = next(row for row in pred if row[position] == raw)
            for token, expected in [(label, True), ("incompatível", False)]:
                original[position] = token
                result = score(
                    c, {"action": "sql", "answer": "ok"}, self.frozen[k]["rows"], pred
                )
                self.assertEqual(result["correct"], expected, k)

    def test_replay_and_separate_metrics(self):
        rows = {k: v["rows"] for k, v in self.frozen.items() if v["action"] == "sql"}
        results = []
        for k, c in self.cases.items():
            text = " ".join(g[0] for g in c.get("answer_must_mention", []))
            results.append(
                {
                    **{
                        name: c[name]
                        for name in ("id", "question", "category", "difficulty")
                    },
                    "pred_rows": rows.get(k),
                    "action": expected_action(c),
                    "answer": text or "ok",
                    "expect_answerable": k in rows,
                    "elapsed_s": 1,
                    "in_prompt": False,
                }
            )
        replayed = replay(
            {
                "results": results,
                "n_cases": len(results),
                "gold_rows": rows,
                "hashes": {"eval/" + BENCHMARK.name: sha(BENCHMARK)},
            }
        )
        self.assertTrue(all(r["correct"] for r in replayed))
        groups = metrics(replayed)["sql_by_difficulty"]
        self.assertEqual([groups[level]["n"] for level in LEVELS], [71, 106, 84, 46])
