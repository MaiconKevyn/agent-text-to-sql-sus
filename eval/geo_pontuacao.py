"""Pontuação fixa de continuação. Não corrige o SQL nem interpreta a pergunta com outro modelo."""

import json
import re
from datetime import date
from decimal import Decimal

from eval.geo_referencias import CITY, REGION, UF
from eval.scoring import normalize, results_match
from src.db import _referenced_columns

STATES = {
    11: "RO",
    12: "AC",
    13: "AM",
    14: "RR",
    15: "PA",
    16: "AP",
    17: "TO",
    21: "MA",
    22: "PI",
    23: "CE",
    24: "RN",
    25: "PB",
    26: "PE",
    27: "AL",
    28: "SE",
    29: "BA",
    31: "MG",
    32: "ES",
    33: "RJ",
    35: "SP",
    41: "PR",
    42: "SC",
    43: "RS",
    50: "MS",
    51: "MT",
    52: "GO",
    53: "DF",
}
MONTHS = [
    "janeiro",
    "fevereiro",
    "marco",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
]


def locations(db):
    rows = db.run(
        "SELECT CO_MUNICIPIO_6D,CO_MUNICIPIO_7D,NO_MUNICIPIO,SG_UF FROM municipios",
        add_limit=False,
    ).rows
    return {
        str(code): (name, uf) for six, seven, name, uf in rows for code in (six, seven)
    }


def perspective(con, sql):
    if not sql:
        return ""
    data = json.loads(con.execute("select json_serialize_sql(?)", [sql]).fetchone()[0])
    refs = set(_referenced_columns(data))
    return ("R" if "MUNIC_RES" in refs else "") + ("H" if "MUNIC_MOV" in refs else "")


def label(v, kind, cities):
    if kind == UF and str(v).isdigit():
        return STATES.get(int(v), v)
    if kind == CITY and str(v) in cities:
        return cities[str(v)][0]
    if kind in (CITY, REGION) and isinstance(v, str):
        return re.sub(r"\s*(?:[-/]\s*[A-Z]{2}|\([A-Z]{2}\))$", "", v).strip()
    if kind == "mes":
        if isinstance(v, date):
            return v.month
        if isinstance(v, str):
            s = normalize(v)
            if s in MONTHS:
                return MONTHS.index(s) + 1
            m = re.fullmatch(r"(?:2021[-/])?([01]?\d)(?:-01)?", s)
            if m:
                return int(m[1])
    if kind == "ano" and isinstance(v, str) and re.fullmatch(r"\d{4}", v):
        return int(v)
    return v


def comparison(t, gold, rows, cities):
    """Aceita rótulos equivalentes e colunas extras. Nunca separa chave de valor."""
    if not rows:
        return False, "vazio"
    if t.ranking == -1 and len(rows) <= len(gold):
        gold = gold[: len(rows)]
    # Nome + UF identificam regiões de saúde. Cidade sem UF é aceita só se unívoca no resultado.
    if t.dimension == CITY and len({normalize(r[0]) for r in gold}) == len(gold):
        gold = [[r[0], r[-1]] for r in gold]
    kwargs = {"ordered": bool(t.ranking), "decimal_places": 2}
    ok, mode = results_match(gold, rows, **kwargs)
    if ok or not t.dimension:
        return ok, mode
    # Acrescenta a forma canônica sem converter medidas numéricas em rótulos.
    expanded = []
    for row in rows:
        expanded.append(list(row) + [label(v, t.dimension, cities) for v in row])
    ok, _ = results_match(gold, expanded, **kwargs)
    return (True, "rotulo") if ok else (False, mode)


def scalar_mentioned(answer, target):
    """Indicador textual separado. Reconhece números exatos ou com duas casas."""
    for raw in re.findall(r"(?<!\d)\d+(?:[.,]\d+)*(?!\d)", answer):
        variants = {raw.replace(".", "").replace(",", "."), raw.replace(",", "")}
        for value in variants:
            if value.count(".") <= 1 and abs(
                Decimal(value) - Decimal(str(target))
            ) <= Decimal("0.005"):
                return True
    return False


def grade(con, t, side, gold, record, cities):
    sql = record.get("predicted_sql")
    marker = perspective(con, sql)
    rows = record.get("pred_rows")
    answer = (record.get("answer") or "").strip()
    ok, mode = comparison(t, gold, rows, cities)
    sql_ok = record["action"] == "sql" and ok and marker == side
    return {
        "perspective": marker,
        "match": mode,
        "result_ok": int(ok),
        "perspective_ok": int(marker == side),
        "sql_ok": int(sql_ok),
        "text": int(bool(answer)),
        "scalar_mentioned": int(scalar_mentioned(answer, gold[0][-1]))
        if not t.dimension
        else None,
        "correct": int(sql_ok and bool(answer)),
    }
