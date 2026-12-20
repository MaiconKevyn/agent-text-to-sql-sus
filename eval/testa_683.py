import unittest
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

from eval.pares_683 import BASE, BRACOS, agenda, pares
from eval.resumo_683 import ler, metricas


class Pares683(unittest.TestCase):
    pasta = BASE / "results/etapa_683"

    def test_rotacao(self):
        itens = pares()
        posicoes = defaultdict(list)
        for rodada in range(1, 4):
            plano = list(agenda(itens, rodada))
            self.assertEqual(len({(k, l) for k, l, _ in plano}), 744)
            self.assertEqual(set(Counter((l, o) for _, l, o in plano).values()), {62})
            for k, l, ordem in plano:
                posicoes[k, l].append(ordem[0])
        for primeiros in posicoes.values():
            self.assertCountEqual(primeiros, BRACOS)

    def test_arquivos_publicados(self):
        rows = list(ler(self.pasta))
        self.assertEqual(len(rows), 6696)
        self.assertEqual(sum(r["confirmado"] for r in rows), 283 * 18)
        for v in BRACOS:
            grupo = [r for r in rows if r["provider"] == v]
            m = metricas(grupo)
            escolhas = {(r["id"], r["round"], r["side"]): r["choice"] for r in grupo}
            self.assertEqual(len(escolhas), 2232)
            exatos = sum(
                r["choice"] == r["classe"]
                and escolhas[r["id"], r["round"], "referencia"] == "correto"
                for r in grupo
                if r["side"] == "alterado"
            )
            self.assertEqual(m["pares"], exatos)
            self.assertEqual(
                m["falsos_alertas"],
                sum(
                    r["side"] == "referencia"
                    and r["choice"] not in {"incerto", "correto"}
                    for r in grupo
                ),
            )

    def test_nao_aceita_rodada_truncada(self):
        with TemporaryDirectory() as pasta:
            for nome in ("config.json", "turnos.csv"):
                texto = (self.pasta / nome).read_text()
                if nome == "turnos.csv":
                    texto = texto.splitlines()[0] + "\n"
                (Path(pasta) / nome).write_text(texto)
            with self.assertRaises(ValueError):
                list(ler(Path(pasta)))
