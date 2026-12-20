"""Conferência local de predicados no plano DuckDB, antes do EXPLAIN."""

import json
import re

import duckdb

from .db import AGG_LIMIT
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


def _expression(con, template):
    return _parse(con, "SELECT " + template)["statements"][0]["node"]["select_list"][0]


def _terms(expr, operator="AND"):
    if expr.get("type") == "CONJUNCTION_" + operator:
        return expr["children"]
    return [expr]


def _functions(expr):
    return {n["function_name"] for n in _nodes(expr) if n.get("class") == "FUNCTION"}


def _denominator_guard(having, measure):
    """HAVING SUM(campo) > 0 só pode acompanhar a mesma soma no denominador."""

    def summed_column(expr):
        if (
            expr.get("function_name") == "sum"
            and not expr.get("filter")
            and not expr.get("distinct")
        ):
            return expr["children"][0].get("column_names")
        return None

    if having["type"] != "COMPARE_GREATERTHAN" or _literal(having["right"]) != 0:
        return False
    column = summed_column(having["left"])
    for expr in _nodes(measure):
        if expr.get("function_name") == "/":
            denominator = expr["children"][1]
            if denominator.get("function_name") == "nullif":
                total, zero = denominator["children"]
                return bool(
                    column and column == summed_column(total) and _literal(zero) == 0
                )
    return False


def _state_total(root, question, groups):
    """Recalcula sobre as AIHs da UF, nunca sobre as médias ou taxas municipais."""
    local = {"MUNIC_MOV", "MUNIC_RES", "CO_MUNICIPIO_6D", "NO_MUNICIPIO", "SG_UF"}
    if re.search(
        r"\b(compare|comparar|respectivamente|evolucao|serie|por ano|por mes|por faixa|por sexo)\b",
        question,
    ):
        return False
    if not groups <= local or len(root["group_sets"]) != 1 or root.get("qualify"):
        return False
    if not any(
        term.get("type") == "COMPARE_EQUAL"
        and _column(term["left"]) == "SG_UF"
        and re.fullmatch("[A-Z]{2}", str(_literal(term["right"])))
        for term in _terms(root.get("where_clause") or {})
    ):
        return False
    for mod in root["modifiers"]:
        if mod["type"] == "ORDER_MODIFIER":
            continue
        # Só descartar o teto de segurança do resultado agrupado.
        if (
            mod["type"] != "LIMIT_MODIFIER"
            or mod["offset"]
            or _literal(mod["limit"]) != AGG_LIMIT
        ):
            return False

    if "percentual" in question:
        metric = "/"
    elif "media" in question:
        metric = "avg"
    elif re.search(r"\bquantas\b", question):
        metric = "count_star"
    else:
        return False
    measures = []
    for item in root["select_list"]:
        if _column(item) in groups:
            continue
        funcs = _functions(item)
        if not funcs.intersection({"sum", "avg", "count", "count_star"}) or any(
            n.get("class") in {"WINDOW", "SUBQUERY"} for n in _nodes(item)
        ):
            return False
        if metric in funcs:
            measures.append(item)
        elif metric != "/" or item.get("function_name") not in {
            "count_star",
            "count",
            "sum",
        }:
            return False
    if len(measures) != 1:
        return False
    # Admitir apenas a proteção contra denominador zero, preservada no SELECT escalar.
    having = root.get("having")
    if having and not _denominator_guard(having, measures[0]):
        return False
    root.update(select_list=measures, group_expressions=[], group_sets=[], modifiers=[])
    return True


def _check_grouping(root, question):
    # A perspectiva esclarece o filtro. Um ranking ou série por local continua legítimo.
    if re.search(
        r"\b(?:por|cada|em cada|segundo) (?:o |a )?(?:municipio|cidade|local|hospital|uf|estado)\b|"
        r"\b(quais|qual o municipio|ranking|liste|distribuicao|separad\w*|"
        r"agrupe|agrupar|municipios|cidades|maior|menor|top)\b",
        question,
    ):
        return False
    if not re.search(
        r"\b(quant[oa]s?|total|percentual|proporcao|media|taxa|medio|razao)\b", question
    ):
        return False
    municipal = {"MUNIC_MOV", "MUNIC_RES", "CO_MUNICIPIO_6D", "NO_MUNICIPIO"}
    groups = set()
    for group in root.get("group_expressions", []):
        pos = _literal(group)
        if isinstance(pos, int) and 1 <= pos <= len(root["select_list"]):
            group = root["select_list"][pos - 1]
        groups.add(_column(group))
    if not groups.intersection(municipal):
        return False
    if _state_total(root, question, groups):
        return True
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


def _prefixes(con, column, letters, operator="~~"):
    # As letras só entram nos literais da árvore. Preservar qualificação e ILIKE.
    expr = _expression(con, " OR ".join(["code LIKE 'X%'"] * len(letters)))
    for child, letter in zip(expr["children"], letters, strict=True):
        child["children"][0] = column
        child["children"][1]["value"]["value"] = letter + "%"
        child["function_name"] = operator
    return expr


def _common_prefixes(con, query, question):
    """Dois prefixos da mesma coorte, com faixa etária comum explicitamente confirmada."""
    match = re.search(
        r"\b(?:diagnostico|cid) principal (?:comecando|iniciad[oa]|iniciando) por "
        r"([a-z]) ou ([a-z]) e idade de (\d+) a (\d+) anos\b",
        question,
    )
    if not match or len(re.findall(r"\bou\b", question)) != 1:
        return False
    if re.search(
        r"\b(exceto|excluir|excluindo|sem diagnostico|sem cid|nao iniciado|nao comecando)\b",
        question,
    ):
        return False
    first, second, low, high = match.groups()
    letters = (first.upper(), second.upper())
    branches = _terms(query["where_clause"], "OR")
    if first == second or len(branches) > 2:
        return False
    common, likes = [], []
    for index, branch in enumerate(branches):
        count = 0
        for term in _terms(branch):
            if (
                term.get("function_name") in ("~~", "!~~")
                and _column(term["children"][0]) == "DIAG_PRINC"
            ):
                likes.append(term)
                count += 1
            elif any(_column(n) == "DIAG_PRINC" for n in _nodes(term)):
                return False  # Disjunção já agrupada ou outro recorte de diagnóstico.
            else:
                # Nunca propagar para a outra alternativa um filtro próprio do primeiro ramo.
                if (
                    len(branches) == 2
                    and index == 0
                    and term.get("left", {}).get("function_name") != "year"
                ):
                    return False
                common.append(term)
        if count == 0 or (len(branches) == 2 and count != 1):
            return False
    column = likes[0]["children"][0]
    if (
        len(likes) > 2
        or likes[0]["function_name"] != "~~"
        or any(
            n["children"][0]["column_names"] != column["column_names"]
            or _literal(n["children"][1]) not in {x + "%" for x in letters}
            for n in likes
        )
    ):
        return False
    if likes[-1]["function_name"] == "!~~" and _literal(
        likes[0]["children"][1]
    ) != _literal(likes[-1]["children"][1]):
        return False
    ages = [
        n
        for n in common
        if n.get("class") == "BETWEEN" and _column(n["input"]) == "IDADE"
    ]
    if len(ages) != 1 or (_literal(ages[0]["lower"]), _literal(ages[0]["upper"])) != (
        int(low),
        int(high),
    ):
        return False
    if ages[0]["input"]["column_names"][:-1] != column["column_names"][:-1]:
        return False
    if len(branches) == 2:
        # Evitar combinar períodos ou condições próprias de cada ramo.
        years = set(re.findall(r"\b(?:19|20)\d\d\b", question))
        if len(years) != 1:
            return False
        for term in common:
            if term is ages[0]:
                continue
            if term.get("class") != "COMPARISON":
                return False
            left = term["left"]
            if (
                left.get("function_name") == "year"
                and _column(left["children"][0]) == "DT_SAIDA"
            ):
                if term["type"] != "COMPARE_EQUAL" or years != {
                    str(_literal(term["right"]))
                }:
                    return False
            elif _column(left) not in {"CAR_INT", "MARCA_UTI", "DIAS_PERM"}:
                return False
    where = _expression(con, "true AND true")
    where["children"] = [*common, _prefixes(con, column, letters)]
    query["where_clause"] = where
    return True


def _calendar(con, root, queries, question):
    if "mesmo dia da entrada" not in question or "dia seguinte" not in question:
        return False
    fields = [_column(n) for n in _nodes(root)]
    if "DIAS_PERM" not in fields or "DT_INTER" in fields:
        return False
    if (
        len(queries) == 1
        and fields.count("DIAS_PERM") == 1
        and "permanencia" not in question
        and re.search(r"\bmesmo dia da entrada ou (?:no )?dia seguinte\b", question)
        and not re.search(
            r"\b(?:nao (?:tiveram |houve )?|sem |exceto |excluindo )alta\b", question
        )
    ):
        for term in _terms(queries[0]["where_clause"]):
            if (
                term["type"] == "COMPARE_LESSTHANOREQUALTO"
                and _column(term["left"]) == "DIAS_PERM"
                and _literal(term["right"]) == 1
                and "DT_SAIDA" in fields
            ):
                prefix = term["left"]["column_names"][:-1]
                replacement = _expression(
                    con, "date_diff('day', DT_INTER, DT_SAIDA) IN (0, 1)"
                )
                for n in _nodes(replacement):
                    if _column(n):
                        n["column_names"] = [*prefix, _column(n)]
                term.clear()
                term.update(replacement)
                return True
    raise ValueError(
        "Compare DT_SAIDA com DT_INTER em dias de calendário, sem substituir por DIAS_PERM."
    )


def _upper_bound(con, nodes, ranges):
    """Uma categoria final 99 não tem sucessora 100 na ordenação textual da CID."""
    changed = False
    for node in nodes:
        if node.get("type") != "CONJUNCTION_AND":
            continue
        for term in node["children"]:
            if (
                term.get("type") != "COMPARE_LESSTHAN"
                or _column(term["left"]) != "DIAG_PRINC"
            ):
                continue
            for start, end in ranges:
                if not end.endswith("99") or _literal(term["right"]) != end[0] + "100":
                    continue
                if not any(
                    lower.get("type") == "COMPARE_GREATERTHANOREQUALTO"
                    and lower["left"].get("column_names")
                    == term["left"]["column_names"]
                    and _literal(lower["right"]) == start
                    for lower in node["children"]
                ):
                    continue
                left = _expression(con, "left(code,3)")
                left["children"][0] = term["left"]
                term.update(left=left, type="COMPARE_LESSTHANOREQUALTO")
                term["right"]["value"]["value"] = end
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
    letters = re.search(
        r"\b(?:comecando|iniciad[oa]s?|iniciando) por ([a-z](?:, [a-z])* ou [a-z])\b",
        question,
    )
    changed = _upper_bound(con, nodes, ranges)
    likes = []
    for node in nodes:
        if node.get("class") == "BETWEEN" and _column(node["input"]) == "DIAG_PRINC":
            bounds = (_literal(node["lower"]), _literal(node["upper"]))
            if bounds in ranges:
                left = _expression(con, "left(code,3)")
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
            expected = re.split(", | ou ", letters[1]) if letters else []
            if set(literal[1:-2]) != {x.upper() for x in expected}:
                raise ValueError(
                    "LIKE não interpreta classes de letras. Use OR entre prefixos ou LEFT e IN."
                )
            expr = _prefixes(con, col, literal[1:-2], node["function_name"])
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
    changed = False
    if geography:
        changed = _check_grouping(root, question)
        if previous_sql:
            # O histórico vem do cliente. Apenas analisamos a árvore, sem executar o SQL.
            previous = _parse(con, previous_sql)
            if set(_confirmed_filters(previous)) - set(_confirmed_filters(root)):
                raise ValueError(
                    "Mantenha os filtros anteriores de território e diagnóstico ao mudar ano ou perspectiva."
                )
    queries = [n for n in _nodes(root) if n.get("where_clause")]
    filters = [n for query in queries for n in _predicates(query["where_clause"])]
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
    changed |= _calendar(con, root, queries, question)
    if len(queries) == 1:
        changed |= _common_prefixes(con, queries[0], question)
        filters = list(_predicates(queries[0]["where_clause"]))
    changed |= _thresholds(question, filters)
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
