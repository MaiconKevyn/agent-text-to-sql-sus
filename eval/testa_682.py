import unittest
from unittest.mock import patch

from eval.regras_luna import summarize
from eval.resumo_682 import BASE, desempenho, eventos, parear


class ReplayJev(unittest.TestCase):
    pasta = BASE / "results/etapa_682"

    def test_pareamento_e_abstencao(self):
        rows = parear(self.pasta)
        self.assertEqual(len(rows), 1200)
        self.assertEqual(len({r["id"] for r in rows}), 400)
        for arm, esperado in (
            ("rules", (1, 3, 529)),
            ("decisions", (7, 223, 6)),
            ("jev", (7, 40, 13)),
            ("hybrid_jev", (4, 22, 3)),
        ):
            m = summarize(rows, arm, "correct")
            self.assertEqual((m["tp"], m["fp"], m["uncertain"]), esperado)
            self.assertEqual(m["tp"] + m["fn"], 27)
            self.assertEqual(summarize(rows, arm, "result_ok")["fn"], 23 - m["tp"])

    def test_rejeita_posicao_duplicada(self):
        def duplicar(pasta):
            dados = eventos(pasta)
            if pasta == self.pasta:
                dados[1]["pos"] = dados[0]["pos"]
            return dados

        with (
            patch("eval.resumo_682.eventos", duplicar),
            self.assertRaisesRegex(ValueError, "posição"),
        ):
            parear(self.pasta)

    def test_timeout_nao_custa_zero(self):
        m = desempenho(
            "decisions",
            [
                {"elapsed_s": "2", "status": "timeout", "cost_usd": ""},
                {"elapsed_s": "0.2", "status": "ok", "cost_usd": "0.0001"},
            ],
        )
        self.assertEqual((m["missing_cost"], m["failures"], m["usd_1000"]), (1, 1, 0.1))
        self.assertEqual(m["mean_ms"], 1100)
