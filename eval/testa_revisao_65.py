"""Invariantes da triagem, sem credenciais ou inferências."""

import tempfile
import unittest
from collections import Counter
from decimal import Decimal
from pathlib import Path

from eval.coleta_65 import extrair
from eval.resumo_65 import avaliar, juntar, medidas
from eval.resumo_641 import ler
from eval.revisao_65 import LADOS, MODELOS, PUBLICO, desenho, pares, preparar


class Revisao(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.itens = pares()

    def test_congelamento(self):
        with tempfile.TemporaryDirectory() as pasta:
            preparar(Path(pasta))
            for nome in ["plano.csv", "config.json"]:
                self.assertEqual(
                    (Path(pasta) / nome).read_bytes(), (PUBLICO / nome).read_bytes()
                )

    def test_ordem(self):
        plano = desenho(self.itens)
        primeiros = []
        for j in MODELOS:
            ordem = plano[j, "principal"]
            self.assertEqual(len(set(ordem)), 744)
            self.assertEqual(len({k for k, _ in ordem[:372]}), 372)
            refs = {k for k, l in ordem[:372] if l == "referencia"}
            self.assertEqual(len(refs), 186)
            primeiros.append(refs)
            reteste = plano[j, "estabilidade"]
            self.assertTrue(set(reteste[:40]) <= set(ordem[372:]))
            self.assertTrue(set(reteste[40:]) <= set(ordem[:372]))
            classes = Counter(self.itens[k]["classe"] for k, _ in reteste)
            self.assertEqual(list(classes.values()), [10] * 8)
        self.assertFalse(primeiros[0] & primeiros[1])

    def test_acordo_nao_confirma_classe(self):
        r = {"classe": "populacao"}
        for j in MODELOS:
            r[j + "_referencia"] = "correto"
            r[j + "_alterado"] = "numerador"
            r[j + "_plausivel_alterado"] = "sim"
            for lado in LADOS:
                r[j + "_rep_" + lado] = ""
        r.update(avaliar(r))
        self.assertEqual(r["revisar"], "consenso_fora_do_rotulo")
        self.assertEqual(medidas([r])["veredito"], (2, 2, 1.0))
        self.assertEqual(medidas([r])["integral"][0], 0)
        r["helium_alterado"] = "ausente"
        self.assertEqual(medidas([r])["completude"][:2], (1, 2))
        self.assertEqual(medidas([r])["classe"][:2], (0, 0))

    def test_tentativa_extra_bloqueada(self):
        ts = ler(PUBLICO / "pareceres.csv")
        with self.assertRaises(ValueError):
            juntar(self.itens, ts + [dict(ts[0], tentativa="2")])

    def test_custo_inclui_raciocinio_truncado(self):
        r = extrair(
            "helium",
            {
                "response": {
                    "usageMetadata": {
                        "promptTokenCount": 1000,
                        "totalTokenCount": 3000,
                    },
                    "candidates": [{"finishReason": "MAX_TOKENS"}],
                }
            },
        )
        self.assertEqual(Decimal(r["usd"]), Decimal("0.00825"))
