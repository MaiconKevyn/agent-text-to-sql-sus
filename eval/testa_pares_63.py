"""Contrato local dos pares de desenvolvimento. Não requer DuckDB ou API."""

import csv
import json
from collections import Counter
from pathlib import Path
from unittest import TestCase

from eval.auditoria.validar_63 import CLASSES, EXCLUSOES, carregar, contraste
from eval.run_eval import SNAPSHOTS, V31


class ParesSemanticos(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spec, cls.pares = carregar()

    def test_cobertura(self):
        pares = [p for p in self.pares.values() if "classe" in p]
        self.assertEqual(len(self.pares), 400)
        self.assertEqual(len(pares), 372)
        self.assertEqual({p["classe"] for p in pares}, CLASSES)
        self.assertEqual(
            {p["exclusao"] for p in self.pares.values() if "exclusao" in p}, EXCLUSOES
        )
        sqls = {"".join(p["sql_incorreto"].lower().split()).rstrip(";") for p in pares}
        self.assertEqual(len(sqls), len(pares))

    def test_relatorio_por_id(self):
        arquivo = Path(__file__).parent / "auditoria" / "pares_63.csv"
        with arquivo.open(encoding="utf-8", newline="") as f:
            linhas = list(csv.DictReader(f))
        gold = json.loads(SNAPSHOTS[V31].read_text(encoding="utf-8"))["cases"]
        self.assertEqual(len(linhas), len(self.pares))
        for c, r in zip(self.spec["cases"], linhas, strict=True):
            k = c["id"]
            p = self.pares[k]
            self.assertEqual((r["id"], r["nivel"]), (k, c["difficulty"]))
            self.assertEqual(int(r["linhas_gold"]), gold[k]["n_rows"])
            if "exclusao" in p:
                self.assertEqual(r["resultado"], p["exclusao"])
                self.assertFalse(r["classe"] or r["linhas_alterado"])
            else:
                self.assertEqual(r["classe"], p["classe"])
                self.assertGreater(int(r["linhas_alterado"]), 0)
                self.assertEqual(
                    r["resultado"].startswith("linhas "),
                    r["linhas_gold"] != r["linhas_alterado"],
                )
        self.assertEqual(
            Counter(r["resultado"].split()[0] for r in linhas)["valores≠"], 328
        )

    def test_exige_diferenca_de_resultado(self):
        caso = {"decimal_places": 2, "label_aliases": {"Sul": "S"}}
        gold = [("S", 1.001)]
        for resultado in ([], [(None, None)], [(1,)], [("Sul", 1.002)]):
            with self.subTest(resultado=resultado), self.assertRaises(ValueError):
                contraste(caso, gold, resultado)
        self.assertEqual(contraste(caso, gold, [("S", 1.02)]), "valores≠")
        self.assertEqual(contraste(caso, gold, gold * 2), "linhas 1≠2")
