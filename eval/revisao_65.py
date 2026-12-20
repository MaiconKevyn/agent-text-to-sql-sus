"""Lotes cegos para a revisão de desenvolvimento, sem chamadas de inferência."""

import argparse
import csv
import hashlib
import json
import random
import re
from collections import Counter
from pathlib import Path

from eval.auditoria.validar_63 import ARQUIVO, carregar
from eval.piloto_641 import BASE, CLASSES, LADOS, MODELOS, RUBRICA, corpo, mensagem

PUBLICO = BASE / "results/etapa_65"
RUBRICA_SHA = "e1a15f0592e2440c3d4564434593124dede32460d3397225785c1706bcc0b8d0"
PARES_SHA = "9b63d8f6829f97cec6475e5f9309618e1e31191223eb8e24d56a6225666d339c"
CBMS = {
    f"gt_gt{i:03}"
    for i in (
        5,
        22,
        23,
        26,
        32,
        33,
        34,
        35,
        36,
        41,
        50,
        54,
        58,
        60,
        61,
        63,
        64,
        70,
        110,
        111,
    )
}
RUBRICA_66 = BASE / "rubrica_66.txt"
RUBRICA_66_SHA = "e8bf105b084b83e64ae61bcd7c6eee0ca90d5fca18d6321af79aeeb67869cbdc"


def instrumento(versao):
    if versao == "6.5":
        return PUBLICO, RUBRICA
    if versao != "6.6" or sha(RUBRICA_66) != RUBRICA_66_SHA:
        raise ValueError("Versão ou rubrica inválida")
    return BASE / "results/etapa_66", RUBRICA_66


FASES = ("principal", "estabilidade")


def sha(arquivo):
    return hashlib.sha256(arquivo.read_bytes()).hexdigest()


def pares():
    if sha(RUBRICA) != RUBRICA_SHA or sha(ARQUIVO) != PARES_SHA:
        raise ValueError("Rubrica ou pares divergentes do protocolo")
    dados, pares63 = carregar()
    itens = {}
    familias = {}
    for q in dados["cases"]:
        k = q["id"]
        p = pares63[k]
        if "exclusao" in p:
            continue
        # Aproximação conservada para o bootstrap. Uma estrutura com
        # constantes diferentes conta como um grupo. J18 é um par inverso.
        estrutura = re.sub(
            r"'(?:''|[^'])*'|\b\d+(?:\.\d+)?\b", "?", q["gold_sql"].lower()
        )
        estrutura = re.sub(r"\bas\s+[a-z_][\w_]*", "as x", estrutura)
        estrutura = "".join(estrutura.rstrip(";").split())
        if k in {"cid_pneumonia_categoria", "cid_categoria_j18_completa"}:
            estrutura = "j18"
        itens[k] = {
            "id": k,
            "pergunta": q["question"],
            "referencia": q["gold_sql"],
            "alterado": p["sql_incorreto"],
            "classe": p["classe"],
            "nivel": q["difficulty"],
            "origem": q["source"],
            "familia": familias.setdefault(estrutura, f"F{len(familias) + 1:03}"),
            "exposicao": "2026"
            if k in CBMS
            else "prompt"
            if k == "demo_mulheres_2019"
            else "",
        }
    if (
        len(itens) != 372
        or len({(p["pergunta"], p[l]) for p in itens.values() for l in LADOS}) != 744
    ):
        raise ValueError("Conjunto de desenvolvimento incompleto ou duplicado")
    return itens


def desenho(itens):
    ids = list(itens)
    random.Random(6501).shuffle(ids)
    primeiro = set(ids[:186])
    sorteio = random.Random(6504)
    repetir = {
        k
        for c in sorted(CLASSES)
        for k in sorteio.sample([i for i, p in itens.items() if p["classe"] == c], 5)
    }
    plano = {}
    for juiz, seed in zip(("helium", "sonnet"), (6502, 6503)):
        rng = random.Random(seed)
        ordem = []
        for bloco in (0, 1):
            parte = [
                (k, LADOS[int((k in primeiro) ^ bool(bloco) ^ (juiz == "sonnet"))])
                for k in itens
            ]
            rng.shuffle(parte)
            ordem += parte
        plano[juiz, "principal"] = ordem
        plano[juiz, "estabilidade"] = [
            x for x in ordem[372:] + ordem[:372] if x[0] in repetir
        ]
    return plano


def preparar(pasta, versao="6.5"):
    _, arquivo = instrumento(versao)
    if BASE.parent in pasta.resolve().parents or pasta.resolve() == BASE.parent:
        raise ValueError("Use uma pasta privada fora do repositório")
    pasta.mkdir(mode=0o700, parents=True, exist_ok=True)
    itens = pares()
    plano = desenho(itens)
    rubrica = arquivo.read_text().strip()
    hashes = {}
    for (juiz, fase), ordem in plano.items():
        arq = pasta / f"{juiz}-{fase}.jsonl"
        with arq.open("w") as f:
            for i, (k, lado) in enumerate(ordem):
                params = corpo(juiz, mensagem(rubrica, itens[k], lado))
                req = (
                    {"request": params}
                    if juiz == "helium"
                    else {"custom_id": f"q{i:04}", "params": params}
                )
                f.write(
                    json.dumps(req, ensure_ascii=False, separators=(",", ":")) + "\n"
                )
        hashes[arq.name] = sha(arq)
    with (pasta / "plano.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(
            ["id", "classe", "nivel", "origem", "familia", "exposicao", "repetir"]
        )
        rep = {k for k, _ in plano["helium", "estabilidade"]}
        for k, p in itens.items():
            writer.writerow(
                [
                    p[x]
                    for x in ("id", "classe", "nivel", "origem", "familia", "exposicao")
                ]
                + [int(k in rep)]
            )
    arquivos = [
        arquivo,
        ARQUIVO,
        BASE / "sihrd9_v31.yaml",
        BASE / "gold_v31.json",
        BASE / "piloto_641.py",
        pasta / "plano.csv",
    ]
    config = {
        "versao": versao,
        "modelos": MODELOS,
        "limite_saida": 2048,
        "esforco": "medium",
        "sementes": {
            "lados": 6501,
            "helium": 6502,
            "sonnet": 6503,
            "estabilidade": 6504,
            "bootstrap": 6505,
        },
        "sha256": {**{a.name: sha(a) for a in arquivos}, **hashes},
        "usd_milhao_batch": {"helium": [0.75, 3.75], "sonnet": [1, 5]},
    }
    (pasta / "config.json").write_text(json.dumps(config, indent=2) + "\n")
    print(
        len(itens),
        len(rep),
        len({p["familia"] for p in itens.values()}),
        Counter(p["exposicao"] for p in itens.values()),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path)
    parser.add_argument("--versao", default="6.5", choices=["6.5", "6.6"])
    args = parser.parse_args()
    preparar(args.pasta, args.versao)
