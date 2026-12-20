"""Verifica totais cruzados e testa o comparador com variações dos resultados congelados."""

from eval.auditoria.analisar import inputs, read
from eval.auditoria.perfil import save
from eval.scoring import score
from src.db import enforce_limit


def validate():
    population = {r["tabela"]: int(r["linhas"]) for r in read("tabelas")}
    assert (
        len(population) == 22 and len(read("colunas")) == len(read("cobertura")) == 127
    )
    assert len(read("altas_mensais")) == 216 and len(read("altas_anuais")) == 18
    for item in read("relacoes"):
        assert (
            int(item["com_par"]) + int(item["sem_par"])
            == int(item["total"])
            == population[item["origem"].split(".")[0]]
        )
    for annual in read("altas_anuais"):
        for name, cols, n in [
            ("altas_mensais", ["altas"], 12),
            ("procedimentos", ["altas"], 1),
            ("geografia", ["altas"], 1),
            ("uf_ano", ["residentes", "atendimentos"], 27),
        ]:
            sub = [r for r in read(name) if r["ano"] == annual["ano"]]
            assert len(sub) == n
            for col in cols:
                assert sum(int(r[col]) for r in sub) == int(annual["altas"])
            if name == "uf_ano":
                assert len({r["uf"] for r in sub}) == 27
                assert sum(int(r["saidas"]) for r in sub) == sum(
                    int(r["entradas"]) for r in sub
                )
    assert (
        sum(int(r["altas"]) for r in read("altas_anuais")) == population["internacao"]
    )
    assert (
        sum(int(r["registros"]) for r in read("procedimentos"))
        == population["internacao_procedimento"]
    )
    assert (
        sum(int(r["linhas"]) for r in read("socioeconomico"))
        == population["socioeconomico"]
    )
    cases, gold = inputs()
    by_id = {c["id"]: c for c in cases}
    for name in ("casos", "triagem"):
        assert [r["id"] for r in read(name)] == list(by_id)
    assert {r["id"] for r in read("casos") if r["confere"] == "1"} == gold.keys()
    assert {
        r["id"] for r in read("revisao") if r["tema"] == "ação"
    } == by_id.keys() - gold.keys()
    assert all(
        r["id"] in gold for name in ("rankings", "contraprovas") for r in read(name)
    )
    rows = []

    def probe(k, variation, pred):
        result = score(
            by_id[k], {"action": "sql", "answer": "Ver tabela."}, gold[k], pred
        )
        rows.append(
            {
                "id": k,
                "teste": variation,
                "linhas_gold": len(gold[k]),
                "linhas_teste": len(pred),
                "aceito": int(result["correct"]),
                "comparacao": result["match_mode"],
            }
        )

    probe("gt_gt205", "ordem invertida", gold["gt_gt205"][::-1])
    wide = [
        [
            m,
            *[
                v
                for label in ("respiratoria", "nao_respiratoria")
                for month, group, n, pct in gold["gt_gt220"]
                if (month, group) == (m, label)
                for v in (n, pct)
            ],
        ]
        for m in range(1, 13)
    ]
    assert all(len(r) == 5 for r in wide)
    probe("gt_gt220", "mesmos valores lado a lado", wide)
    for k in ("gt_gt230", "gt_gt231"):
        assert {r[1] for r in gold[k]} == {"obito", "sem_obito"}
        probe(
            k,
            "desfecho booleano",
            [[a, b == "obito", *rest] for a, b, *rest in gold[k]],
        )
    probe(
        "gt_gt213",
        "Eletivo do cadastro",
        [
            [a, "Eletivo" if b == "eletiva" else b, *rest]
            for a, b, *rest in gold["gt_gt213"]
        ],
    )
    _, cap = enforce_limit(by_id["unans_leitos"]["gold_sql"])
    probe("unans_leitos", "corte no limite injetado", gold["unans_leitos"][:cap])
    save("comparador", rows)
    print("Totais, IDs e referências conferidos.")


if __name__ == "__main__":
    validate()
