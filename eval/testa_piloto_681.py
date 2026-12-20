import unittest
from collections import Counter

import httpx

from eval.piloto_681 import JEV, LABELS, agenda, medir, pedido
from eval.resumo_681 import metricas


class Piloto(unittest.TestCase):
    def test_balanceamento(self):
        plano = list(agenda(list(range(32))))
        self.assertEqual(len(plano), 192)
        self.assertEqual(len({(r, i, l) for r, i, l, _ in plano}), 192)
        self.assertEqual(
            set(Counter((r, l, o[0]) for r, _, l, o in plano).values()), {16}
        )
        ordem = {(r, i, l): o[0] for r, i, l, o in plano}
        for (r, i, l), v in ordem.items():
            if r < 3:
                self.assertNotEqual(v, ordem[r + 1, i, l])

    def test_mesmas_evidencias_sem_rotulo(self):
        item = {
            "pergunta": "Quantas?",
            "sql": "SELECT 1",
            "classe": "oculta",
            "id": "sigiloso",
        }
        a, b = [pedido(p, item, "glossário") for p in ("openai", "typesafe")]
        self.assertEqual(a["input"], b["state"])
        self.assertNotIn("oculta", b["state"])
        self.assertNotIn("sigiloso", b["state"])
        q = b["questions"]["veredito"]
        self.assertEqual(a["questions"][0]["instructions"], q["instructions"])
        self.assertEqual(q["criteria"], LABELS)

    def test_jev_e_falhas_sem_repeticao(self):
        dados = {
            "model": JEV,
            "answers": {"veredito": {"type": "choice", "choice": "tempo"}},
            "usage": {"input_tokens": 1000, "output_tokens": 100},
        }
        for code, data, status, choice, cost in [
            (200, dados, "ok", "tempo", 0.000042),
            (429, {}, "http_429", "incerto", None),
            (200, {"model": JEV}, "invalido", "incerto", None),
        ]:
            with httpx.Client(
                transport=httpx.MockTransport(
                    lambda req, code=code, data=data: httpx.Response(code, json=data)
                )
            ) as client:
                row = medir(client, "typesafe", {"model": JEV}, "teste")
                self.assertEqual(
                    (row["status"], row["choice"], row["cost_usd"]),
                    (status, choice, cost),
                )

    def test_classe_e_incerteza(self):
        base = {
            "id": "teste",
            "round": 1,
            "classe": "tempo",
            "elapsed_s": "0.12",
            "input_tokens": "",
            "output_tokens": "",
            "cost_usd": "",
            "status": "ok",
        }
        for ref, alt, pares, binario in [
            ("correto", "tempo", 1, 2),
            ("correto", "unidade", 0, 2),
            ("incerto", "tempo", 0, 1),
            ("tempo", "incerto", 0, 0),
        ]:
            m = metricas(
                [
                    dict(base, side="referencia", choice=ref),
                    dict(base, side="alterado", choice=alt),
                ]
            )
            self.assertEqual((m["pares"], m["sql_binario"]), (pares, binario))
            self.assertIsNone(m["usd_mil"])
