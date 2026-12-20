import unittest

from eval.resumo_triagem_nova import grade, totals, usage, uses


def turn(original, policy, reviewed=False, called=False):
    r = {
        "original": original,
        "original_sql": original,
        "hybrid": policy,
        "hybrid_sql": policy,
        "hybrid_pick": "risk" if reviewed else "",
        "hybrid_call": int(called),
        "review": "keep" if reviewed else "",
        "eligible": 1,
        "status": "ok",
        "execution": "",
    }
    for prefix, cost in [("base", 1), ("decision", 2), ("review", 4)]:
        for suffix, value in [
            ("cost_usd", cost),
            ("missing", 0),
            ("input_tokens", 1),
            ("output_tokens", 1),
            ("calls", 1),
            ("s", 3),
        ]:
            r[prefix + "_" + suffix] = value
    return r


class TestResumoTriagemNova(unittest.TestCase):
    def test_nao_finito_nao_passa(self):
        record = {"action": "sql", "answer": "valor", "pred_rows": [[float("nan")]]}
        self.assertEqual(grade(None, {"choice": ""}, [[42.0]], record), (0, 0))

    def test_credito_da_selecao_e_custo(self):
        rows = [
            turn(1, 0, True, True),
            turn(0, 1, True, False),
            turn(0, 0, False, True),
            turn(1, 1),
        ]
        result = totals(rows, "hybrid")
        self.assertEqual((result["gains"], result["losses"], result["net"]), (1, 1, 0))
        self.assertEqual(result["total_usd"], 16)
        self.assertEqual(result["extra_usd"], 12)
        self.assertEqual((result["decisions"], result["reviews"]), (2, 2))
        self.assertEqual(sum(r["cost_usd"] for r in usage(rows, "collection")), 20)
        self.assertEqual(totals(rows, "original")["total_usd"], 4)

    def test_triagem_sem_revisao(self):
        r = turn(0, 0, False, True)
        r.update(status="timeout", decision_missing=1, decision_cost_usd=0)
        result = totals([r], "hybrid")
        self.assertEqual(result["missing"], 1)
        self.assertEqual(result["decision_failed"], 1)
        self.assertFalse(uses(r, "hybrid", "review"))
        self.assertTrue(uses(r, "hybrid", "decision"))
