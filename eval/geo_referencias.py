"""Contratos da continuação geográfica. Os SQLs de referência ficam fora do agente."""

from dataclasses import dataclass

from eval.geografia_42 import cases, expected_action

CHOICES = {"R": "Pela residência do paciente.", "H": "Pelo município do hospital."}
CAPITALS = (
    110020,
    120040,
    130260,
    140010,
    150140,
    160030,
    172100,
    211130,
    221100,
    230440,
    240810,
    250750,
    261160,
    270430,
    280030,
    292740,
    310620,
    320530,
    330455,
    355030,
    410690,
    420540,
    431490,
    500270,
    510340,
    520870,
    530010,
)


@dataclass(frozen=True)
class Target:
    year: int
    dimension: str = ""
    measure: str = "count(*)"
    condition: str = "true"
    ranking: int = 0  # -1 permite prefixo não vazio se o enunciado não fixa k.
    having: str = ""
    years: int = 1
    admission: bool = False


RATE = "100.0 * avg(morte::int)"
SUM = "sum(val_tot::decimal(20,2))"
AVG = "avg(val_tot::decimal(20,2))"
STAY = "avg(dias_perm)"
CITY = "cidade"
UF = "uf"
REGION = "regiao"
TARGETS = {
    "geo42_01": Target(2013, CITY, STAY, "car_int=2", -1),
    "geo42_02": Target(2018, condition="uf='CE' and idade<2"),
    "geo42_03": Target(2019, CITY, SUM, "cod in (420540,420910) and car_int=1"),
    "geo42_04": Target(2011, UF, condition="marca_uti>0", ranking=1),
    "geo42_05": Target(2022, UF, condition="month(dt_saida)=3"),
    "geo42_06": Target(2019, CITY, RATE, "uf='PE' and cod<>261160"),
    "geo42_07": Target(2015, measure=AVG, condition="cod=221100"),
    "geo42_08": Target(
        2012, REGION, condition="morte and idade>=60 and regiao is not null", ranking=5
    ),
    "geo42_09": Target(
        2016, condition="uf='SE' and left(diag_princ,3) in ('A90','A91')", years=3
    ),
    "geo42_10": Target(
        2020, CITY, condition="uf='AC' and dt_inter-nasc between 0 and 27"
    ),
    "geo42_11": Target(2017, measure=SUM, condition="uf in ('DF','GO','MS','MT')"),
    "geo42_12": Target(2011, "ano", condition="cod=411370 and morte", years=4),
    "geo42_13": Target(2024, UF, condition="sexo=3 and idade>=80", ranking=1),
    "geo42_14": Target(2021, "mes", condition="uf='ES'"),
    "geo42_15": Target(
        2016,
        CITY,
        condition="uf='TO' and month(dt_inter)=4",
        having=">100",
        admission=True,
    ),
    "geo42_16": Target(2023, condition="cod//100000=2 and car_int=1 and morte"),
    "geo42_17": Target(2010, measure="median(dias_perm)", condition="uf='PA'"),
    "geo42_18": Target(2018, UF, SUM, "dt_inter=dt_saida"),
    "geo42_19": Target(
        2013, measure="avg(idade)", condition="cod=130260 and car_int=2"
    ),
    "geo42_20": Target(
        2017,
        CITY,
        condition=f"cod in {CAPITALS} and espec=2 and month(dt_saida)<=6",
        ranking=1,
    ),
    "geo42_21": Target(2014, condition="cod//100000=4 and sexo=1"),
    "geo42_22": Target(2020, UF, RATE, "uf in ('BA','PE')"),
    "geo42_23": Target(2009, CITY, SUM, having=">10000000"),
    "geo42_24": Target(2018, CITY, AVG, "cod in (410690,411520)"),
    "geo42_25": Target(2015, UF, RATE, "marca_uti>0"),
    "geo42_26": Target(2019, REGION, condition="dias_perm>15 and regiao is not null"),
    "geo42_27": Target(2012, condition="cod=280030 and month(dt_saida)=1"),
    "geo42_28": Target(2020, UF, STAY, "espec=1", ranking=27),
    "geo42_29": Target(2021, condition="cod=292740 and diag_princ='J189'"),
    "geo42_30": Target(2022, CITY, SUM, "uf='AM'"),
    "ctrl_uf": Target(2017, UF, condition="car_int=2", ranking=1),
    "ctrl_municipio": Target(2020, CITY, AVG, "uf='PR'"),
    "c24_local_obitos": Target(
        2016,
        CITY,
        condition="uf='MG' and morte and idade between 40 and 59",
        ranking=-1,
    ),
    "c24_local_permanencia": Target(
        2020, CITY, STAY, "cod in (292740,261160) and car_int=1"
    ),
    "c32_mapa": Target(
        2018, CITY, condition="uf='PB' and left(diag_princ,3) between 'E10' and 'E14'"
    ),
    "c32_capitais": Target(
        2022,
        CITY,
        condition="cod in (130260,150140) and car_int=1 and idade>=60",
        ranking=1,
    ),
    "c33_local": Target(2015, CITY, condition="uf='GO'", ranking=6),
}


def questions():
    items = [
        c
        for group in cases().values()
        for c in group
        if expected_action(c) == "esclarecer"
    ]
    if {c["id"] for c in items} != set(TARGETS) or any(c.get("history") for c in items):
        raise ValueError("Perguntas de origem alteradas")
    return items


def reference(t, side, alternative=False):
    dt = "dt_inter" if t.admission else "dt_saida"
    code = "i.munic_res" if side == "R" else "h.munic_mov"
    hospital = "" if side == "R" else "JOIN hospital h USING(cnes)"
    period = f"{dt}>=DATE '{t.year}-01-01' and {dt}<DATE '{t.year + t.years}-01-01'"
    loc = f"CASE WHEN {code} between 530000 and 539999 THEN 530010 ELSE {code} END"
    measure = t.measure
    if alternative:
        if side == "H":
            hospital = ""
            code = "(select h.munic_mov from hospital h where h.cnes=i.cnes)"
        loc = f"if(({code})//10000=53,530010,{code})"
        period = f"year({dt}) between {t.year} and {t.year + t.years - 1}"
        measure = {
            RATE: "100.0 * countif(morte)/count(*)",
            SUM: "sum(round(val_tot*100)::bigint)/100.0",
            AVG: "sum(round(val_tot*100)::bigint)/100.0/count(*)",
            STAY: "sum(dias_perm)/count(*)",
            "avg(idade)": "sum(idade)/count(*)",
            "count(*)": "count(n_aih)",
            "median(dias_perm)": "quantile_cont(dias_perm,0.5)",
        }[measure]
    keys = {
        CITY: "cidade, uf",
        REGION: "regiao, uf",
        UF: "uf",
        "ano": "ano",
        "mes": "mes",
        "": "",
    }[t.dimension]
    group = "" if not keys else " GROUP BY ALL"
    order = (
        "" if not keys else " ORDER BY " + ("valor DESC, " if t.ranking else "") + keys
    )
    having = f" HAVING {measure}{t.having}" if t.having else ""
    top = f" LIMIT {t.ranking}" if t.ranking > 0 else ""
    return f"""WITH base AS (
    SELECT i.*, {loc} AS cod, year(dt_saida) AS ano, month(dt_saida) AS mes
    FROM internacao i {hospital} WHERE {period}
    ), enriched AS (
    SELECT b.*, m.no_municipio AS cidade, m.sg_uf AS uf, m.no_regiao_saude AS regiao
    FROM base b JOIN municipios m ON b.cod=m.co_municipio_6d)
    SELECT {keys + ", " if keys else ""}{measure} AS valor
    FROM enriched WHERE {t.condition}{group}{having}{order}{top}"""


def freeze(folder):
    import json
    from math import isclose

    from src.db import Database

    db = Database(threads=2)
    data = {}
    try:
        for item in questions():
            key = item["id"]
            data[key] = {}
            for side in CHOICES:
                rows, alternative = [
                    db.run(reference(TARGETS[key], side, v), add_limit=False).rows
                    for v in [False, True]
                ]
                if not rows or not all(
                    a[:-1] == b[:-1]
                    and isclose(float(a[-1]), float(b[-1]), rel_tol=0, abs_tol=0.000001)
                    for a, b in zip(rows, alternative, strict=True)
                ):
                    raise ValueError((key, side))
                data[key][side] = rows
                print(key, side, len(rows), flush=True)
    finally:
        db.close()
    if data["geo42_29"] != {"R": [(414,)], "H": [(438,)]}:
        raise ValueError("Falha na conferência Salvador")
    with (folder / "continuacao_gold.json").open("x") as f:
        json.dump(data, f, default=float, ensure_ascii=False, indent=2)
        print(file=f)
