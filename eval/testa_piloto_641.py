"""Contrato dos pilotos, sem banco, chaves ou rede."""

import json
import unittest
from collections import Counter

from eval.piloto_641 import (
    CLASSES,
    LADOS,
    MODELOS,
    RUBRICA,
    carregar,
    corpo,
    interpretar,
    mensagem,
    ordem,
)
from eval.resumo_641 import ANTERIOR, acordo, integral, resumir


class Piloto(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pares = carregar()

    def test_isolamento_e_balanceamento(self):
        blocos = []
        for juiz in MODELOS:
            fila = ordem(self.pares, juiz)
            self.assertEqual(len({(p["id"], k) for p, k in fila}), 64)
            self.assertEqual(Counter(k for _, k in fila[:32]), {k: 16 for k in LADOS})
            blocos.append({(p["id"], k) for p, k in fila[:32]})
            rep = ordem(self.pares, juiz, True)
            self.assertEqual(
                Counter(p["classe"] for p, k in rep), {c: 4 for c in CLASSES}
            )
            self.assertTrue(all((p["id"], k) not in blocos[-1] for p, k in rep[:16]))
        self.assertTrue(blocos[0].isdisjoint(blocos[1]))

    def test_mensagem_sem_rotulo_ou_sql_parceiro(self):
        p = self.pares[0]
        msg = mensagem(RUBRICA.read_text(), p, "referencia")
        self.assertIn(p["referencia"], msg)
        self.assertNotIn(p["id"], msg)
        self.assertNotIn(p["alterado"], msg)
        g = corpo("helium", msg)["generationConfig"]
        a = corpo("sonnet", msg)
        self.assertEqual(g["maxOutputTokens"], a["max_tokens"])
        self.assertEqual(
            g["responseJsonSchema"], a["output_config"]["format"]["schema"]
        )

    def test_parecer(self):
        j = {
            "intencao": "Volume",
            "trecho": "count(*)",
            "efeito": "Conta internações",
            "decisao": "correto",
            "plausivel": "nao_aplicavel",
            "justificativa_plausibilidade": "",
        }
        sql = "SELECT count(*) FROM internacao"
        self.assertEqual(interpretar(json.dumps(j), sql), j)
        for campos in [
            {"trecho": "sum(VAL_TOT)"},
            {"efeito": ""},
            {"plausivel": "sim"},
            {"decisao": "tempo"},
            {"decisao": "desconhecido"},
            {"classe": "unidade"},
        ]:
            with self.subTest(campos=campos), self.assertRaises(ValueError):
                interpretar(json.dumps(j | campos), sql)

    def test_plausibilidade_independente(self):
        ref = {j: "correto" for j in MODELOS}
        alt = {
            "referencia_provisoria": "tempo",
            "helium": "tempo",
            "sonnet": "tempo",
            "helium_plausivel": "sim",
            "sonnet_plausivel": "incerto",
        }
        self.assertFalse(integral(ref, alt))
        self.assertTrue(integral(ref, alt | {"sonnet_plausivel": "sim"}))

    def test_reproduz_anterior_sem_imputar_ausente(self):
        anterior = resumir(ANTERIOR)
        self.assertEqual(anterior["integrais"], 25)
        self.assertEqual(anterior["veredito"], (62, 63, 0.9683))
        self.assertEqual(anterior["helium"]["estabilidade"], [31, 31, 32])
        self.assertIsNone(acordo([("x", "x")])[2])
