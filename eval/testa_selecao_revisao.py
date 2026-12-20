import unittest
from collections import Counter

from eval.selecao_revisao import OUT, inputs, key, pools, replay, select, sensitivity


class TestSelecaoRevisao(unittest.TestCase):
    def setUp(self):
        self.rows, self.signals = inputs(OUT)

    def test_cotas_iguais_e_sem_recusa(self):
        fallbacks = {key(r) for r in self.rows if not r["order"]}
        for budget in (4, 124):
            picks = select(pools(self.signals, budget))
            counts = []
            for keys in picks.values():
                self.assertEqual(len(keys), budget)
                self.assertFalse(fallbacks & keys)
                counts.append(Counter((k[0], k[2]) for k in keys))
            self.assertEqual(*counts)

    def test_desempate_independe_da_ordem(self):
        for budget in (4, 124):
            self.assertEqual(
                select(pools(self.signals, budget)),
                select(pools(reversed(self.signals), budget)),
            )

    def test_sem_prioridade_para_aprovados(self):
        picks = select(pools(self.signals, 124))
        local = Counter(rule for k, rule, _ in self.signals if k in picks["rules"])
        self.assertEqual(local, {"populacao": 4, "incerto": 59, "correto": 61})
        self.assertEqual(
            picks["decisions"], {k for k, _, s in self.signals if s is not None}
        )

    def test_mesma_revisao_sem_diagnostico_para_ambos(self):
        original = dict(self.rows[0], A=1, A_sql=1, B=0, B_sql=0, C=1, C_sql=1)
        k = key(original)
        for r, d in [(True, True), (False, True), (True, False), (False, False)]:
            arms = {"rules": {k} if r else set(), "decisions": {k} if d else set()}
            out = next(replay([original], arms))
            for suffix in ("", "_sql"):
                self.assertEqual(out["B" + suffix], int(not r))
                self.assertEqual(out["C" + suffix], int(not d))

    def test_confianca_e_limite_por_rodada(self):
        candidates = [
            (("v32", str(i), "1", "", ""), r, c)
            for i, (r, c) in enumerate(
                [("populacao", None), ("incerto", 0.3), ("correto", 0.7)]
            )
        ]
        picks = select(pools(candidates, 4))
        self.assertEqual(picks["rules"], {candidates[0][0]})
        self.assertEqual(picks["decisions"], {candidates[2][0]})

    def test_desempate_nao_modifica_alertas_fixos(self):
        blocks = list(pools(self.signals, 124))
        vals = list(sensitivity(blocks, self.rows, 40))
        self.assertEqual({r["draws"] for r in vals if r["arm"] == "decisions"}, {1})
        self.assertEqual({r["draws"] for r in vals if r["arm"] == "rules"}, {40})
