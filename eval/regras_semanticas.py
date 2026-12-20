"""Verificações locais experimentais. Recebem somente a pergunta e o SQL candidato."""

import json
import re
import unicodedata

from src.db import _referenced_columns


def nodes(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from nodes(v)
    elif isinstance(obj, list):
        for child in obj:
            yield from nodes(child)


def col(expr):
    return expr["column_names"][-1].upper() if expr.get("class") == "COLUMN_REF" else ""


def val(expr):
    if expr.get("class") == "CAST":
        return val(expr["child"])
    if expr.get("class") == "CONSTANT":
        return expr["value"]["value"]
    return None


def positive_deaths(expr):
    if expr.get("type") == "CONJUNCTION_AND":
        return any(positive_deaths(x) for x in expr["children"])
    return col(expr) == "MORTE" or (
        expr.get("type") == "COMPARE_EQUAL"
        and col(expr["left"]) == "MORTE"
        and val(expr["right"]) in ("t", "true", 1)
    )


def checks(q, root):
    """Propriedades necessárias ou indícios de conflito, em ordem de prioridade."""
    tree = list(nodes(root))
    refs = set(_referenced_columns(root))
    tables = {x["table_name"].lower() for x in tree if x.get("type") == "BASE_TABLE"}
    selects = [x for x in tree if x.get("type") == "SELECT_NODE"]
    single = len(selects) == 1
    admissions = bool({"internacao", "internacoes"} & tables)
    if admissions and re.search(
        r"\b(?:menores de|maiores de|idade|idosos?|anos de idade)\b", q
    ):
        yield "populacao", "idade", bool(refs & {"IDADE", "NASC"})
    # Um limite superior de três caracteres exclui seus descendentes no CID completo.
    for code in re.findall(r"\b[a-z]\d\d\s*(?:a|ate|[-–])\s*([a-z]\d\d)\b", q):
        for x in tree:
            if x.get("type") == "COMPARE_BETWEEN" and val(x["upper"]) == code.upper():
                expr = x["input"]
                if "DIAG_PRINC" in set(_referenced_columns(expr)) and (
                    col(expr)
                    or expr.get("function_name") in {"left", "substr", "substring"}
                ):
                    yield "populacao", "intervalo_cid", col(expr) != "DIAG_PRINC"

    if admissions:
        if re.search(r"\b(?:residentes?|residencia|moradores?)\b", q):
            yield "territorio", "residencia", "MUNIC_RES" in refs
        if re.search(
            r"\b(?:municipio|uf|estado) (?:do hospital|do estabelecimento|de atendimento|de internacao)\b",
            q,
        ):
            yield "territorio", "atendimento", "MUNIC_MOV" in refs

        for pattern, field in [
            (r"diarias? de acompanhante", "DIAR_ACOM"),
            (r"servicos? profissionais", "VAL_SP"),
            (r"servicos? hospitalares", "VAL_SH"),
            (r"(?:gasto|valor|custo)s? (?:de|com|em) uti", "VAL_UTI"),
        ]:
            if re.search(pattern, q):
                yield "numerador", field.lower(), field in refs

    if (
        single
        and admissions
        and "MORTE" in refs
        and re.search(
            r"mortalidade|letalidade|(?:taxa|percentual|proporcao) de obitos", q
        )
    ):
        yield (
            "denominador",
            "sobreviventes",
            not positive_deaths(root.get("where_clause", {})),
        )

    if admissions:
        dates = refs & {"DT_SAIDA", "DT_INTER"}
        entry = re.search(r"\b(?:entradas?|admissao|admissoes|admitid[ao]s?)\b", q)
        discharge = re.search(r"\baltas?\b", q)
        if dates and (entry or discharge or re.search(r"\b20\d\d\b", q)):
            if entry:
                yield "tempo", "entrada", "DT_INTER" in dates
            if discharge or not entry:
                yield "tempo", "alta", "DT_SAIDA" in dates

    if (
        single
        and admissions
        and "internacao_procedimento" in tables
        and re.search(r"\b(?:quantas|numero de|total de) (?:internacoes|aihs)\b", q)
    ):
        for x in nodes(root.get("select_list", [])):
            if x.get("function_name") in {"count", "count_star"}:
                yield (
                    "unidade",
                    "aih_procedimento",
                    bool(x.get("distinct") and "N_AIH" in set(_referenced_columns(x))),
                )

    if re.search(r"\bgrupos? (?:da |de )?cid\b", q):
        for s in selects:
            grouped = set(_referenced_columns(s.get("group_expressions", [])))
            if "DS_GRUPO" in grouped:
                yield (
                    "agrupamento",
                    "grupo_cid",
                    "DIAG_PRINC" not in grouped or "categoria" in q,
                )
    if (
        re.search(r"\b(?:qual|que|em qual|em que) ano\b", q)
        and single
        and any(
            x.get("function_name") == "year"
            for x in nodes(root.get("group_expressions", []))
        )
    ):
        yield (
            "agrupamento",
            "projecao_ano",
            any(
                x.get("function_name") in {"year", "date_part", "date_trunc"}
                or col(x) == "ANO"
                for x in nodes(root["select_list"])
            ),
        )
    for token, n in [("quartil", 4), ("quintil", 5), ("decil", 10)]:
        if re.search(r"\b" + token[:-1] + r"(l|s)\b", q):
            for x in tree:
                if x.get("type") == "WINDOW_NTILE":
                    yield "agrupamento", "ntile", val(x["children"][0]) == n

    top = re.search(
        r"\b(?:top\s*|os |as )(\d+)\s*(?:maiores|menores|primeir[oa]s)\b", q
    )
    if (
        single
        and top
        and not re.search(r"cada|por (?:ano|estado|uf|municipio|grupo)|empates", q)
    ):
        for x in root.get("modifiers", []):
            if x.get("type") == "LIMIT_MODIFIER":
                yield "ranking", "limite", val(x["limit"]) == int(top[1])


def verify_sql(con, question, sql):
    q = unicodedata.normalize("NFKD", question.casefold())
    q = " ".join("".join(c for c in q if not unicodedata.combining(c)).split())
    parsed = json.loads(
        con.execute(
            "SELECT json_serialize_sql(?,skip_null:=true,skip_empty:=true)", [sql]
        ).fetchone()[0]
    )
    if parsed.get("error") or len(parsed["statements"]) != 1:
        return "incerto", "parse"
    applied = []
    for label, rule, ok in checks(q, parsed["statements"][0]["node"]):
        applied.append(rule)
        if not ok:
            return label, rule
    return ("correto", "+".join(applied)) if applied else ("incerto", "sem_cobertura")
