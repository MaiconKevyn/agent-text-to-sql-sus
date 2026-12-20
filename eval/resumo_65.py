"""Concordância antes da arbitragem. Reconta os CSVs públicos sem rede ou banco."""

import argparse
import json
import random
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path
from statistics import quantiles

from eval.resumo_641 import acordo, ler, salvar, veredito
from eval.revisao_65 import FASES, LADOS, MODELOS, PUBLICO, desenho, pares, sha


def juntar(itens, tentativas):
    mapa = {}
    for t in tentativas:
        chave = (t["id"], t["lado"], t["juiz"], t["fase"])
        antes = mapa.get(chave)
        if (antes and (not antes["falha"] or antes["tentativa"] != "1")) or int(
            t["tentativa"]
        ) != (2 if antes else 1):
            raise ValueError(f"Tentativa fora do plano: {chave}")
        if bool(t["decisao"]) == bool(t["falha"]):
            raise ValueError("Tentativa sem decisão ou falha inequívoca")
        mapa[chave] = t
    esperados = {
        (k, l, j, f) for (j, f), ordem in desenho(itens).items() for k, l in ordem
    }
    if esperados != set(mapa):
        raise ValueError("Candidatos faltantes ou fora do sorteio")
    saida = []
    for k, p in itens.items():
        r = {
            x: p[x] for x in ("id", "classe", "nivel", "origem", "familia", "exposicao")
        }
        for j in MODELOS:
            for l in LADOS:
                a = mapa[k, l, j, "principal"]
                b = mapa.get((k, l, j, "estabilidade"))
                r[j + "_" + l] = a["decisao"] or "ausente"
                r[j + "_plausivel_" + l] = a["plausivel"]
                r[j + "_rep_" + l] = (b["decisao"] or "ausente") if b else ""
        saida.append(r | avaliar(r))
    return saida


def avaliar(r):
    motivos = []
    for l in LADOS:
        a, b = (r[j + "_" + l] for j in MODELOS)
        if "ausente" in (a, b):
            motivos.append("pendencia_" + l)
        elif veredito(a) != veredito(b):
            motivos.append("veredito_" + l)
        elif a != b:
            motivos.append("classe_" + l)
        elif l == "referencia" and a != "correto":
            motivos.append("ambos_rejeitam_ou_duvidam")
        elif l == "alterado" and a != r["classe"]:
            motivos.append("consenso_fora_do_rotulo")
        if (
            "ausente" not in (a, b)
            and veredito(a) == veredito(b) == "erro_unico"
            and any(r[j + "_plausivel_" + l] != "sim" for j in MODELOS)
        ):
            motivos.append("plausibilidade_" + l)
        for j in MODELOS:
            rep = r[j + "_rep_" + l]
            if rep and (rep == "ausente" or rep != r[j + "_" + l]):
                motivos.append("repeticao_" + j + "_" + l)
    integral = all(
        r[j + "_referencia"] == "correto"
        and r[j + "_alterado"] == r["classe"]
        and r[j + "_plausivel_alterado"] == "sim"
        for j in MODELOS
    )
    return {
        "integral": int(integral),
        "divergencia_juizes": int(
            any(m.startswith(("veredito_", "classe_")) for m in motivos)
        ),
        "revisar": "|".join(motivos),
    }


def medidas(rs):
    orig = [(r["helium_referencia"], r["sonnet_referencia"]) for r in rs]
    alt = [(r["helium_alterado"], r["sonnet_alterado"]) for r in rs]
    comuns = [p for p in orig + alt if "ausente" not in p]
    ver = [(veredito(a), veredito(b)) for a, b in comuns]
    erros = [p for p, v in zip(comuns, ver) if v == ("erro_unico", "erro_unico")]
    n = len(rs)
    taxas = {
        "completude": (len(comuns), 2 * n, None),
        "veredito": acordo(ver),
        "classe": acordo(erros),
        "detalhado": acordo(comuns),
        "cobertura": (
            sum(veredito(a) == veredito(b) == "erro_unico" for a, b in alt),
            n,
            None,
        ),
        "integral": (sum(r["integral"] for r in rs), n, None),
    }
    for i, j in enumerate(MODELOS):
        rep = [
            (r[j + "_" + l], r[j + "_rep_" + l])
            for r in rs
            for l in LADOS
            if r[j + "_rep_" + l]
        ]
        taxas[j + "_aceita_referencia"] = (
            sum(p[i] == "correto" for p in orig),
            n,
            None,
        )
        taxas[j + "_detecta_unico"] = (
            sum(veredito(p[i]) == "erro_unico" for p in alt),
            n,
            None,
        )
        taxas[j + "_classe"] = (
            sum(p[i] == r["classe"] for p, r in zip(alt, rs)),
            n,
            None,
        )
        taxas[j + "_estabilidade"] = (
            sum(x == y and x != "ausente" for x, y in rep),
            len(rep),
            None,
        )
    return taxas


def intervalo(valores):
    if len(valores) < 2:
        return ("", "")
    q = quantiles(valores, n=40, method="inclusive")
    return round(q[0], 5), round(q[-1], 5)


def bootstrap(rs, unidade, n=10000):
    grupos = defaultdict(list)
    for r in rs:
        grupos[r[unidade]].append(r)
    grupos = list(grupos.values())
    rng = random.Random(6505)
    valores = defaultdict(list)
    for _ in range(n):
        amostra = [r for g in rng.choices(grupos, k=len(grupos)) for r in g]
        for nome, (a, b, k) in medidas(amostra).items():
            if b:
                valores[nome].append(a / b)
            if k is not None:
                valores[nome + "_kappa"].append(k)
    linhas = []
    for nome, (a, b, k) in medidas(rs).items():
        for metrica, ponto in [(nome, a / b if b else None), (nome + "_kappa", k)]:
            if metrica != nome and nome not in ("veredito", "classe", "detalhado"):
                continue
            val = valores[metrica]
            lo, hi = intervalo(val)
            linhas.append(
                {
                    "unidade": unidade,
                    "grupos": len(grupos),
                    "metrica": metrica,
                    "numerador": a if nome == metrica else "",
                    "denominador": b,
                    "estimativa": round(ponto, 5) if ponto is not None else "",
                    "ic025": lo,
                    "ic975": hi,
                    "indefinidos": n - len(val),
                }
            )
    return linhas


def cortes(rs):
    yield "todos", "372", rs
    yield "exposicao", "sem_prompt", [r for r in rs if r["exposicao"] != "prompt"]
    yield "exposicao", "sem_prompt_e_2026", [r for r in rs if not r["exposicao"]]
    for campo in ("classe", "nivel", "origem"):
        for v in sorted({r[campo] for r in rs}):
            yield campo, v, [r for r in rs if r[campo] == v]


def resumo(rs):
    linhas = []
    for campo, v, grupo in cortes(rs):
        for m, (a, b, k) in medidas(grupo).items():
            linhas.append(
                {
                    "recorte": campo,
                    "valor": v,
                    "pares": len(grupo),
                    "metrica": m,
                    "numerador": a,
                    "denominador": b,
                    "taxa": round(a / b, 5) if b else "",
                    "kappa": k,
                }
            )
    return linhas


def consumo(tentativas):
    linhas = []
    for juiz in MODELOS:
        for fase in FASES:
            ts = [t for t in tentativas if t["juiz"] == juiz and t["fase"] == fase]
            total = sum(Decimal(t["usd"]) for t in ts if t["usd"])
            linhas.append(
                {
                    "juiz": juiz,
                    "fase": fase,
                    "tentativas": len(ts),
                    "falhas": sum(bool(t["falha"]) for t in ts),
                    "sem_telemetria": sum(not t["usd"] for t in ts),
                    **{
                        k: sum(int(t[k] or 0) for t in ts)
                        for k in ("entrada", "saida", "cache")
                    },
                    "usd_conhecido": format(total, "f"),
                }
            )
    return linhas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pasta", type=Path, default=PUBLICO)
    parser.add_argument("--intervalos", action="store_true")
    args = parser.parse_args()
    pasta = args.pasta
    config = json.loads((PUBLICO / "config.json").read_text())
    if sha(PUBLICO / "plano.csv") != config["sha256"]["plano.csv"]:
        raise ValueError("Plano alterado")
    if (pasta / "plano.csv").exists() and sha(pasta / "plano.csv") != config["sha256"][
        "plano.csv"
    ]:
        raise ValueError("Plano de revisão incompatível")
    ts = ler(pasta / "pareceres.csv")
    rs = juntar(pares(), ts)
    salvar(pasta / "pares.csv", rs)
    salvar(pasta / "divergencias.csv", [r for r in rs if r["revisar"]])
    salvar(pasta / "metricas.csv", resumo(rs))
    salvar(pasta / "consumo.csv", consumo(ts))
    matriz = Counter(
        (veredito(r["helium_" + l]), veredito(r["sonnet_" + l]))
        for r in rs
        for l in LADOS
    )
    salvar(
        pasta / "matriz.csv",
        [{"helium": a, "sonnet": b, "n": n} for (a, b), n in sorted(matriz.items())],
    )
    print(medidas(rs))
    print(consumo(ts))
    if args.intervalos:
        salvar(pasta / "intervalos.csv", bootstrap(rs, "familia") + bootstrap(rs, "id"))


if __name__ == "__main__":
    main()
