"""Conferência local de predicados no plano DuckDB, antes do EXPLAIN."""

import json
import re

import duckdb

from .value_linker import strip_accents


def _nodes(tree):
    if isinstance(tree, list):
        for child in tree:
            yield from _nodes(child)
    elif isinstance(tree, dict):
        yield tree
        for child in tree.values():
            yield from _nodes(child)


def _column(expr):
    if expr.get("class") == "COLUMN_REF":
        return expr["column_names"][-1].upper()
    return ""


def _literal(expr):
    if expr.get("class") == "CONSTANT":
        return expr["value"].get("value")
    return None


def _parse(con, sql):
    tree = json.loads(con.execute("SELECT json_serialize_sql(?)", [sql]).fetchone()[0])
    if tree.get("error"):
        raise ValueError(tree["error_message"])
    return tree


def _check_grouping(root, question):
    # A perspectiva esclarece o filtro. Um ranking ou série por local continua legítimo.
    if re.search(
        r"\b(?:por|cada|em cada|segundo) (?:o |a )?(?:municipio|cidade|local|hospital|uf|estado)\b|"
        r"\b(quais|qual o municipio|ranking|liste|distribuicao|separad\w*|"
        r"agrupe|agrupar|municipios|cidades|maior|menor|top)\b",
        question,
    ):
        return
    if not re.search(
        r"\b(quant[oa]s?|total|percentual|proporcao|media|taxa|medio|razao)\b", question
    ):
        return
    municipal = {"MUNIC_MOV", "MUNIC_RES", "CO_MUNICIPIO_6D", "NO_MUNICIPIO"}
    for group in root.get("group_expressions", []):
        pos = _literal(group)
        if isinstance(pos, int) and 1 <= pos <= len(root["select_list"]):
            group = root["select_list"][pos - 1]
        if _column(group) in municipal:
            raise ValueError(
                "O pedido é escalar. Use o município como filtro e retire a divisão municipal."
            )


def _thresholds(question, nodes):
    # Idade e duração podem ter limites diferentes na mesma pergunta.
    changed = False
    for field, units in (("DIAS_PERM", "dias?"), ("IDADE", "anos?")):
        if field == "DIAS_PERM" and not re.search(
            r"permanencia|duraram|dias? de internacao", question
        ):
            continue
        matches = re.findall(
            r"\b(superior a|maior que|mais de|inferior a|menor que|menos de|pelo menos|"
            rf"no minimo|ate|no maximo) (\d+) {units}\b",
            question,
        )
        if len(matches) != 1:
            continue
        phrase, number = matches[0]
        if re.search(
            r"\b(nao|exceto|sem|exclu\w+|igual ou) (?:ter |ser )?" + phrase + r"\b",
            question,
        ):
            continue
        greater = phrase in (
            "superior a",
            "maior que",
            "mais de",
            "pelo menos",
            "no minimo",
        )
        inclusive = phrase in ("pelo menos", "no minimo", "ate", "no maximo")
        op = "COMPARE_GREATERTHAN" if greater else "COMPARE_LESSTHAN"
        candidates = [
            n
            for n in nodes
            if n.get("type") in (op, op + "OREQUALTO")
            and _column(n["left"]) == field
            and _literal(n["right"]) == int(number)
        ]
        expected = op + ("OREQUALTO" if inclusive else "")
        if len(candidates) == 1 and candidates[0]["type"] != expected:
            candidates[0]["type"] = expected
            changed = True
    return changed


def _diagnoses(con, question, nodes):
    ranges = set(
        re.findall(r"\b([A-Z]\d\d)\s*(?:A|ATE|[-–])\s*([A-Z]\d\d)\b", question.upper())
    )
    if re.search(r"(?:sem|exceto|exclu\w+) (?:as )?subcategorias", question):
        ranges.clear()
    pair = re.search(
        r"\b(?:comecando|iniciad[oa]s?|iniciando) por ([a-z]) ou ([a-z])\b", question
    )
    changed = False
    likes = []
    for node in nodes:
        if node.get("class") == "BETWEEN" and _column(node["input"]) == "DIAG_PRINC":
            bounds = (_literal(node["lower"]), _literal(node["upper"]))
            if bounds in ranges:
                left = _parse(con, "SELECT left(code, 3)")["statements"][0]["node"][
                    "select_list"
                ][0]
                left["children"][0] = node["input"]
                node["input"] = left
                changed = True
        if node.get("type") in {"COMPARE_LESSTHAN", "COMPARE_LESSTHANOREQUALTO"}:
            upper = _literal(node["right"])
            if _column(node["left"]) == "DIAG_PRINC" and any(
                upper == end or (end.endswith("99") and upper == end[0] + "100")
                for _, end in ranges
            ):
                raise ValueError(
                    "Inclua as subcategorias do último CID com LEFT(DIAG_PRINC,3) BETWEEN os limites."
                )
        if (
            node.get("type") == "COMPARE_EQUAL"
            and _column(node["left"]) == "DIAG_PRINC"
        ):
            code = _literal(node["right"])
            if isinstance(code, str) and re.fullmatch(r"[A-Z]\d{2}\.[A-Z0-9]", code):
                node["right"]["value"]["value"] = code.replace(".", "")
                changed = True
            if (
                isinstance(code, str)
                and re.fullmatch(r"[A-Z]\d{2}", code)
                and re.search(
                    rf"\b(?:categoria|prefixo) (?:cid )?{code.lower()}\b", question
                )
            ):
                raise ValueError(
                    "Inclua as subcategorias da categoria com um LIKE de prefixo."
                )
        if node.get("function_name") not in ("~~", "~~*"):
            continue
        col, pattern = node["children"]
        if _column(col) != "DIAG_PRINC":
            continue
        literal = _literal(pattern)
        if isinstance(literal, str) and re.fullmatch(r"\[[A-Z]+\]%", literal):
            if not pair or set(literal[1:-2]) != set("".join(pair.groups()).upper()):
                raise ValueError(
                    "LIKE não interpreta classes de letras. Use OR entre prefixos ou LEFT e IN."
                )
            # Os dois prefixos foram confirmados pelo pedido, sem interpolar texto no SQL.
            expr = _parse(con, "SELECT code LIKE 'A%' OR code LIKE 'B%'")["statements"][
                0
            ]["node"]["select_list"][0]
            for child, letter in zip(expr["children"], pair.groups()):
                child["children"][0] = col
                child["children"][1]["value"]["value"] = letter.upper() + "%"
                child["function_name"] = node["function_name"]
            node.clear()
            node.update(expr)
            changed = True
        elif isinstance(literal, str) and re.fullmatch("[A-Z]%", literal):
            likes.append(node)

    if pair and likes:
        expected = {letter.upper() + "%" for letter in pair.groups()}
        actual = {_literal(n["children"][1]) for n in likes}
        if expected & actual and not expected <= actual:
            raise ValueError(
                "Confira os dois prefixos solicitados no diagnóstico principal."
            )
        if (
            actual == expected
            and len(likes) == 2
            and not any(
                n.get("type") == "CONJUNCTION_OR"
                and all(item in n["children"] for item in likes)
                for n in nodes
            )
        ):
            raise ValueError(
                "Agrupe os dois prefixos com OR entre parênteses e aplique os filtros comuns aos dois."
            )
    return changed


def _confirmed_filters(root):
    """Valores explícitos que uma simples troca de ano ou perspectiva não altera."""
    fields = {
        "MUNIC_MOV",
        "MUNIC_RES",
        "CO_MUNICIPIO_6D",
        "SG_UF",
        "NO_MUNICIPIO",
        "DIAG_PRINC",
    }
    for node in _nodes(root):
        if not node.get("where_clause"):
            continue
        for term in _predicates(node["where_clause"]):
            if term.get("type") == "COMPARE_EQUAL" and _column(term["left"]) in fields:
                value = _literal(term["right"])
                if isinstance(value, (str, int)):
                    yield str(value).upper()


def check_filters(
    sql: str,
    question: str,
    geography: str | None = None,
    previous_sql: str | None = None,
) -> str:
    """Ajusta apenas filtros explícitos. Uma dúvida segue para o reparo normal do agente."""
    if not geography and not re.search(
        r"\b(diag_princ|dias_perm|idade)\b", sql, re.IGNORECASE
    ):
        return sql
    # Parser isolado por chamada. Nunca executa o SQL fornecido nem acessa a base.
    with duckdb.connect(config={"threads": 1}) as con:
        return _adjust(
            con, sql, strip_accents(question.casefold()), geography, previous_sql
        )


def _adjust(con, sql, question, geography, previous_sql):
    tree = _parse(con, sql)
    root = tree["statements"][0]["node"]
    if geography:
        _check_grouping(root, question)
        if previous_sql:
            # O histórico vem do cliente. Apenas analisamos a árvore, sem executar o SQL.
            previous = _parse(con, previous_sql)
            if set(_confirmed_filters(previous)) - set(_confirmed_filters(root)):
                raise ValueError(
                    "Mantenha os filtros anteriores de território e diagnóstico ao mudar ano ou perspectiva."
                )
    # Restringir ajustes a WHERE, preservando projeções, rótulos, HAVING e JOIN.
    predicates = [n for n in _nodes(root) if n.get("where_clause")]
    filters = []
    for query in predicates:
        filters.extend(_predicates(query["where_clause"]))
    if "mesmo dia da entrada" in question and "dia seguinte" in question:
        fields = {_column(n) for n in _nodes(root)}
        if "DIAS_PERM" in fields and "DT_INTER" not in fields:
            raise ValueError(
                "Compare DT_SAIDA com DT_INTER em dias de calendário, sem substituir por DIAS_PERM."
            )
    if re.search(r"\bou\b", question) and any(
        n.get("type") == "CONJUNCTION_OR"
        and any(
            c.get("cast_type", {}).get("id") == "BOOLEAN"
            and _literal(c["child"]) == "f"
            for c in n["children"]
        )
        for n in filters
    ):
        raise ValueError(
            "Uma alternativa virou OR FALSE. Restaure as condições e confira os filtros comuns."
        )
    changed = _thresholds(question, filters)
    changed |= _diagnoses(con, question, filters)
    if not changed:
        return sql
    return con.execute(
        "SELECT json_deserialize_sql(?::JSON)", [json.dumps(tree)]
    ).fetchone()[0]


def _predicates(node):
    yield node
    if node.get("class") == "CONJUNCTION":
        for child in node["children"]:
            yield from _predicates(child)
