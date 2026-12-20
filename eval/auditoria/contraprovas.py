"""Testes de premissas que repetir o próprio SQL de referência não detecta."""

import duckdb

from eval.auditoria.perfil import query, save
from src.config import settings

# Os valores de grandeza são agregados, sem registros individuais.
CHECKS = {
    "gt_gt103": """SELECT count(*) nomes,sum(ufs) pares,countif(ufs>1) nomes_em_mais_uma_uf
        FROM (SELECT no_municipio,count(distinct sg_uf) ufs FROM municipios GROUP BY 1)""",
    "gt_gt067": """SELECT espec, descricao FROM especialidade WHERE espec IN (2,7) ORDER BY 1""",
    "gt_gt082": """SELECT count(*) descricoes_repetidas FROM (SELECT descricao FROM
        (SELECT cid,descricao FROM cid UNION ALL SELECT cid,descricao FROM cid_manuais)
        GROUP BY 1 HAVING count(*)>1)""",
    "gt_gt165": """SELECT nu_ano ano,countif(vl_pib_percapita<0) negativos,
        min(vl_pib_percapita) minimo,max(vl_pib_percapita) maximo,
        countif(qt_nascidos_vivos=0) denominador_zero FROM socioeconomico GROUP BY 1 ORDER BY 1""",
    "gt_gt204": """WITH grupos AS (SELECT munic_res//10000 uf,diag_princ, count(*) n,countif(morte) d
        FROM internacao WHERE munic_res//10000 IN (21,43) GROUP BY 1,2)
        SELECT uf,diag_princ,descricao,n,d,round(100*d/n,2) taxa FROM grupos JOIN
        (SELECT cid,descricao FROM cid UNION ALL SELECT cid,descricao FROM cid_manuais)
        ON diag_princ=cid WHERE n>1000 QUALIFY row_number() OVER
        (PARTITION BY uf ORDER BY d/n DESC,diag_princ)<=3 ORDER BY 1,d/n DESC""",
    "gt_gt028": """WITH t AS (
      SELECT m.no_municipio municipio,m.sg_uf uf,count(*) n,countif(i.morte) d,
             100.0*d/n taxa FROM internacao i JOIN municipios m
             ON i.munic_res=m.co_municipio_6d GROUP BY 1,2 HAVING count(*)>100)
      SELECT municipio,uf,n,d,taxa,round(taxa,2) exibida FROM t
      ORDER BY taxa DESC,uf,municipio LIMIT 4 OFFSET 8""",
    "trap_municipios_validos": """SELECT count(distinct i.munic_res) AS brutos,
        count(distinct m.co_municipio_6d) AS com_cadastro,
        count(distinct CASE WHEN i.munic_res BETWEEN 530000 AND 539999
             THEN 530010 ELSE i.munic_res END) AS consolidados
        FROM internacao i LEFT JOIN municipios m ON i.munic_res=m.co_municipio_6d""",
    "gt_gt173": """SELECT count(distinct diag_princ) codigos, count(*) n
      FROM internacao WHERE starts_with(diag_princ,'I21')""",
    "gt_gt140": """SELECT diag_princ, count(*) n,countif(year(dt_saida)<2020) antes_2020
      FROM internacao WHERE diag_princ IN ('B342','B972','U071','U072')
      GROUP BY 1 ORDER BY 1""",
    "gt_gt196": """SELECT countif(diag_princ='O82') exato, count(*) todos,
        count(distinct year(dt_saida)) anos, count(distinct year(dt_saida))
        FILTER(WHERE diag_princ='O82') anos_exato FROM internacao WHERE starts_with(diag_princ,'O82')""",
    "gt_gt141": """SELECT count(*) prefixo_e1, countif(left(diag_princ,3)
         BETWEEN 'E10' AND 'E14') e10_e14 FROM internacao WHERE starts_with(diag_princ,'E1')""",
    "gt_gt231": """SELECT countif(diag_secun NOT IN ('','0000')) legado,
        countif(diagsec1 NOT IN ('','0000')) moderno,
        countif(diag_secun NOT IN ('','0000') AND diagsec1 NOT IN ('','0000')) ambos,
        countif(diag_secun NOT IN ('','0000') OR diagsec1 NOT IN ('','0000')) uniao
        FROM internacao WHERE year(dt_saida)=2014""",
    "gt_gt153": """SELECT countif(morte) mortes, count(*) preenchidos,
        countif(NOT morte) sem_morte FROM internacao WHERE cid_morte NOT IN ('','0000')""",
    "gt_gt167": """SELECT countif(cbor<>'000000') ocupacao, countif(vincprev<>0) vinculo,
       countif((cbor<>'000000') IS DISTINCT FROM (vincprev<>0)) divergentes FROM internacao""",
    "gt_gt114": """SELECT countif(i.contracep1=0) AS zero,
       countif(c.contraceptivo IS NULL AND i.contracep1<>0) AS outro_sem_rotulo
       FROM internacao i LEFT JOIN contraceptivos c ON i.contracep1=c.contraceptivo WHERE i.espec=2""",
    "gt_gt119": """SELECT countif(val_uti=0) zero,count(val_uti) informado,
        countif(val_uti>0) positivo, countif(marca_uti=0 AND val_uti>0) positivo_sem_marca,
        countif(marca_uti>0 AND val_uti=0) marca_sem_valor FROM internacao""",
    "gt_gt160": """SELECT countif(dt_inter<'2007-01-01') antes_2007,
       countif(dt_inter>'2023-12-31') depois_2023 FROM internacao""",
    "gt_gt190": """SELECT count(*) municipios, count(qt_leitos_sus) leitos_informados,
       count(vl_mort_infantil) taxas_preenchidas FROM socioeconomico WHERE nu_ano=2021""",
    "gt_gt220": """SELECT month(dt_inter) mes, count(*) n, countif(starts_with(diag_princ,'J')) j,
       n-j AS demais FROM internacao GROUP BY 1 ORDER BY 1""",
    "gt_gt213": """SELECT car_int,descricao FROM car_int WHERE car_int IN (1,2) ORDER BY 1""",
    "gt_gt134": """SELECT count(*) estados_especialidade,count(distinct espec) especialidades
       FROM (SELECT DISTINCT espec,left(munic_res::varchar,2) uf FROM internacao
       WHERE munic_res//10000 IN (21,43))""",
    "gt_gt232": """SELECT count(*) distancia_365, countif(dt_inter < nasc + INTERVAL '1 year') antes_aniversario
       FROM internacao WHERE idade=0 AND date_diff('day',nasc,dt_inter)>=365""",
    "gt_gt230": """SELECT count(*) linhas, countif(dt_inter IS NULL OR dt_saida IS NULL
       OR dt_inter>dt_saida OR val_tot IS NULL) excluidas FROM internacao""",
    "gt_gt005": """SELECT count(*) hospitais, countif(t.cnes IS NULL) sem_internacao FROM hospital h
       LEFT JOIN (SELECT DISTINCT cnes FROM internacao) t USING(cnes)""",
    "gt_gt043": """SELECT countif((diagsec1 IS NULL OR diagsec1 IN ('','0000')) AND ("""
    + " OR ".join(f"diagsec{i} NOT IN ('','0000')" for i in range(2, 10))
    + """)) outros_sem_primeiro
       FROM internacao""",
}


if __name__ == "__main__":
    with duckdb.connect(settings.database_path, read_only=True) as db:
        db.execute("SET threads=4")
        db.execute("SET memory_limit='5GB'")
        rows = []
        for k, sql in CHECKS.items():
            for j, r in enumerate(query(db, sql), 1):
                print(k, r, flush=True)
                rows.extend(
                    {"id": k, "linha": j, "metrica": m, "valor": v}
                    for m, v in r.items()
                )
        save("contraprovas", rows)
