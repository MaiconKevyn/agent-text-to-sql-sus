import unittest
from collections import Counter
from unittest.mock import Mock

import duckdb

from eval.selecao_hibrida import (
    DEST,
    MODES,
    OUT,
    QUOTAS,
    csv_index,
    decide,
    features,
    grades,
    inputs,
    key,
    plan,
)


class TestSelecaoHibrida(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, candidates = inputs(OUT)
        risk = csv_index(DEST / "sinais.csv")
        cls.signals = {k: (rule, risk[k]["risk"]) for k, rule, _ in candidates}
        cls.positive = {k for k, _, c in candidates if c is not None}

    def test_sinais_sintaticos(self):
        with duckdb.connect() as con:
            self.assertEqual(features(con, "select 'case / or filter' from t"), "")
            self.assertEqual(features(con, "select x from t where a or b"), "or")
            self.assertEqual(
                features(con, "select sum(x) filter(where y)/count(*) from t"),
                "filter+ratio",
            )
            self.assertEqual(
                features(
                    con,
                    "select sum(case when x then 1 end) over () from (select * from t)",
                ),
                "case+multiple+window",
            )

    def test_parecer_so_no_risco(self):
        for mode in MODES:
            _, calls, _ = plan(mode, self.signals, self.positive)
            expected = set()
            for k, (r, s) in self.signals.items():
                if (
                    (mode == "confirm" and r not in ("incerto", "correto"))
                    or (mode == "uncovered" and r == "incerto")
                    or (mode == "hybrid" and s and r in ("incerto", "correto"))
                    or mode == "all"
                ):
                    expected.add(k)
            self.assertEqual(calls, expected)
            picks = plan(mode, self.signals, self.positive & calls)[0]
            self.assertEqual(picks, plan(mode, self.signals, self.positive)[0])

    def test_violacao_e_falha_na_consulta(self):
        consult = Mock(return_value=False)
        self.assertEqual(decide("hybrid", "populacao", "or", consult), "direct")
        self.assertEqual(decide("uncovered", "correto", "", consult), "other")
        consult.assert_not_called()
        self.assertEqual(decide("hybrid", "incerto", "or", consult), "risk")
        consult.assert_called_once()

    def test_mesmas_cotas_e_controles(self):
        for mode in MODES:
            selected, _, _ = plan(mode, self.signals, self.positive)
            self.assertEqual(
                Counter((k[0], int(k[2])) for k in selected),
                {
                    (g, n): v
                    for g, limits in QUOTAS.items()
                    for n, v in enumerate(limits, 1)
                },
            )
            if mode == "all":
                self.assertEqual(set(selected), self.positive)
            self.assertTrue(all(k in self.signals for k in selected))

    def test_apenas_revisao_neutra(self):
        row = dict(self.rows[0], A=1, A_sql=1, B=0, B_sql=0, C=1, C_sql=1)
        scores = next(
            grades(
                [row], {"rules": {}, "hybrid": {key(row): "risk"}}, "rules", "hybrid"
            )
        )
        self.assertEqual([scores[f] for f in ("A", "B", "C", "C_sql")], [1, 1, 0, 0])
