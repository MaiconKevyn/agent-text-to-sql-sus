"""Conflitos de granularidade no SELECT validado. Sem acesso a dados ou modelos."""

import re

import duckdb

from .filters import _column, _literal, _nodes, _parse
from .value_linker import strip_accents

ISSUES = {
    "aih_repetida": (
        "A junção com realizações pode repetir a mesma internação. "
        "Conte N_AIH distintos ou use EXISTS. Para somas por AIH, deduplique "
        "pela chave antes de somar, conservando separada qualquer medida por linha. "
        "IN com chaves distintas não deduplica as linhas externas."
    ),
    "grupo_unico": (
        "O pedido seleciona um único grupo extremo, mas a ordenação mantém "
        "vários grupos. Selecione o primeiro após ordenar pela medida pedida, "
        "preservando as colunas e o desempate."
    ),
    "posicao_truncada": (
        "A posição de comparação é necessária mesmo fora dos primeiros N. "
        "Associe o ranking completo do segundo período, preservando a posição "
        "real de quem saiu dos primeiros N. Use NULL apenas se ausente e "
        "exclua os que permaneceram nos primeiros N."
    ),
}


def _tables(source):
    """Somente as relações que podem multiplicar linhas no mesmo escopo."""
    if not source:
        return
    if source.get("type") == "BASE_TABLE":
        yield source["table_name"].lower()
    elif source.get("type") == "JOIN":
        yield from _tables(source["left"])
        if source["join_type"] not in ("SEMI", "ANTI"):
            yield from _tables(source["right"])


def _multiplied(root, text):
    count = re.search(
        r"\b(?:quantas|total de|numero de|contagem de) (?:internacoes|aihs|altas)\b",
        text,
    )
    per_aih = re.search(
        r"\b(?:por|cada) (?:aih|internacao) (?:unica|distinta|uma vez)\b", text
    )
    if not (count or per_aih):
        return False
    # Uma CTE que apenas projeta a junção ainda tem uma linha por realização.
    repeated = {"internacao_procedimento"}
    for entry in root["cte_map"]["map"]:
        sub = entry["value"]["query"]["node"]
        if (
            sub["type"] == "SELECT_NODE"
            and not sub["group_expressions"]
            and not sub.get("qualify")
            and not sub["modifiers"]
            and repeated.intersection(_tables(sub["from_table"]))
            and any(_column(c) == "N_AIH" for c in sub["select_list"])
        ):
            repeated.add(entry["key"].lower())
    for query in _nodes(root):
        if query.get("type") != "SELECT_NODE" or not repeated.intersection(
            _tables(query["from_table"])
        ):
            continue
        for item in query["select_list"]:
            fn = item.get("function_name")
            if (
                count
                and fn in ("count", "count_star")
                and not item["distinct"]
                and not item.get("filter")
                and (not item["children"] or _column(item["children"][0]) == "N_AIH")
                and not re.search(r"\b(?:linhas|realizacoes|ocorrencias)\b", text)
            ):
                return True
            if (
                not per_aih
                or fn != "sum"
                or not any(_column(n) == "VAL_TOT" for n in _nodes(item["children"]))
            ):
                continue
            # DISTINCT no valor ou IN na chave não deduplicam por internação.
            if item["distinct"] or any(
                n.get("class") == "SUBQUERY"
                and n.get("subquery_type") == "ANY"
                and _column(n.get("child") or {}) == "N_AIH"
                for n in _nodes(item.get("filter"))
            ):
                return True
            if not item.get("filter") and not re.search(
                r"\b(?:linhas?|realizacoes|ocorrencias)\b", text
            ):
                return True
    return False


def _single_group(root, text):
    # Um extremo precisa pertencer à pergunta principal e ser compatível
    # com a ordenação. "Maior que zero" e rótulos de faixa não são rankings.
    question = re.split(r"[?.!;]", text, maxsplit=1)[0]
    match = re.search(
        r"\bqual\b.*?\b(?:o|a) (maior|menor|mais frequente)\b"
        r"(?!\s*(?:que\b|do que\b|de\b|[0-9(]))",
        question,
    )
    if not match or re.search(
        r"\b(?:empates?|empatad\w*|todos|todas|cada|respectiv\w*|por ano|por mes)\b",
        text,
    ):
        return False
    modifiers = {m["type"]: m for m in root["modifiers"]}
    order = modifiers.get("ORDER_MODIFIER", {}).get("orders")
    if not order or root.get("qualify"):
        return False
    direction = "ASCENDING" if match[1] == "menor" else "DESCENDING"
    if order[0]["type"] != direction:
        return False
    return any(n.get("group_expressions") for n in _nodes(root)) and not any(
        n.get("class") == "WINDOW" or n.get("type") == "LIMIT_MODIFIER"
        for n in _nodes(root)
    )


def _truncated_rank(root, text):
    if not (
        re.search(r"\bposic(?:ao|oes)\b", text)
        and re.search(r"\b(?:sairam|saiu|deix\w*|fora|perderam)\b", text)
        and re.search(r"\b(?:top|primeir\w*|ranking|mais frequentes)\b", text)
    ):
        return False
    join = root["from_table"] or {}
    if join.get("join_type") != "LEFT":
        return False
    right = join["right"]
    ctes = {
        e["key"].lower(): e["value"]["query"]["node"] for e in root["cte_map"]["map"]
    }
    candidate = ctes.get(right.get("table_name", "").lower())
    alias = (right.get("alias") or right.get("table_name", "")).lower()
    if not alias:
        return False
    ranks = {
        n["alias"].upper()
        for n in _nodes(root)
        if n.get("class") == "WINDOW"
        and n.get("function_name") in ("row_number", "rank", "dense_rank")
        and n.get("alias")
    }
    if not ranks:
        return False
    projected = ranks.copy()
    if candidate:
        projected.update(
            c["alias"].upper()
            for c in candidate.get("select_list", [])
            if _column(c) in ranks and c.get("alias")
        )

    def rank_column(col):
        names = col.get("column_names", [])
        return (
            len(names) == 2 and names[0].lower() == alias and _column(col) in projected
        )

    if not any(rank_column(n) for n in _nodes(root["select_list"])):
        return False
    # A restrição na origem do lado direito elimina a posição. Uma condição
    # no WHERE externo que seleciona posições acima do corte é legítima.
    for expr in (
        (candidate or {}).get("where_clause"),
        join.get("condition"),
        root["select_list"],
    ):
        for n in _nodes(expr):
            if n.get("type") not in ("COMPARE_LESSTHANOREQUALTO", "COMPARE_LESSTHAN"):
                continue
            if isinstance(_literal(n["right"]), int) and (
                rank_column(n["left"])
                or (
                    candidate
                    and expr is candidate.get("where_clause")
                    and _column(n["left"]) in ranks
                )
            ):
                return True
    return False


def detect(question: str, sql: str) -> str | None:
    text = " ".join(strip_accents(question.casefold()).split())
    if not re.search(r"\b(?:internacao_procedimento|group|over)\b", sql, re.IGNORECASE):
        return None
    with duckdb.connect(config={"threads": 1}) as con:
        root = _parse(con, sql)["statements"][0]["node"]
    if root["type"] != "SELECT_NODE":
        return None
    if _multiplied(root, text):
        return "aih_repetida"
    if _single_group(root, text):
        return "grupo_unico"
    if _truncated_rank(root, text):
        return "posicao_truncada"
    return None
