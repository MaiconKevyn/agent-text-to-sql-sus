"""Indicadores agregados do SIHRD9. Execute na raiz com -m eval.auditoria.perfil."""

import csv
from pathlib import Path

import duckdb
import yaml

from src.config import settings

OUT = Path(__file__).resolve().parent
DIC = yaml.safe_load(settings.schema_file.read_text())


def save(name, rows):
    with (OUT / f"{name}.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def query(db, sql):
    cur = db.execute(sql)
    fields = [x[0] for x in cur.description]
    return [dict(zip(fields, row)) for row in cur.fetchall()]


def inventory(db):
    pk = dict(
        db.execute("""SELECT table_name, constraint_column_names
        FROM duckdb_constraints() WHERE schema_name='main' AND constraint_type='PRIMARY KEY'""").fetchall()
    )
    tables, columns = [], []
    for table in sorted(DIC["tables"]):
        desc = db.execute(f'DESCRIBE "{table}"').fetchall()
        n = db.execute(f'SELECT count(*) FROM "{table}"').fetchone()[0]
        print(table, n, flush=True)
        key = pk.get(table, [])
        tables.append(
            {
                "tabela": table,
                "linhas": n,
                "colunas": len(desc),
                "chave_primaria": "+".join(key),
            }
        )
        for name, kind, nullable, *_ in desc:
            col = f'"{name}"'
            string = kind == "VARCHAR"
            numeric = kind not in ("VARCHAR", "DATE", "BOOLEAN")
            # Não exportar identificadores individuais, CEP ou data de nascimento.
            private = name in {"N_AIH", "id_atendimento", "NASC", "INSC_PN", "CEP"}
            agg = {
                "nulos": f"count(*) - count({col})",
                "distintos": "count(*)" if key == [name] else f"count(distinct {col})",
                "vazios": f"countif(trim({col})='')" if string else "null",
                "zeros": f"countif({col}=0)" if numeric else "null",
                "minimo": "null" if private else f"min({col})",
                "maximo": "null" if private else f"max({col})",
                "media": f"round(avg({col}),6)"
                if numeric
                and (
                    name.startswith(("QT_", "VAL_", "VL_"))
                    or name in ("DIAS_PERM", "DIAR_ACOM", "IDADE")
                )
                else "null",
            }
            vals = db.execute(
                f'SELECT {",".join(agg.values())} FROM "{table}"'
            ).fetchone()
            columns.append(
                dict(
                    tabela=table,
                    campo=name,
                    tipo=kind,
                    aceita_nulo=nullable,
                    linhas=n,
                    **dict(zip(agg, vals)),
                )
            )
    save("tabelas", tables)
    save("colunas", columns)
    save(
        "catalogo_tecnico",
        query(
            db,
            """SELECT schema_name AS esquema, table_name AS tabela,
        column_count AS colunas, estimated_size AS linhas_catalogo
        FROM duckdb_tables() WHERE NOT internal AND
        (schema_name <> 'main' OR starts_with(table_name,'stg_')) ORDER BY 1,2""",
        ),
    )


def history(db):
    save(
        "altas_mensais",
        query(
            db,
            """SELECT year(dt_saida) ano, month(dt_saida) mes,
        count(*) altas, countif(morte) obitos, count(distinct cnes) hospitais
        FROM internacao GROUP BY 1,2 ORDER BY 1,2""",
        ),
    )
    tests = {
        "obitos": "morte",
        "uti": "marca_uti>0",
        "uti_sem_diarias": "marca_uti>0 AND uti_int_to=0",
        "diarias_sem_uti": "marca_uti=0 AND uti_int_to>0",
        "gest_risco": "gestrisco",
        "masculino_gest_risco": "sexo=1 AND gestrisco",
        "entrada_invertida": "dt_inter>dt_saida",
        "dias_divergentes": "dias_perm<>date_diff('day',dt_inter,dt_saida)",
        "idade_dias": "cod_idade=2",
        "idade_meses": "cod_idade=3",
        "idade_unidade_zero": "cod_idade=0",
        "raca_99": "raca_cor=99",
        "etnia_preenchida": "etnia<>0",
        "cbo_preenchida": "cbor<>'000000'",
        "instrucao_1a4": "instru between 1 and 4",
        "vinculo": "vincprev<>0",
        "acompanhante": "diar_acom>0",
        "valor_zero": "val_tot=0",
        "valor_negativo": "val_tot<0",
        "cid_morte_sem_obito": "cid_morte not in ('','0000') AND NOT morte",
    }
    for name in ["diag_princ", "cid_morte", "diag_secun", "cid_notif"] + [
        f"diagsec{i}" for i in range(1, 10)
    ]:
        tests[name] = f"{name} not in ('','0000')"
    tests["qualquer_sec_moderno"] = " OR ".join(
        tests[f"diagsec{i}"] for i in range(1, 10)
    )
    tests["sec_legado_e_moderno"] = (
        f"({tests['diag_secun']}) AND ({tests['qualquer_sec_moderno']})"
    )
    for name in ["cid_morte", "diag_secun"]:
        tests[name + "_0000"] = f"{name}='0000'"
    expr = ", ".join(f"count(*) FILTER (WHERE {v}) AS {k}" for k, v in tests.items())
    save(
        "altas_anuais",
        query(
            db,
            f"""SELECT year(dt_saida) ano,count(*) altas,{expr}
       FROM internacao GROUP BY 1 ORDER BY 1""",
        ),
    )
    fields = [
        f'count("{r[0]}") AS "{r[0]}"'
        for r in db.execute("describe socioeconomico").fetchall()[2:]
    ]
    save(
        "socioeconomico",
        query(
            db,
            f"""SELECT nu_ano ano, count(*) linhas,
         count(distinct co_municipio_6d) municipios,{",".join(fields)}
         FROM socioeconomico GROUP BY 1 ORDER BY 1""",
        ),
    )
    save(
        "anomalias",
        query(
            db,
            """SELECT year(dt_saida) ano,
        countif(dt_saida-dt_inter>364) intervalo_acima_364,
        max(abs(dt_saida-dt_inter-dias_perm)) maior_diferenca_dias,
        countif(uti_int_to IS NULL AND marca_uti>0) uti_diarias_nulas,
        countif(abs(val_tot-val_sh-val_sp-val_uti)>0.005) total_diverge_componentes,
        countif(cid_notif='Z3Z0') notificacao_sem_cid,
        countif(length(diagsec9)=1) secundario9_uma_letra
        FROM internacao GROUP BY 1 ORDER BY 1""",
        ),
    )
    freq = []
    for table, names in {
        "internacao": "sexo cod_idade raca_cor car_int complex marca_uti espec instru vincprev ind_vdrl morte",
        "hospital": "natureza gestao nat_jur",
        "tempo": "ano dia_semana",
    }.items():
        for col in names.split():
            for key, n in db.execute(
                f"select {col},count(*) from {table} group by 1 order by 1"
            ).fetchall():
                freq.append({"tabela": table, "campo": col, "valor": key, "linhas": n})
    save("distribuicoes", freq)


if __name__ == "__main__":
    with duckdb.connect(settings.database_path, read_only=True) as db:
        db.execute("SET threads=6")
        inventory(db)
        history(db)
