"""Compara dois pilotos por contagens. Opcionalmente exporta pareceres sem texto livre."""

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path
from statistics import mean, median

from eval.piloto_641 import ANTERIOR, CLASSES, LADOS, MODELOS, carregar, ordem

NOMES = {"helium": "Helium", "sonnet": "Sonnet 5.5"}


def ler(arquivo):
    with arquivo.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def salvar(arquivo, linhas):
    with arquivo.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(linhas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(linhas)


def veredito(rotulo):
    return "erro_unico" if rotulo in CLASSES | {"outra"} else rotulo


def acordo(pares):
    n = len(pares)
    if not n:
        return (0, 0, None)
    a, b = map(Counter, zip(*pares))
    esperado = sum(a[k] * b[k] for k in a)
    ok = sum(x == y for x, y in pares)
    return (
        ok,
        n,
        round((n * ok - esperado) / (n * n - esperado), 4)
        if esperado != n * n
        else None,
    )


def integral(ref, alt):
    return all(
        ref[j] == "correto"
        and alt[j] == alt["referencia_provisoria"]
        and alt[j + "_plausivel"] == "sim"
        for j in MODELOS
    )


def exportar(pasta, destino):
    casos = carregar()
    respostas = {}
    consumo = []
    for juiz, nome in NOMES.items():
        registros = [
            json.loads(l) for l in (pasta / (juiz + ".jsonl")).read_text().splitlines()
        ]
        for r in registros:
            chave = (juiz, r["fase"], r["par"], r["lado"])
            if "parecer" in respostas.get(chave, {}):
                raise ValueError("Resposta válida repetida")
            respostas[chave] = r
            consumo.append(
                {
                    "modelo": nome,
                    **{
                        k: r.get(k, "")
                        for k in (
                            "fase",
                            "par",
                            "lado",
                            "tentativa",
                            "utc",
                            "segundos",
                            "entrada",
                            "saida",
                            "fim",
                            "falha",
                        )
                    },
                    "usd_estimado": r.get("usd", ""),
                }
            )
        for fase in ("principal", "estabilidade"):
            for p, k in ordem(casos, juiz, fase == "estabilidade"):
                if (juiz, fase, p["id"], k) not in respostas:
                    raise ValueError("Coleta incompleta")
    linhas = []
    for p in casos:
        for k in LADOS:
            linha = {
                "par": p["id"],
                "referencia_provisoria": "correto"
                if k == "referencia"
                else p["classe"],
            }
            for juiz in MODELOS:
                j = respostas[juiz, "principal", p["id"], k].get("parecer", {})
                rep = respostas.get((juiz, "estabilidade", p["id"], k))
                linha[juiz] = j.get("decisao", "ausente")
                linha[juiz + "_plausivel"] = j.get("plausivel", "")
                linha[juiz + "_repeticao"] = (
                    rep.get("parecer", {}).get("decisao", "ausente") if rep else ""
                )
            linhas.append(linha)
        valor = "sim" if integral(*linhas[-2:]) else "nao"
        for linha in linhas[-2:]:
            linha["confirmacao_integral_par"] = valor
    destino.mkdir(parents=True, exist_ok=True)
    salvar(destino / "candidatos.csv", linhas)
    salvar(destino / "consumo.csv", consumo)


def resumir(pasta):
    linhas = ler(pasta / "candidatos.csv")
    custos = ler(pasta / "consumo.csv")
    if len(linhas) != 64 or len({r["par"] for r in linhas}) != 32:
        raise ValueError("São necessários 32 pares")
    pares = []
    for codigo in sorted({r["par"] for r in linhas}):
        ref, alt = sorted(
            [r for r in linhas if r["par"] == codigo],
            key=lambda r: r["referencia_provisoria"] != "correto",
        )
        if (
            ref["referencia_provisoria"] != "correto"
            or alt["referencia_provisoria"] not in CLASSES
        ):
            raise ValueError(codigo)
        pares.append((ref, alt))
    comuns = [
        (r["helium"], r["sonnet"])
        for r in linhas
        if "ausente" not in (r["helium"], r["sonnet"])
    ]
    res = {
        "veredito": acordo([(veredito(a), veredito(b)) for a, b in comuns]),
        "detalhado": acordo(comuns),
        "classe": acordo(
            [(a, b) for a, b in comuns if veredito(a) == veredito(b) == "erro_unico"]
        ),
        "sem_plausibilidade": sum(
            all(
                x[j] == "correto" and y[j] == y["referencia_provisoria"]
                for j in MODELOS
            )
            for x, y in pares
        ),
        "integrais": sum(integral(*p) for p in pares),
        "revisar": [x["par"] for x, y in pares if not integral(x, y)],
    }
    for juiz, nome in NOMES.items():
        rep = [r for r in linhas if r[juiz + "_repeticao"]]
        ref = sum(x[juiz] == "correto" for x, _ in pares)
        alt = sum(veredito(y[juiz]) == "erro_unico" for _, y in pares)
        comp = [r for r in rep if "ausente" not in (r[juiz], r[juiz + "_repeticao"])]
        m = res[juiz] = {
            "referencias": ref,
            "alteracoes": alt,
            "vereditos": ref + alt,
            "validos": sum(r[juiz] != "ausente" for r in linhas),
            "classe": sum(y[juiz] == y["referencia_provisoria"] for _, y in pares),
            "estabilidade": [
                sum(r[juiz] == r[juiz + "_repeticao"] for r in comp),
                len(comp),
                len(rep),
            ],
        }
        for fase in ("principal", "total"):
            rs = [
                r
                for r in custos
                if r["modelo"] == nome and (fase == "total" or r["fase"] == fase)
            ]
            dur = sorted(float(r["segundos"]) for r in rs if r["segundos"])
            m[fase] = {
                "chamadas": len(rs),
                "falhas": sum(bool(r["falha"]) for r in rs),
                "entrada": sum(int(r["entrada"] or 0) for r in rs),
                "saida": sum(
                    int(r.get("saida", r.get("saida_incluindo_raciocinio")) or 0)
                    for r in rs
                ),
                "media": round(mean(dur), 4),
                "mediana": round(median(dur), 4),
                "p95": dur[math.ceil(0.95 * len(dur)) - 1],
                "usd": round(sum(float(r["usd_estimado"]) for r in rs), 8)
                if all(r["usd_estimado"] for r in rs)
                else None,
            }
    return res


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exportar", type=Path, help="Pasta privada de entrada")
    parser.add_argument("--destino", type=Path, default=ANTERIOR.parent)
    args = parser.parse_args()
    if args.exportar:
        if (
            args.destino.resolve() == ANTERIOR.parent.resolve()
            and (args.destino / "consumo.csv").exists()
        ):
            parser.error("Para uma nova coleta, escolha outro --destino")
        exportar(args.exportar, args.destino)
    print(
        json.dumps(
            {"6.4": resumir(ANTERIOR), "6.4.1": resumir(args.destino)},
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
