"""Reprodução offline da mudança de rubrica e dos denominadores pareados."""

import tempfile
import unittest
from pathlib import Path

from eval.compara_66 import acordo_comum, comparar, transicoes
from eval.resumo_65 import juntar
from eval.resumo_641 import ler
from eval.revisao_65 import PUBLICO, instrumento, pares, preparar


class Revisao66(unittest.TestCase):
    def test_plano_e_rubrica(self):
        nova, rubrica = instrumento("6.6")
        self.assertNotEqual(rubrica, instrumento("6.5")[1])
        with tempfile.TemporaryDirectory() as pasta:
            preparar(Path(pasta), "6.6")
            self.assertEqual(
                (Path(pasta) / "config.json").read_bytes(),
                (nova / "config.json").read_bytes(),
            )
            self.assertEqual(
                (Path(pasta) / "plano.csv").read_bytes(),
                (PUBLICO / "plano.csv").read_bytes(),
            )

    def test_pareamento(self):
        base = juntar(pares(), ler(PUBLICO / "pareceres.csv"))
        par = list(reversed(base))
        self.assertEqual(len(list(transicoes(base, par))), 372)
        resultados = list(comparar(base, par, n=5))
        self.assertEqual([r["n"] for r in resultados], [372, 734, 734, 347])
        self.assertTrue(
            all(r["ganhos"] == r["perdas"] == r["delta_pp"] == 0 for r in resultados)
        )
        with self.assertRaises(ValueError):
            list(transicoes(base, par[:-1]))

    def test_ausencia_e_multiplos(self):
        a = {
            "helium_referencia": "correto",
            "sonnet_referencia": "ausente",
            "helium_alterado": "tempo",
            "sonnet_alterado": "ranking",
        }
        b = dict(a, sonnet_referencia="correto", sonnet_alterado="multiplos")
        self.assertEqual(
            list(acordo_comum(a, b)),
            [("veredito", True, False), ("detalhado", False, False)],
        )
