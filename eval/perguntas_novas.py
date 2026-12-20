"""Painel sintético prospectivo para comparar seletores. Não é o controle de H1."""

import math
from pathlib import Path

import yaml

from eval.geo_referencias import CHOICES
from eval.scoring import normalize, results_match, validate_cases
from src.db import Database

BASE = Path(__file__).parent
# População em linguagem natural, filtro e formulação de conferência.
COHORTS = [
    (
        "com diagnóstico principal começando por I ou J e idade de 35 a 74 anos",
        "(DIAG_PRINC LIKE 'I%' OR DIAG_PRINC LIKE 'J%') AND IDADE BETWEEN 35 AND 74",
        "left(DIAG_PRINC,1) IN ('I','J') AND IDADE>=35 AND IDADE<75",
    ),
    (
        "de mulheres de 25 a 69 anos, excluindo o capítulo O do diagnóstico principal",
        "SEXO=3 AND IDADE BETWEEN 25 AND 69 AND DIAG_PRINC NOT LIKE 'O%'",
        "SEXO IN (2,3) AND IDADE>=25 AND IDADE<70 AND left(DIAG_PRINC,1)<>'O'",
    ),
    (
        "de homens de 18 a 54 anos ou de qualquer pessoa com 80 anos ou mais",
        "(SEXO=1 AND IDADE BETWEEN 18 AND 54) OR IDADE>=80",
        "CASE WHEN IDADE>79 THEN true ELSE SEXO=1 AND IDADE>=18 AND IDADE<55 END",
    ),
    (
        "em leitos clínicos ou cirúrgicos, restritas a pacientes com 40 anos ou mais",
        "ESPEC IN (1,3) AND IDADE>=40",
        "(ESPEC=1 OR ESPEC=3) AND IDADE>39",
    ),
    (
        "com CID principal no intervalo de K00 a K93 ou de N00 a N99, incluindo subcategorias",
        "left(DIAG_PRINC,3) BETWEEN 'K00' AND 'K93' OR left(DIAG_PRINC,3) BETWEEN 'N00' AND 'N99'",
        "(DIAG_PRINC>='K00' AND DIAG_PRINC<'K94') OR (DIAG_PRINC>='N00' AND DIAG_PRINC<'NA')",
    ),
    (
        "de pessoas com menos de 15 anos ou de 65 a 84 anos, em ambos os casos sem diagnóstico principal iniciado por Z",
        "(IDADE<15 OR IDADE BETWEEN 65 AND 84) AND DIAG_PRINC NOT LIKE 'Z%'",
        "left(DIAG_PRINC,1)<>'Z' AND (IDADE<=14 OR (IDADE>=65 AND IDADE<85))",
    ),
]
# Em cada família calculamos uma medida entre dois subgrupos ou sobre o conjunto inteiro.
TASKS = [
    (
        "Quantas tiveram UTI ou óbito, mas não os dois?",
        "n",
        "(MARCA_UTI>0)<>MORTE",
        "CASE WHEN MORTE THEN MARCA_UTI=0 ELSE MARCA_UTI>=1 END",
    ),
    (
        "Quantas eram eletivas e tiveram alta no mesmo dia da entrada ou no dia seguinte?",
        "n",
        "CAR_INT=1 AND datediff('day',DT_INTER,DT_SAIDA) IN (0,1)",
        "CAR_INT=1 AND DT_SAIDA BETWEEN DT_INTER AND DT_INTER+1",
    ),
    (
        "Qual o percentual de óbitos entre as urgências que não utilizaram UTI?",
        "rate",
        "MORTE",
        "MORTE=true",
        "CAR_INT=2 AND MARCA_UTI=0",
        "MARCA_UTI<1 AND CAR_INT IN (2)",
    ),
    (
        "Que percentual das diárias de acompanhante foi atribuído a internações com pelo menos sete dias de permanência?",
        "share",
        "DIAS_PERM>=7",
        "DIAS_PERM>6",
        "DIAR_ACOM",
    ),
    (
        "Qual foi a média de dias de permanência entre as internações sem óbito com ao menos uma diária de acompanhante?",
        "mean",
        "NOT MORTE AND DIAR_ACOM>0",
        "MORTE=false AND DIAR_ACOM>=1",
        "DIAS_PERM",
    ),
    (
        "Quantas internações de alta complexidade não usaram UTI apesar de permanência acima de dez dias?",
        "n",
        "COMPLEX=3 AND MARCA_UTI=0 AND DIAS_PERM>10",
        "DIAS_PERM>=11 AND MARCA_UTI<1 AND COMPLEX IN (3)",
    ),
    (
        "Qual foi a diferença em dias entre a permanência média das urgências e a das eletivas, nessa ordem?",
        "diff",
        "CAR_INT=2",
        "CAR_INT IN (2)",
        "CAR_INT=1",
        "CAR_INT IN (1)",
    ),
    (
        "Qual o percentual do total que entrou em um mês diferente do mês da alta, considerando mês e ano?",
        "rate",
        "date_trunc('month',DT_INTER)<>date_trunc('month',DT_SAIDA)",
        "datediff('month',DT_INTER,DT_SAIDA)<>0",
    ),
    (
        "Quantos óbitos ocorreram em AIHs com permanência de zero a dois dias e sem diárias de acompanhante?",
        "n",
        "MORTE AND DIAS_PERM<=2 AND DIAR_ACOM=0",
        "DIAS_PERM<3 AND MORTE=true AND DIAR_ACOM<1",
    ),
    (
        "Que percentual de todos os dias de permanência veio de internações de alta complexidade que usaram UTI?",
        "share",
        "COMPLEX=3 AND MARCA_UTI>0",
        "MARCA_UTI>=1 AND COMPLEX IN (3)",
        "DIAS_PERM",
    ),
    (
        "Qual o percentual com permanência acima de duas semanas entre as internações que utilizaram UTI?",
        "rate",
        "DIAS_PERM>14",
        "DIAS_PERM>=15",
        "MARCA_UTI>0",
        "MARCA_UTI>=1",
    ),
    (
        "Em quantas a entrada foi no sábado ou domingo e a alta ocorreu de segunda a sexta?",
        "n",
        "isodow(DT_INTER)>=6 AND isodow(DT_SAIDA)<=5",
        "dayofweek(DT_INTER) IN (0,6) AND dayofweek(DT_SAIDA) BETWEEN 1 AND 5",
    ),
    (
        "Qual a média de diárias de acompanhante nas urgências com permanência de pelo menos quatro dias, incluindo as com zero diária?",
        "mean",
        "CAR_INT=2 AND DIAS_PERM>=4",
        "DIAS_PERM>3 AND CAR_INT IN (2)",
        "DIAR_ACOM",
    ),
    (
        "Qual o percentual de urgências entre as AIHs com valor de UTI positivo, independentemente do marcador de uso?",
        "rate",
        "CAR_INT=2",
        "CAR_INT IN (2)",
        "VAL_UTI>0",
        "NOT (VAL_UTI<=0)",
    ),
    (
        "Em quantas o registro de uso de UTI diverge da existência de valor positivo de UTI, em qualquer sentido?",
        "n",
        "(MARCA_UTI>0)<>(VAL_UTI>0)",
        "(MARCA_UTI=0 AND VAL_UTI>0) OR (MARCA_UTI>=1 AND VAL_UTI<=0)",
    ),
    (
        "Qual a diferença em dias entre a permanência média com óbito e a sem óbito, nessa ordem?",
        "diff",
        "MORTE",
        "MORTE=true",
        "NOT MORTE",
        "MORTE=false",
    ),
    (
        "Qual o percentual de internações sem diárias de acompanhante entre as que duraram pelo menos cinco dias e não usaram UTI?",
        "rate",
        "DIAR_ACOM=0",
        "DIAR_ACOM<1",
        "DIAS_PERM>=5 AND MARCA_UTI=0",
        "MARCA_UTI<1 AND DIAS_PERM>4",
    ),
    (
        "Quantas tiveram diagnóstico principal iniciado por I, J ou K e, para qualquer dessas letras, caráter de urgência com óbito ou uso de UTI?",
        "n",
        "left(DIAG_PRINC,1) IN ('I','J','K') AND CAR_INT=2 AND (MORTE OR MARCA_UTI>0)",
        "CAR_INT=2 AND NOT (NOT MORTE AND MARCA_UTI=0) AND regexp_matches(DIAG_PRINC,'^[IJK]')",
    ),
    (
        "Qual a média de idade em anos completos entre as internações com UTI que não terminaram em óbito?",
        "mean",
        "MARCA_UTI>0 AND NOT MORTE",
        "MORTE=false AND MARCA_UTI>=1",
        "IDADE",
    ),
    (
        "Que percentual dos dias de permanência corresponde às internações que entraram antes do ano da alta?",
        "share",
        "year(DT_INTER)<year(DT_SAIDA)",
        "DT_INTER<date_trunc('year',DT_SAIDA)",
        "DIAS_PERM",
    ),
    (
        "Quantas foram de urgência e tiveram permanência de pelo menos oito dias ou, ainda sendo urgências, terminaram em óbito?",
        "n",
        "CAR_INT=2 AND (DIAS_PERM>=8 OR MORTE)",
        "(DIAS_PERM>7 AND CAR_INT=2) OR (MORTE AND CAR_INT=2)",
    ),
    (
        "Qual o percentual com uso de UTI entre as internações de urgência com pelo menos uma diária de acompanhante?",
        "rate",
        "MARCA_UTI>0",
        "MARCA_UTI>=1",
        "CAR_INT=2 AND DIAR_ACOM>0",
        "DIAR_ACOM>=1 AND CAR_INT IN (2)",
    ),
    (
        "Qual a média de dias de permanência nas internações com entrada no ano da alta e diagnóstico principal não iniciado por S?",
        "mean",
        "year(DT_INTER)=year(DT_SAIDA) AND DIAG_PRINC NOT LIKE 'S%'",
        "datediff('year',DT_INTER,DT_SAIDA)=0 AND left(DIAG_PRINC,1)<>'S'",
        "DIAS_PERM",
    ),
    (
        "Qual o percentual de todos os dias de permanência associado a óbitos sem uso de UTI?",
        "share",
        "MORTE AND MARCA_UTI=0",
        "MARCA_UTI<1 AND MORTE=true",
        "DIAS_PERM",
    ),
    (
        "Quantas tiveram permanência zero ou superior a 20 dias, excluindo as eletivas dos dois grupos?",
        "n",
        "(DIAS_PERM=0 OR DIAS_PERM>20) AND CAR_INT<>1",
        "CAR_INT NOT IN (1) AND DIAS_PERM NOT BETWEEN 1 AND 20",
    ),
    (
        "Qual a diferença em dias entre a permanência média com e sem UTI, nessa ordem?",
        "diff",
        "MARCA_UTI>0",
        "MARCA_UTI>=1",
        "MARCA_UTI=0",
        "MARCA_UTI<1",
    ),
    (
        "Que percentual das internações com permanência de um a três dias teve ao menos uma diária de acompanhante?",
        "rate",
        "DIAR_ACOM>0",
        "DIAR_ACOM>=1",
        "DIAS_PERM BETWEEN 1 AND 3",
        "DIAS_PERM>=1 AND DIAS_PERM<4",
    ),
    (
        "Quantas tiveram alta no fim de semana após entrada de segunda a sexta, sem óbito?",
        "n",
        "isodow(DT_SAIDA)>=6 AND isodow(DT_INTER)<6 AND NOT MORTE",
        "MORTE=false AND dayofweek(DT_INTER) BETWEEN 1 AND 5 AND dayofweek(DT_SAIDA) IN (6,0)",
    ),
    (
        "Qual o percentual das diárias de acompanhante vinculado a internações de urgência que não usaram UTI?",
        "share",
        "CAR_INT=2 AND MARCA_UTI=0",
        "MARCA_UTI<1 AND CAR_INT IN (2)",
        "DIAR_ACOM",
    ),
    (
        "Qual o percentual de óbitos entre as internações que entraram e saíram no mesmo mês do mesmo ano?",
        "rate",
        "MORTE",
        "MORTE=true",
        "datediff('month',DT_INTER,DT_SAIDA)=0",
        "date_trunc('month',DT_INTER)=date_trunc('month',DT_SAIDA)",
    ),
]
STATES = [
    ("na Bahia", "BA", 29),
    ("em Goiás", "GO", 52),
    ("em Pernambuco", "PE", 26),
    ("no Paraná", "PR", 41),
    ("em Minas Gerais", "MG", 31),
    ("no Ceará", "CE", 23),
]


def formulas(task):
    _, kind, x, y, *args = task
    if kind == "n":
        return f"count(*) FILTER (WHERE {x})", f"sum(CASE WHEN {y} THEN 1 ELSE 0 END)"
    if kind == "mean":
        return (
            f"avg({args[0]}) FILTER (WHERE {x})",
            f"sum(IF({y},{args[0]},0))/sum(({y})::int)",
        )
    if kind == "diff":
        a, b = args
        return (
            f"avg(DIAS_PERM) FILTER (WHERE {x})-avg(DIAS_PERM) FILTER (WHERE {a})",
            f"sum(IF({y},DIAS_PERM,0))/sum(({y})::int)-sum(IF({b},DIAS_PERM,0))/sum(({b})::int)",
        )
    if kind == "share":
        return (
            f"100.0*sum({args[0]}) FILTER (WHERE {x})/sum({args[0]})",
            f"100*sum(IF({y},{args[0]},0))/sum({args[0]})",
        )
    a, b = args or ("true", "true")
    return (
        f"100.0*count(*) FILTER (WHERE ({x}) AND ({a}))/count(*) FILTER (WHERE {a})",
        f"100*sum(IF({b},({y})::int,0))/sum(({b})::int)",
    )


def cases():
    for i, task in enumerate(TASKS):
        geo = i >= 20
        for j, (label, p, q) in enumerate(COHORTS):
            year = 2016 + (i + 3 * j) % 9
            family = f"f{i + 1:02}"
            choice = ""
            place = ""
            table = "internacao i"
            alt_table = table
            if geo:
                state, uf, num = STATES[(i + j) % 6]
                choice = "H" if (i // 2 + j) % 2 else "R"
                place = f" {state}"
                col = "i.MUNIC_RES"
                alt_col = col
                if choice == "H":
                    col = "h.MUNIC_MOV"
                    table += " JOIN hospital h ON h.CNES=i.CNES"
                    alt_col = "(SELECT MUNIC_MOV FROM hospital z WHERE z.CNES=i.CNES)"
                table += f" JOIN municipios m ON m.CO_MUNICIPIO_6D={col}"
                p = f"({p}) AND m.SG_UF='{uf}'"
                q = f"({q}) AND {alt_col} BETWEEN {num}0000 AND {num}9999"
            question = f"Entre as altas{place} em {year}, analise apenas as internações {label}. {task[0]}"
            a, b = formulas(task)
            case = {
                "id": f"{family}_{j + 1}",
                "category": family,
                "question": question,
                "choice": choice,
                "reply": CHOICES.get(choice, ""),
                "gold_sql": f"SELECT {a} AS medida FROM {table} WHERE DT_SAIDA >= DATE '{year}-01-01' AND DT_SAIDA < DATE '{year + 1}-01-01' AND ({p})",
                "check_sql": f"SELECT {b} AS medida FROM {alt_table} WHERE year(DT_SAIDA)={year} AND ({q})",
            }
            if task[1] != "n":
                case.update(decimal_places=2)
                case["question"] += " Informe o resultado com duas casas decimais."
            yield case


def history():
    def texts(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k in {"question", "pergunta", "prompt"} and isinstance(v, str):
                    yield normalize(v)
                else:
                    yield from texts(v)
        elif isinstance(x, list):
            for v in x:
                yield from texts(v)

    return {
        q
        for file in BASE.glob("*.yaml")
        for q in texts(yaml.safe_load(file.read_text()))
    }


def validate():
    panel = list(cases())
    validate_cases(panel)
    prior = history()
    questions = {normalize(c["question"]) for c in panel}
    if len(questions) != 180 or questions & prior:
        raise ValueError("Sobreposição de perguntas")
    print("Histórico", len(prior), "Novas", len(questions), flush=True)
    db = Database()
    try:
        if db.run("select count(*) from internacao").rows != [(211824495,)]:
            raise ValueError("Versão da base")
        gold = {}
        for i, c in enumerate(panel, 1):
            first, second = [
                db.run(c[k], add_limit=False).rows for k in ("gold_sql", "check_sql")
            ]
            if (
                len(first) != 1
                or first[0][0] is None
                or not math.isfinite(first[0][0])
                or not results_match(
                    first, second, False, decimal_places=c.get("decimal_places")
                )[0]
            ):
                raise ValueError(c["id"], first, second)
            gold[c["id"]] = first
            if i % 15 == 0:
                print(i, flush=True)
        return gold
    finally:
        db.close()


if __name__ == "__main__":
    print(len(validate()), "referências conferidas em duas formulações.")
