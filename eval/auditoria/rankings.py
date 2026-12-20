"""Inspeciona o primeiro excluído em rankings com LIMIT externo e sem desempate."""

import re

import duckdb

from eval.auditoria.auditar import inputs
from eval.auditoria.perfil import save
from src.config import settings


def rankings(db):
    rows = []
    for case in inputs()[0]:
        sql = case.get("gold_sql", "")
        order = re.search(
            r'\border\s+by\s+(\w+|count\(\*\)|avg\(i\."dias_perm"\))\s+(asc|desc)\s+limit\s+(\d+)\s*;?\s*$',
            sql,
            re.IGNORECASE,
        )
        if not order:
            continue
        name = order[1].lower()
        n = int(order[3])
        cur = db.execute(sql[: order.start(3)] + str(n + 1))
        fields = [field[0].lower() for field in cur.description]
        data = cur.fetchall()
        if name in fields:
            values = [r[fields.index(name)] for r in data]
        else:
            # As expressões originais antecedem o arredondamento no SELECT.
            assert case["id"] in ("gt_gt090", "temp_ano_completo_menor_volume"), (
                case["id"],
                name,
                fields,
            )
            original = sql[: order.start()].strip().replace("GROUP BY 1", "GROUP BY 2")
            raw = (
                original[:6]
                + " "
                + order[1]
                + " AS medida, "
                + original[6:]
                + f" ORDER BY medida {order[2]} LIMIT {n + 1}"
            )
            values = [r[0] for r in db.execute(raw).fetchall()]
        rows.append(
            {
                "id": case["id"],
                "limite": n,
                "criterio": name,
                "dentro": values[n - 1] if len(values) >= n else None,
                "fora": values[n] if len(values) > n else None,
                "empate_corte": int(len(values) > n and values[n - 1] == values[n]),
                "empates_internos": len(values[:n]) - len(set(values[:n])),
                "faltam": max(0, n - len(values)),
            }
        )
    save("rankings", rows)


if __name__ == "__main__":
    with duckdb.connect(settings.database_path, read_only=True) as db:
        db.execute("SET threads=4")
        rankings(db)
