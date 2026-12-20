"""Cardinalidade, cobertura de junções e riscos semânticos do SIHRD9."""

from collections import Counter, defaultdict

import duckdb

from eval.auditoria.perfil import query, save
from src.config import settings


def links(db):
    pairs = []
    for col, dim, dest in [
        ("CNES", "hospital", "CNES"),
        ("MUNIC_RES", "municipios", "CO_MUNICIPIO_6D"),
        ("DIAG_PRINC", "cid", "CID"),
        ("DIAG_PRINC", "cid_manuais", "CID"),
        ("DIAG_SECUN", "cid", "CID"),
        ("CID_MORTE", "cid", "CID"),
        ("CID_NOTIF", "cid", "CID"),
        *[(f"DIAGSEC{j}", "cid", "CID") for j in range(1, 10)],
        ("SEXO", "sexo", "SEXO"),
        ("RACA_COR", "raca_cor", "RACA_COR"),
        ("CAR_INT", "car_int", "CAR_INT"),
        ("COMPLEX", "complexidade", "COMPLEX"),
        ("MARCA_UTI", "marca_uti", "MARCA_UTI"),
        ("INSTRU", "instrucao", "INSTRU"),
        ("VINCPREV", "vincprev", "VINCPREV"),
        ("CBOR", "cbor", "CBOR"),
        ("ETNIA", "etnia", "ETNIA"),
        ("NACIONAL", "nacionalidade", "NACIONAL"),
        ("CONTRACEP1", "contraceptivos", "CONTRACEPTIVO"),
        ("CONTRACEP2", "contraceptivos", "CONTRACEPTIVO"),
        ("DT_SAIDA", "tempo", "data"),
        ("DT_INTER", "tempo", "data"),
    ]:
        pairs.append(("internacao", col, dim, dest))
    pairs.extend(
        [
            ("hospital", "MUNIC_MOV", "municipios", "CO_MUNICIPIO_6D"),
            ("internacao_procedimento", "PROC_REA", "procedimentos", "PROC_REA"),
            (
                "internacao_procedimento",
                "PROC_REA",
                "procedimentos_manuais",
                "PROC_REA",
            ),
            ("socioeconomico", "CO_MUNICIPIO_6D", "municipios", "CO_MUNICIPIO_6D"),
            ("cid_manuais", "CID", "cid", "CID"),
            ("procedimentos_manuais", "PROC_REA", "procedimentos", "PROC_REA"),
        ]
    )
    rows = []
    for table, col, dim, key in pairs:
        r = query(
            db,
            f"""WITH freq AS (SELECT {col} AS k,count(*) n FROM {table} GROUP BY 1)
          SELECT sum(n) AS total,coalesce(sum(n) FILTER (WHERE k IS NULL),0) AS nulos,
          coalesce(sum(n) FILTER (WHERE d.{key} IS NOT NULL),0) AS com_par,
          coalesce(sum(n) FILTER (WHERE d.{key} IS NULL),0) AS sem_par,
          countif(k IS NOT NULL AND d.{key} IS NULL) AS chaves_orfas
          FROM freq LEFT JOIN {dim} d ON k=d.{key}""",
        )[0]
        rows.append(dict(origem=f"{table}.{col}", destino=f"{dim}.{key}", **r))
    save("relacoes", rows)
    save(
        "geografia",
        query(
            db,
            """WITH altas AS (
      SELECT year(dt_saida) ano,munic_res, cnes, count(*) n FROM internacao GROUP BY 1,2,3)
      SELECT ano,sum(n) altas,coalesce(sum(n) FILTER (WHERE r.sg_uf IS NULL),0) sem_municipio_res,
       coalesce(sum(n) FILTER (WHERE r.sg_uf IS NULL AND munic_res BETWEEN 530000 AND 539999),0) df_res,
       sum(n) FILTER (WHERE m.sg_uf IS NULL) sem_municipio_hosp,
       sum(n) FILTER (WHERE m.sg_uf IS NULL AND h.munic_mov BETWEEN 530000 AND 539999) df_hosp,
       coalesce(sum(n) FILTER (WHERE s.co_municipio_6d IS NOT NULL),0) com_socio_res,
       coalesce(sum(n) FILTER (WHERE df.co_municipio_6d IS NOT NULL),0) com_socio_res_df
      FROM altas a LEFT JOIN hospital h USING(cnes)
      LEFT JOIN municipios r ON a.munic_res=r.co_municipio_6d
      LEFT JOIN municipios m ON h.munic_mov=m.co_municipio_6d
      LEFT JOIN socioeconomico s ON a.munic_res=s.co_municipio_6d AND a.ano=s.nu_ano
      LEFT JOIN socioeconomico df ON (CASE WHEN a.munic_res BETWEEN 530000 AND 539999
        THEN 530010 ELSE a.munic_res END)=df.co_municipio_6d AND a.ano=df.nu_ano
      GROUP BY 1 ORDER BY 1""",
        ),
    )
    states(db)
    print("Geografia OK", flush=True)
    procedures(db)


def states(db):
    save(
        "uf_ano",
        query(
            db,
            """
        WITH fluxo AS (
          SELECT year(i.dt_saida) ano,
            CASE WHEN i.munic_res BETWEEN 530000 AND 539999 THEN 'DF' ELSE r.sg_uf END res,
            CASE WHEN h.munic_mov BETWEEN 530000 AND 539999 THEN 'DF' ELSE m.sg_uf END hosp,
            count(*) n
          FROM internacao i JOIN hospital h USING(cnes)
          LEFT JOIN municipios r ON i.munic_res=r.co_municipio_6d
          LEFT JOIN municipios m ON h.munic_mov=m.co_municipio_6d
          GROUP BY 1,2,3)
        SELECT ano,sg_uf uf, sum(n) FILTER (WHERE res=sg_uf) residentes,
          sum(n) FILTER (WHERE hosp=sg_uf) atendimentos,
          sum(n) FILTER (WHERE res=sg_uf AND hosp<>res) saidas,
          sum(n) FILTER (WHERE hosp=sg_uf AND hosp<>res) entradas
        FROM fluxo CROSS JOIN (SELECT DISTINCT sg_uf FROM municipios)
        GROUP BY 1,2 ORDER BY 1,2""",
        ),
    )


def procedures(db):
    # Particionar pela chave mantém todas as linhas de cada AIH no mesmo lote.
    totals = defaultdict(Counter)
    for batch in range(16):
        rows = query(
            db,
            f"""WITH proc AS (
       SELECT n_aih, count(*) n, min(proc_rea)<>max(proc_rea) multi
       FROM internacao_procedimento WHERE hash(n_aih)%16={batch} GROUP BY 1)
       SELECT year(i.dt_saida) ano, count(i.n_aih) altas,
       count(*)-count(i.n_aih) AS aih_sem_alta,count(*)-count(p.n_aih) AS altas_sem_proc,
       sum(n) registros,countif(n>1) AS varias_linhas,
       countif(multi) AS varios_codigos,max(n) max_linhas
       FROM (SELECT n_aih,dt_saida FROM internacao WHERE hash(n_aih)%16={batch}) i
       FULL JOIN proc p USING(n_aih) GROUP BY 1 ORDER BY 1""",
        )
        for r in rows:
            year = r.pop("ano")
            maximum = r.pop("max_linhas")
            totals[year].update({k: v or 0 for k, v in r.items()})
            totals[year]["max_linhas"] = max(totals[year]["max_linhas"], maximum or 0)
        print(batch + 1, flush=True)
    save(
        "procedimentos",
        [
            dict(ano=y, **v)
            for y, v in sorted(totals.items(), key=lambda item: item[0] or 0)
        ],
    )


if __name__ == "__main__":
    with duckdb.connect(settings.database_path, read_only=True) as db:
        db.execute("SET threads=4")
        db.execute("SET memory_limit='6GB'")
        links(db)
