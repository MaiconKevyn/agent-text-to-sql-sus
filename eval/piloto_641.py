"""Calibração externa dos juízes. Sem --executar, só valida as consultas locais."""

import argparse
import csv
import hashlib
import json
import os
import random
import subprocess
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import httpx
import yaml
from dotenv import dotenv_values

from eval.auditoria.validar_63 import CLASSES, Database, _indicadores_pedidos, contraste
from eval.scoring import normalize

BASE = Path(__file__).parent
PARES = BASE / "pares_641.yaml"
RUBRICA = BASE / "rubrica_641.txt"
ANTERIOR = BASE / "results/etapa_641/anterior"
MODELOS = {"helium": "gemini-helium", "sonnet": "claude-sonnet-5-5"}
LADOS = ("referencia", "alterado")
ROTULOS = ["correto", "indeterminado", "multiplos", "outra", *sorted(CLASSES)]
CAMPOS = {
    "intencao": {"type": "string"},
    "trecho": {"type": "string"},
    "efeito": {"type": "string"},
    "decisao": {"type": "string", "enum": ROTULOS},
    "plausivel": {"type": "string", "enum": ["sim", "nao", "incerto", "nao_aplicavel"]},
    "justificativa_plausibilidade": {"type": "string"},
}
SCHEMA = {
    "type": "object",
    "properties": CAMPOS,
    "required": list(CAMPOS),
    "additionalProperties": False,
}
LIMITE = 2048


def carregar():
    pares = yaml.safe_load(PARES.read_text())
    if len({p["id"] for p in pares}) != 32 or Counter(p["classe"] for p in pares) != {
        c: 4 for c in CLASSES
    }:
        raise ValueError("Esperados 32 pares, quatro por classe")
    antigos = list(
        csv.DictReader(
            (ANTERIOR / "candidatos.csv").read_text(encoding="utf-8-sig").splitlines()
        )
    )
    perguntas = [p["pergunta"] for p in antigos]
    sqls = [p["sql"] for p in antigos]
    for v in ("v31", "v32"):
        for p in yaml.safe_load((BASE / f"sihrd9_{v}.yaml").read_text())["cases"]:
            perguntas.append(p["question"])
            sqls.append(p["gold_sql"])
    sqls.extend(
        p["sql_incorreto"]
        for p in yaml.safe_load((BASE / "pares_63.yaml").read_text())["casos"]
        if "sql_incorreto" in p
    )
    for novos, historico, n in [
        ([p["pergunta"] for p in pares], perguntas, 32),
        ([p[k] for p in pares for k in LADOS], sqls, 64),
    ]:

        def norm(t):
            return " ".join(normalize(t).rstrip(";").split())

        if len(set(map(norm, novos)) - set(map(norm, historico))) != n:
            raise ValueError("Repetição no piloto ou sobreposição com o histórico")
    return pares


def validar(pares):
    db = Database()
    try:
        for p in pares:
            q = p["pergunta"]
            for k in LADOS:
                db.explain(p[k], question=q, required_columns=_indicadores_pedidos(q))
            a, b = [db.run(p[k], add_limit=False).rows for k in LADOS]
            if not a or not any(x is not None for row in a for x in row):
                raise ValueError(p["id"])
            caso = {"id": p["id"], "question": q, "gold_sql": p["referencia"]}
            print(p["id"], len(a), len(b), contraste(caso, a, b))
    finally:
        db.close()


def ordem(pares, juiz, repetir=False):
    indices = list(range(32))
    random.Random(6401).shuffle(indices)
    rng = random.Random(6402 if juiz == "helium" else 6403)
    fila = []
    for bloco in range(2):
        grupo = [
            (p, LADOS[int((i in indices[:16]) ^ (juiz == "sonnet") ^ bool(bloco))])
            for i, p in enumerate(pares)
        ]
        rng.shuffle(grupo)
        fila.extend(grupo)
    if not repetir:
        return fila
    rng = random.Random(6404)
    amostra = {
        p["id"]
        for c in sorted(CLASSES)
        for p in rng.sample([p for p in pares if p["classe"] == c], 2)
    }
    return [(p, k) for p, k in fila[32:] + fila[:32] if p["id"] in amostra]


def mensagem(rubrica, p, lado):
    return f"{rubrica}\nPergunta: {p['pergunta']}\nSQL: {p[lado]}"


def interpretar(texto, sql):
    j = json.loads(texto)
    if not isinstance(j, dict) or j.keys() != CAMPOS.keys():
        raise ValueError("campos")
    for k, spec in CAMPOS.items():
        if not isinstance(j[k], str) or ("enum" in spec and j[k] not in spec["enum"]):
            raise ValueError("tipo ou enum")
    if not all(j[k].strip() for k in ("intencao", "trecho", "efeito")):
        raise ValueError("evidência vazia")
    if " ".join(j["trecho"].casefold().split()) not in " ".join(sql.casefold().split()):
        raise ValueError("trecho ausente")
    aplica = j["decisao"] not in ("correto", "indeterminado")
    if aplica != (j["plausivel"] != "nao_aplicavel") or (
        aplica and not j["justificativa_plausibilidade"].strip()
    ):
        raise ValueError("plausibilidade incompatível")
    return j


def requisicao(juiz, projeto):
    if juiz == "helium":
        token = subprocess.check_output(
            ["gcloud", "auth", "print-access-token", "--quiet", "--project=" + projeto],
            text=True,
        ).strip()
        url = f"https://aiplatform.googleapis.com/v1/projects/{projeto}/locations/global/publishers/google/models/gemini-helium:generateContent"
        return url, {"Authorization": "Bearer " + token, "X-Goog-User-Project": projeto}
    key = os.getenv("ANTHROPIC_API_KEY") or dotenv_values(BASE.parent / ".env").get(
        "ANTHROPIC_API_KEY"
    )
    if not key:
        raise ValueError("Configure ANTHROPIC_API_KEY")
    return "https://api.anthropic.com/v1/messages", {
        "x-api-key": key,
        "anthropic-version": "2023-06-01",
    }


def corpo(juiz, msg):
    if juiz == "helium":
        return {
            "contents": [{"role": "user", "parts": [{"text": msg}]}],
            "generationConfig": {
                "maxOutputTokens": LIMITE,
                "thinkingConfig": {"thinkingLevel": "MEDIUM"},
                "responseMimeType": "application/json",
                "responseJsonSchema": SCHEMA,
            },
        }
    return {
        "model": MODELOS[juiz],
        "messages": [{"role": "user", "content": msg}],
        "max_tokens": LIMITE,
        "thinking": {"type": "adaptive"},
        "output_config": {
            "effort": "medium",
            "format": {"type": "json_schema", "schema": SCHEMA},
        },
    }


def chamar(juiz, api, rubrica, item):
    p, lado = item
    url, headers = api
    payload = corpo(juiz, mensagem(rubrica, p, lado))
    r = {"par": p["id"], "lado": lado, "utc": datetime.now(timezone.utc).isoformat()}
    inicio = time.monotonic()
    try:
        res = httpx.post(url, headers=headers, json=payload, timeout=90)
        r["segundos"] = round(time.monotonic() - inicio, 4)
        res.raise_for_status()
    except httpx.HTTPError as exc:
        return {
            **r,
            "falha": type(exc).__name__,
            "status": exc.response.status_code
            if isinstance(exc, httpx.HTTPStatusError)
            else None,
        }
    b = res.json()
    if juiz == "helium":
        u = b["usageMetadata"]
        c = b.get("candidates", [{}])[0]
        entrada = u["promptTokenCount"]
        saida = u["totalTokenCount"] - entrada
        texto = "".join(
            t.get("text", "")
            for t in c.get("content", {}).get("parts", [])
            if not t.get("thought")
        )
        r.update(
            modelo=b["modelVersion"],
            fim=c.get("finishReason"),
            usd=(1.5 * entrada + 7.5 * saida) / 1e6,
        )
    else:
        u = b["usage"]
        entrada, saida = u["input_tokens"], u["output_tokens"]
        texto = "".join(t["text"] for t in b["content"] if t["type"] == "text")
        r.update(
            modelo=b["model"],
            fim=b["stop_reason"],
            usd=(2 * entrada + 10 * saida) / 1e6,
        )
    r.update(entrada=entrada, saida=saida)
    if r["modelo"] != MODELOS[juiz]:
        return {**r, "falha": "modelo inesperado"}
    if r["fim"] not in ("STOP", "end_turn"):
        return {**r, "falha": "fim inesperado"}
    try:
        r["parecer"] = interpretar(texto, p[lado])
    except ValueError as exc:
        r["falha"] = str(exc)
    return r


def executar(pares, juiz, api, rubrica, pasta):
    log = pasta / (juiz + ".jsonl")
    historico = (
        [json.loads(s) for s in log.read_text().splitlines()] if log.exists() else []
    )
    with log.open("a") as f, ThreadPoolExecutor(max_workers=5) as pool:
        for fase in ("principal", "estabilidade"):
            ordem_fase = ordem(pares, juiz, fase == "estabilidade")
            for tentativa in (1, 2):

                def pendente(item, fase=fase, tentativa=tentativa):
                    p, lado = item
                    rs = [
                        r
                        for r in historico
                        if (r["fase"], r["par"], r["lado"]) == (fase, p["id"], lado)
                    ]
                    return len(rs) == tentativa - 1 and not any(
                        "parecer" in r for r in rs
                    )

                fila = [x for x in ordem_fase if pendente(x)]
                while fila:
                    n = 1 if not historico else 5
                    grupo, fila = fila[:n], fila[n:]
                    if (
                        sum(r.get("usd", 0.04) for r in historico) + len(grupo) * 0.04
                        > 2.5
                    ):
                        raise RuntimeError(
                            "Interrompido pelo orçamento de proteção por modelo"
                        )
                    erros = []
                    for r in pool.map(
                        lambda item: chamar(juiz, api, rubrica, item), grupo
                    ):
                        r.update(fase=fase, tentativa=tentativa)
                        f.write(json.dumps(r, ensure_ascii=False) + "\n")
                        f.flush()
                        historico.append(r)
                        if (
                            r.get("status") in (400, 401, 402, 403, 404)
                            or r.get("falha") == "modelo inesperado"
                        ):
                            erros.append(r)
                    print(
                        juiz, fase, len(historico), len(fila), "pendentes", flush=True
                    )
                    if erros:
                        raise RuntimeError(erros)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executar", type=Path, metavar="DIRETORIO_PRIVADO")
    parser.add_argument("--projeto")
    args = parser.parse_args()
    pares = carregar()
    validar(pares)
    if not args.executar:
        return
    if (
        not args.projeto
        or BASE.parent in args.executar.resolve().parents
        or args.executar.resolve() == BASE.parent
    ):
        parser.error("Informe --projeto e um diretório privado fora do repositório")
    pasta = args.executar
    pasta.mkdir(mode=0o700, parents=True, exist_ok=True)
    manifesto = pasta / "config.json"
    versao = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in (PARES, RUBRICA, Path(__file__))
    }
    if manifesto.exists() and json.loads(manifesto.read_text()) != versao:
        raise ValueError("A configuração mudou, use outra pasta")
    manifesto.write_text(json.dumps(versao, indent=2) + "\n")
    rubrica = RUBRICA.read_text().strip()
    apis = {j: requisicao(j, args.projeto) for j in MODELOS}
    with ThreadPoolExecutor(max_workers=2) as pool:
        tarefas = [
            pool.submit(executar, pares, j, api, rubrica, pasta)
            for j, api in apis.items()
        ]
        for t in tarefas:
            t.result()


if __name__ == "__main__":
    main()
