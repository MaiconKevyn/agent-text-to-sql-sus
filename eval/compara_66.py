"""Transições da revisão automática no mesmo plano de desenvolvimento, sem inferência."""

import random
from collections import defaultdict

from eval.resumo_65 import intervalo, juntar
from eval.resumo_641 import ler, salvar, veredito
from eval.revisao_65 import LADOS, MODELOS, PUBLICO, instrumento, pares, sha


def transicoes(antes, depois):
    atual = {r["id"]: r for r in depois}
    if (
        len(atual) != len(depois)
        or len(antes) != len(depois)
        or set(atual) != {r["id"] for r in antes}
    ):
        raise ValueError("IDs diferentes ou duplicados")
    for a in antes:
        b = atual[a["id"]]
        if any(
            a[k] != b[k] for k in ("classe", "familia", "nivel", "origem", "exposicao")
        ):
            raise ValueError("Plano alterado")
        linha = {k: a[k] for k in ("id", "classe", "familia", "nivel", "origem")}
        for v, r in (("65", a), ("66", b)):
            for k in ("integral", "divergencia_juizes", "revisar"):
                linha[f"{k}_{v}"] = r[k]
        linha["delta_integral"] = b["integral"] - a["integral"]
        yield linha


def acordo_comum(antes, depois):
    # Para as decisões e as classes, fixe exatamente os mesmos SQLs nas duas versões.
    for lado in LADOS:
        x, y = [tuple(r[j + "_" + lado] for j in MODELOS) for r in (antes, depois)]
        if "ausente" in x + y:
            continue
        vx, vy = tuple(map(veredito, x)), tuple(map(veredito, y))
        yield "veredito", vx[0] == vx[1], vy[0] == vy[1]
        yield "detalhado", x[0] == x[1], y[0] == y[1]
        if set(vx + vy) == {"erro_unico"}:
            yield "classe", x[0] == x[1], y[0] == y[1]


def comparar(antes, depois, n=10000):
    atual = {r["id"]: r for r in depois}
    grupos = defaultdict(lambda: defaultdict(list))
    for a in antes:
        b = atual[a["id"]]
        for nome, x, y in [
            ("integral", a["integral"], b["integral"]),
            *acordo_comum(a, b),
        ]:
            grupos[nome][a["familia"]].append((x, y))
    for nome, fs in grupos.items():
        # Cada família leva todos os candidatos elegíveis para o mesmo sorteio.
        amostra = [(len(g), sum(y - x for x, y in g)) for g in fs.values()]
        eventos = [p for g in fs.values() for p in g]
        ganham = sum(y > x for x, y in eventos)
        perdem = sum(y < x for x, y in eventos)
        rng = random.Random(6601)
        deltas = []
        for _ in range(n):
            bases, difs = zip(*rng.choices(amostra, k=len(amostra)))
            deltas.append(100 * sum(difs) / sum(bases))
        lo, hi = intervalo(deltas)
        yield {
            "metrica": nome,
            "unidade": "par" if nome == "integral" else "sql",
            "familias": len(fs),
            "n": len(eventos),
            "antes": sum(x for x, _ in eventos),
            "depois": sum(y for _, y in eventos),
            "ganhos": ganham,
            "perdas": perdem,
            "delta_pp": round(100 * (ganham - perdem) / len(eventos), 5),
            "ic025_pp": lo,
            "ic975_pp": hi,
        }


def main():
    nova, _ = instrumento("6.6")
    if sha(nova / "plano.csv") != sha(PUBLICO / "plano.csv"):
        raise ValueError("Planos incompatíveis")
    itens = pares()
    a, b = [juntar(itens, ler(p / "pareceres.csv")) for p in (PUBLICO, nova)]
    salvar(nova / "transicoes.csv", list(transicoes(a, b)))
    salvar(nova / "comparacao.csv", list(comparar(a, b)))


if __name__ == "__main__":
    main()
