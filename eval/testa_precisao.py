"""Confere a precisão de cálculos compostos usando o parser real do DuckDB."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest
import duckdb

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.db import Database


class PrecisionTest(unittest.TestCase):
    def test_intermediate_rounding(self):
        with TemporaryDirectory() as folder:
            path = str(Path(folder) / "test.duckdb")
            duckdb.connect(path).close()
            db = Database(path)
            try:
                expression = "select round(avg(x), 2) + round(avg(y), 2) from (values (0.126,0.126)) t(x,y)"
                with self.assertRaisesRegex(ValueError, "Operandos arredondados"):
                    db.explain(expression, question="Qual a soma das duas médias?")
                db.explain(expression, question="Some as médias já arredondadas a duas casas.")
                db.explain("select round(avg(x) + avg(y), 2) from (values (0.126,0.126)) t(x,y)",
                           question="Qual a soma das duas médias?")
            finally:
                db.close()


if __name__ == "__main__":
    unittest.main()
