"""Concilia os JSONL privados do Vertex e da Anthropic. Nunca chama modelos."""

import argparse
import json
from collections import Counter
from decimal import Decimal
from pathlib import Path

from eval.piloto_641 import MODELOS, interpretar, mensagem
from eval.resumo_641 import salvar
from eval.revisao_65 import FASES, PUBLICO, desenho, instrumento, pares, sha


def ler(path):
    with path.open() as f:
        for linha in f:
            if linha.strip():
                yield json.loads(linha)


def extrair(juiz, registro):
    if juiz == "sonnet":
        result = registro["result"]
        if result["type"] != "succeeded":
            return {"falha": result["type"]}
        m = result["message"]
        u = m["usage"]
        entrada = u["input_tokens"]
        saida = u["output_tokens"]
        cache = u.get("cache_read_input_tokens", 0)
        if u.get("cache_creation_input_tokens"):
            raise ValueError("Auditar criação inesperada de cache")
        usd = (entrada + 5 * saida + Decimal("0.05") * cache) / 10**6
        fim = m["stop_reason"]
        modelo = m["model"]
        texto = "".join(t["text"] for t in m["content"] if t["type"] == "text")
    else:
        if not registro.get("response"):
            return {"falha": "sem_resposta"}
        m = registro["response"]
        u = m["usageMetadata"]
        entrada = u["promptTokenCount"]
        saida = u["totalTokenCount"] - entrada
        cache = u.get("cachedContentTokenCount", 0)
        usd = (
            (entrada - cache) * Decimal("0.75")
            + saida * Decimal("3.75")
            + cache * Decimal("0.0375")
        ) / 10**6
        c = (m.get("candidates") or [{}])[0]
        texto = "".join(
            t.get("text", "")
            for t in c.get("content", {}).get("parts", [])
            if not t.get("thought")
        )
        fim = c.get("finishReason", "sem_candidato")
        modelo = m.get("modelVersion", "")
    if modelo and modelo != MODELOS[juiz]:
        raise ValueError(f"Versão efetiva inesperada {modelo}")
    return {
        "modelo": modelo,
        "fim": fim,
        "texto": texto,
        "entrada": entrada,
        "saida": saida,
        "cache": cache,
        "usd": format(usd, "f"),
    }


def conciliar(pasta, juiz, fase, itens, ordem, versao="6.5"):
    publico, fonte = instrumento(versao)
    tag = f"{juiz}-{fase}"
    arquivo = pasta / (tag + ".jsonl")
    config = json.loads((publico / "config.json").read_text())
    if sha(arquivo) != config["sha256"][arquivo.name]:
        raise ValueError("Entrada diferente da congelada")
    rubrica = fonte.read_text().strip()
    pedidos = list(ler(arquivo))
    posicoes = {}
    for pos, (k, lado) in enumerate(ordem):
        pedido = pedidos[pos]
        msg = mensagem(rubrica, itens[k], lado)
        enviado = (
            pedido["params"]["messages"][0]["content"]
            if juiz == "sonnet"
            else pedido["request"]["contents"][0]["parts"][0]["text"]
        )
        if msg != enviado:
            raise ValueError("A ordem ou o conteúdo da requisição não confere")
        posicoes[pedido["custom_id"] if juiz == "sonnet" else msg] = pos
    if len(posicoes) != len(ordem) or len(pedidos) != len(ordem):
        raise ValueError("Pedidos duplicados ou ausentes")
    falhos = set(range(len(ordem)))
    for tentativa in (1, 2):
        nome = tag + ("-retry" if tentativa == 2 else "")
        retorno = pasta / (nome + ".results")
        if not retorno.exists() and tentativa == 2:
            break
        recebidos = set()
        for registro in ler(retorno):
            codigo = (
                registro["custom_id"]
                if juiz == "sonnet"
                else registro["request"]["contents"][0]["parts"][0]["text"]
            )
            pos = posicoes[codigo]
            if pos in recebidos or pos not in falhos:
                raise ValueError("Duplicação ou nova avaliação de parecer válido")
            recebidos.add(pos)
            k, lado = ordem[pos]
            r = {
                "id": k,
                "lado": lado,
                "juiz": juiz,
                "fase": fase,
                "tentativa": tentativa,
                **extrair(juiz, registro),
            }
            texto = r.pop("texto", "")
            if "falha" not in r:
                if r["fim"] not in ("STOP", "end_turn"):
                    r["falha"] = "fim_invalido"
                else:
                    try:
                        r["parecer"] = interpretar(texto, itens[k][lado])
                        falhos.remove(pos)
                    except json.JSONDecodeError:
                        r["falha"] = "json_invalido"
                    except ValueError as e:
                        r["falha"] = str(e)
            yield r
        if falhos - recebidos:
            raise ValueError(f"{nome} sem todos os registros. Verificar a exportação.")
        if not falhos:
            break
        if tentativa == 1:
            with (pasta / (tag + "-retry.jsonl")).open("w") as f:
                for pos in sorted(falhos):
                    f.write(json.dumps(pedidos[pos], ensure_ascii=False) + "\n")


def exportar(pasta, destino, versao="6.5"):
    if (
        destino.resolve()
        == instrumento("6.6" if versao == "6.5" else "6.5")[0].resolve()
    ):
        raise ValueError("Destino de outra versão")
    if PUBLICO.parents[2] in (pasta.resolve(), *pasta.resolve().parents):
        raise ValueError("Guarde as respostas fora do repositório")
    itens = pares()
    plano = desenho(itens)
    rows = []
    for juiz in MODELOS:
        for fase in FASES:
            lote = list(conciliar(pasta, juiz, fase, itens, plano[juiz, fase], versao))
            print(juiz, fase, len(lote), Counter(r.get("falha", "ok") for r in lote))
            rows += lote
    (pasta / "pareceres-privados.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    )
    campos = [
        "id",
        "lado",
        "juiz",
        "fase",
        "tentativa",
        "modelo",
        "fim",
        "entrada",
        "saida",
        "cache",
        "usd",
        "falha",
    ]
    publicos = [
        {
            **{k: r.get(k, "") for k in campos},
            **{k: r.get("parecer", {}).get(k, "") for k in ("decisao", "plausivel")},
        }
        for r in rows
    ]
    destino.mkdir(parents=True, exist_ok=True)
    salvar(destino / "pareceres.csv", publicos)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pasta", type=Path)
    parser.add_argument("destino", type=Path)
    parser.add_argument("--versao", default="6.5", choices=["6.5", "6.6"])
    args = parser.parse_args()
    exportar(args.pasta, args.destino, args.versao)
