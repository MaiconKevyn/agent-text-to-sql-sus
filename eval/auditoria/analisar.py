"""Cruza as evidências da execução com o gabarito e a revisão manual desta versão."""

import csv
import re
from itertools import combinations

from eval.auditoria.auditar import inputs
from eval.auditoria.perfil import OUT, save
from eval.scoring import normalize, results_match
from src.db import enforce_limit


def read(name):
    with (OUT / f"{name}.csv").open() as f:
        return list(csv.DictReader(f))


def coverage(rows):
    result = []
    for col in read("colunas"):
        t, k = col["tabela"], col["campo"]
        scope = [r for r in rows if t in r["tabelas"].split("|")]
        named = [r["id"] for r in scope if k.upper() in r["referencias"].split("|")]
        result.append(
            {
                "tabela": t,
                "campo": k,
                "casos_tabela": len(scope),
                "casos_com_nome": len(named),
                "ids": "|".join(named),
            }
        )
    save("cobertura", result)


# A decisão é semântica. Igualdade de resultados sozinha não define duplicidade.
REVIEW = {
    "agg_valor_total": ("duplicidade", "Mesmo gasto total em toda a base."),
    "agg_media_permanencia": (
        "duplicidade",
        "Mesma média de DIAS_PERM na precisão avaliada.",
    ),
    "demo_idade_media_por_sexo": (
        "duplicidade",
        "Mesma média por sexo na precisão avaliada.",
    ),
    "geo_top10_municipios": (
        "duplicidade",
        "Mesmo top 10 de residência com cadastro. Permutação das colunas.",
    ),
    "uti_total": ("duplicidade", "Mesmo total com MARCA_UTI > 0."),
    "temp_serie_anual": (
        "contrato",
        "Mesmo total anual. Só o primeiro exige ordem e ressalva sobre 2025.",
    ),
    "cid_por_capitulo": (
        "contrato",
        "Mesmos totais por capítulo. Só o segundo exige ranking.",
    ),
    "geo_por_uf": ("contrato", "Mesmo SQL com DF. Só o segundo pontua ordem."),
    "trap_cnes_distintos": (
        "coincidência",
        "Todos os 7.071 CNES do cadastro têm internação.",
    ),
    "gt_gt006": (
        "coincidência",
        "5.570 municípios com indicadores e 5.570 com coordenadas. Critérios diferentes.",
    ),
    "gt_gt011": (
        "coincidência",
        "22.168 internações com vínculo e com ocupação. Campos diferentes.",
    ),
}
RELATED = {
    (
        "cid_pneumonia_categoria",
        "cid_categoria_j18_completa",
    ): "Código específico e categoria.",
    ("cid_infarto_2023", "gt_gt144"): "Períodos diferentes.",
    ("gt_gt116", "gt_gt127"): "Crescimento e queda.",
    (
        "c24_procedimentos",
        "c32_repetido",
    ): "Múltiplas linhas da AIH, períodos e idades diferentes.",
    ("gt_gt040", "gt_gt189"): "Médias simples de indicadores municipais diferentes.",
    ("gt_gt072", "gt_gt075"): "Internações e mortes por UF.",
    ("dq_gestacao_risco", "gt_gt194"): "Mesma limitação de GESTRISCO em total e série.",
}


def template(sql):
    clean = re.sub(r"'[^']*'|\b\d+\b", "?", normalize(sql).replace('"', ""))
    return re.sub(r" as \w+", "", clean)


def pairs(cases, gold):
    out = []
    features = {}
    for c in cases:
        text = normalize(c["question"])
        sql = " ".join(c.get("gold_sql", "").lower().split())
        features[c["id"]] = (text, set(re.findall("[a-z]+", text)), sql, template(sql))
    for a, b in combinations(cases, 2):
        i, j = a["id"], b["id"]
        ta, wa, sa, pa = features[i]
        tb, wb, sb, pb = features[j]
        overlap = len(wa & wb) / len(wa | wb)
        x, y = gold.get(i), gold.get(j)
        places = 2 if a.get("decimal_places") == b.get("decimal_places") == 2 else None
        equal = bool(
            x
            and y
            and len(x) == len(y)
            and len(x[0]) == len(y[0])
            and results_match(x, y, False, decimal_places=places)[0]
        )
        if equal:
            if i in REVIEW:
                kind, reason = REVIEW[i]
            else:
                assert x == y == [[0]]
                kind, reason = "coincidência", "Zero em medidas ou recortes distintos."
        elif (i, j) in RELATED:
            kind, reason = "relacionados", RELATED[i, j]
        elif sa and pa == pb:
            kind, reason = (
                "molde SQL",
                "Estrutura próxima após remover literais e aliases. Preservar a diferença de filtro ou limite.",
            )
        elif overlap >= 0.70 or ta == tb:
            kind, reason = (
                "texto próximo",
                "Vocabulário compartilhado com diferença de medida, população ou agrupamento.",
            )
        else:
            continue
        out.append(
            {
                "id_a": i,
                "id_b": j,
                "classe": kind,
                "motivo": reason,
                "texto_igual": int(ta == tb),
                "sql_igual": int(bool(sa and sa == sb)),
                "molde_igual": int(bool(sa and pa == pb)),
                "resultado_igual": int(equal),
                "jaccard": round(overlap, 3),
                "nivel_a": a.get("difficulty", ""),
                "nivel_b": b.get("difficulty", ""),
            }
        )
    save("pares", out)
    return out


def review(cases, gold, rows, matches):
    notes = {r["id"]: r for r in read("revisao")}
    assert len(notes) == len(read("revisao")) and notes.keys() <= {
        c["id"] for c in cases
    }
    out = []
    for c, r in zip(cases, rows, strict=True):
        k = c["id"]
        assert r["id"] == k and r["enunciado"] == c["question"]
        note = notes.get(k, {})
        assert k in gold or note.get("tema") == "ação"
        related = [p for p in matches if k in (p["id_a"], p["id_b"])]
        fields = r["campos_saida"].split("|")
        years = [
            idx
            for idx, name in enumerate(fields)
            if name.lower() == "ano" or "year" in name.lower()
        ]
        partial = any(row[idx] == 2025 for row in gold.get(k, []) for idx in years)
        cap = enforce_limit(c["gold_sql"])[1] if k in gold else None
        flags = []
        if partial and not c.get("answer_must_mention"):
            flags.append("2025 sem ressalva obrigatória")
        if cap and cap < len(gold[k]):
            flags.append("limite do agente")
        if not r["nivel"]:
            flags.append("sem nível")
        if r["no_prompt"] == "1":
            flags.append("literal no prompt")
        if r["ordem"] == "1" and r["linhas"] == "1":
            flags.append("ordem inócua")
        for kind in ["duplicidade", "contrato", "coincidência"]:
            if any(p["classe"] == kind for p in related):
                flags.append(kind)
        out.append(
            {
                "id": k,
                "acao": r["acao"],
                "execucao": r["comparacao"] or "não se aplica",
                "alertas": "|".join(flags),
                "tema": note.get("tema", ""),
                "observacao": note.get("observacao", ""),
                "pares": "|".join(
                    p["id_b"] if p["id_a"] == k else p["id_a"] for p in related
                ),
            }
        )
    save("triagem", out)


if __name__ == "__main__":
    cases, gold = inputs()
    rows = read("casos")
    coverage(rows)
    review(cases, gold, rows, pairs(cases, gold))
