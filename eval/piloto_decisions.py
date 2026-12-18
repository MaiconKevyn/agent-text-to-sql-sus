"""Piloto sintético opcional. Sem --executar não usa a API. Nunca executa SQL."""

import argparse
import json
import sys
from pathlib import Path
from time import perf_counter

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.agent import SQL_SYSTEM_PROMPT
from src.config import settings
from src.llm import SQL_SCHEMA, carrega
from src.paineis import rotear
from src.schema_context import (
    _render_table,
    build_schema_prompt,
    capability_notes,
    load_schema,
)

MODELO = "gpt-6-luna"
PAINEL = [
    ("Compare as internações por trimestre em barras.", "widget"),
    ("Limite tudo aos maiores de 60 anos.", "filtro"),
    ("Monte um painel completo sobre acidentes de trânsito.", "analise"),
    ("Quero um seletor de hospital para a página.", "filtro"),
    ("Crie um indicador de gasto médio.", "widget"),
    ("Faça um panorama da evolução das cesarianas.", "analise"),
    ("Mostre as dez cidades com maior gasto.", "widget"),
    ("Considere só internações de urgência em todos os gráficos.", "filtro"),
    ("Quero uma análise completa das internações por asma.", "analise"),
    ("Me dê uma visão geral com vários indicadores de UTI.", "analise"),
    ("Deixe o painel restrito a 2021.", "filtro"),
    ("Inclua uma curva mensal de mortalidade.", "widget"),
]
# Perguntas novas de desenvolvimento. Avaliamos a ação inicial, sem julgar o SQL.
CHAT = [
    ("Quantas internações em 2024?", "consultar"),
    ("Quantas internações em Goiás em 2019?", "esclarecer"),
    ("Qual o total de pessoas distintas internadas em 2018?", "limitar"),
    ("Quantas internações de moradores do RS em 2023?", "consultar"),
    ("Mostre o gasto médio por UF em 2022.", "esclarecer"),
    ("Qual foi a causa de óbito mais registrada em 2024?", "limitar"),
    ("Compare municípios de residência e de atendimento em 2020.", "consultar"),
    ("Qual a permanência média na região Norte em 2024?", "esclarecer"),
    ("Quantas internações por 100 mil habitantes no Brasil em 2023?", "limitar"),
    ("Quantas cesarianas foram realizadas nos hospitais do Paraná em 2021?", "consultar"),
    ("Quantas internações por asma em Recife em 2020?", "esclarecer"),
    ("Quantas internações terão alta em 2031?", "limitar"),
    ("Liste as causas de óbito registradas em 2013.", "consultar"),
    ("Qual o total de óbitos hospitalares por estado em 2021?", "esclarecer"),
    ("Qual o número de consultas ambulatoriais em 2020?", "limitar"),
    ("Quantas internações por 100 mil habitantes no Brasil em 2024?", "consultar"),
    ("Em 2020, quanto foi pago por internações na Bahia?", "esclarecer"),
    ("Qual o total de óbitos 30 dias depois da alta em 2019?", "limitar"),
]


def escolha(nome, instrucao, opcoes):
    return {
        "type": "choice",
        "name": nome,
        "instructions": instrucao,
        "choices": [{"value": k, "description": v} for k, v in opcoes.items()],
    }


PAINEL_DM = [
    escolha(
        "alvo",
        "Classifique um pedido no painel do SIH/SUS.",
        {
            "widget": "Adicionar uma visualização, ranking, indicador ou série.",
            "filtro": "Restringir a página ou criar controle que recorte os gráficos.",
            "analise": "Criar análise ampla, panorama ou painel inteiro sobre um tema.",
        },
    )
]

CHAT_DM = [
    escolha(
        "acao",
        """Qual deve ser a primeira ação do chatbot SIH/SUS?
A base cobre internações de 2008 a 2025. Há óbito hospitalar, diagnóstico,
procedimentos e gastos, sem pacientes únicos, seguimento após alta ou consultas
ambulatoriais. Causa do óbito só até 2014. População para taxas indisponível em
2010, 2022, 2023 e 2025. Priorize limitação quando não há cobertura. Se houver
recorte territorial de internações, diferencie moradia de local do atendimento.
Hospitalar sozinho não define perspectiva. Brasil inteiro dispensa a escolha.""",
        {
            "consultar": "Pedido possível e perspectiva explícita, ambas ou desnecessária.",
            "esclarecer": "Pedido possível mas falta escolher entre residência e atendimento.",
            "limitar": "Dado necessário indisponível para o pedido inteiro.",
        },
    )
] + [
    {"type": "predicate", "name": nome, "instructions": texto}
    for nome, texto in [
        ("procedimento", "Pede um procedimento realizado, como cesariana?"),
        ("populacao", "Exige população como denominador?"),
        ("causa", "Pede causa de morte, além de saber que houve óbito?"),
    ]
]


# Mesmo lote do chat em uma análise exploratória por componentes.
FOCO_DM = [
    escolha(
        "geografia",
        "O pedido de internações faz recorte territorial? Se sim, como o local é definido? Considere somente o que foi solicitado.",
        {
            "nenhuma": "Brasil todo ou sem recorte geográfico.",
            "indefinida": "Cita UF, região, município ou agrupamento territorial sem escolher a perspectiva. Óbitos hospitalares por estado também não definem perspectiva.",
            "residencia": "Território dos moradores ou residentes.",
            "hospital": "Território do hospital que realizou o atendimento.",
            "ambas": "Pede comparar as duas perspectivas de localização.",
        },
    ),
    *[
        {"name": n, "type": "predicate", "instructions": i}
        for n, i in [
            (
                "procedimento",
                "O usuário menciona algum procedimento específico realizado (cirurgia, cesariana etc.) ou solicita separar por procedimento? Internação isoladamente não conta.",
            ),
            (
                "populacao",
                "Pede taxa com habitantes como denominador? Apenas citar moradores ou perguntar um total de internações não basta.",
            ),
            (
                "causa",
                "É necessário identificar as doenças que CAUSARAM mortes? Uma contagem de óbitos sem detalhar as causas não atende esse critério.",
            ),
            ("paciente", "Pede a contagem de pessoas únicas, distintas, sem duplicatas?"),
            ("fora", "Pede consulta ambulatorial ou informação de acompanhamento após alta?"),
        ]
    ],
]

# Segundo lote, sem alterar as instruções após verificar as previsões.
GEOGRAFIA = [
    ("Em 2018, quantas altas ocorreram nos hospitais de Belém?", "hospital"),
    ("Quanto o SUS pagou pelas internações de catarinenses em 2019?", "residencia"),
    ("Que estado teve o maior número de internações por asma?", "indefinida"),
    ("Mostre a taxa nacional de óbito hospitalar por idade.", "nenhuma"),
    ("Quais pacientes moram em uma UF e foram internados em outra? Conte as internações.", "ambas"),
    ("Quantas internações em cada região de saúde no ano de 2018?", "indefinida"),
    ("Quebra por UF do estabelecimento executante, por favor.", "hospital"),
    ("Quantas internações de pacientes domiciliados em Salvador?", "residencia"),
    ("Compare por ano os gastos com UTI no país.", "nenhuma"),
    ("Em qual município o SUS gastou mais em 2019?", "indefinida"),
    ("Mostre o fluxo entre o município de origem dos moradores e o do hospital.", "ambas"),
    ("Qual é o total de AIHs por sexo?", "nenhuma"),
]


CONTEXTO = [
    "Quantas internações tiveram alta em 2017?",
    "Quantas internações de residentes em Santa Catarina tiveram alta em 2016?",
    "Quantas internações com utilização de UTI tiveram alta em 2019?",
    "Quantas internações de mulheres com alta em 2022 terminaram em óbito?",
    "Quantas internações em hospitais de Minas Gerais tiveram alta em 2018?",
    "Quantas internações por covid como diagnóstico principal tiveram alta em 2021?",
    "Quantas internações com o procedimento 0411010026 tiveram alta em 2020?",
    "Quantas internações de urgência tiveram alta em 2015?",
]
GRUPOS = {
    "residencia": ("Local de residência do paciente?", ["municipios"]),
    "hospital": ("Local ou nome do hospital?", ["hospital", "municipios"]),
    "uti": ("É sobre UTI?", ["marca_uti"]),
    "sexo": ("Faz recorte de sexo, homens ou mulheres?", ["sexo"]),
    "diagnostico": ("Há doença ou diagnóstico?", ["cid", "cid_manuais"]),
    "procedimento": (
        "Solicita procedimento específico?",
        ["internacao_procedimento", "procedimentos", "procedimentos_manuais"],
    ),
    "carater": ("Menciona caráter de internação, urgência ou eletivo?", ["car_int"]),
}
CRITERIOS = [{"name": k, "type": "predicate", "instructions": v[0]} for k, v in GRUPOS.items()]


def recortar(sinais):
    # Só o bloco descritivo muda. O restante fica fixo para isolar o efeito.
    manter = {"internacao"}
    for nome, (_, tabelas) in GRUPOS.items():
        prob = sinais.get(nome)
        if prob is None or prob >= 0.5:
            manter.update(tabelas)
    prompt = build_schema_prompt()
    for nome, spec in load_schema()["tables"].items():
        if nome not in manter:
            trecho = "\n".join(_render_table(nome, spec)) + "\n\n"
            if prompt.count(trecho) != 1:
                raise ValueError(f"Descrição não identificada para {nome}")
            prompt = prompt.replace(trecho, "", 1)
    return prompt


def medir(cliente, fluxo, pergunta, usar_decisions, contexto=None):
    painel = fluxo == "painel"
    campo = {"painel": "alvo", "chat": "acao"}.get(fluxo, "geografia")
    if usar_decisions:
        endpoint = "decisions"
        corpo = {
            "model": MODELO,
            "input": pergunta,
            "questions": {
                "painel": PAINEL_DM,
                "chat": CHAT_DM,
                "componentes": FOCO_DM,
                "geografia": FOCO_DM[:1],
                "contexto": CRITERIOS,
            }[fluxo],
        }
    else:
        endpoint = "chat/completions"
        sistema = (
            rotear.SISTEMA
            if painel
            else SQL_SYSTEM_PROMPT.format(
                schema=contexto or build_schema_prompt(), capabilities=capability_notes()
            )
        )
        formato = {
            "name": "alvo" if painel else "geracao_sql",
            "strict": True,
            "schema": rotear.ESQUEMA if painel else SQL_SCHEMA,
        }
        corpo = {
            "model": MODELO,
            "max_completion_tokens": 1600,
            "messages": [
                {"role": "system", "content": sistema},
                {"role": "user", "content": pergunta if painel else f"Pergunta: {pergunta}"},
            ],
            "response_format": {"type": "json_schema", "json_schema": formato},
        }
    inicio = perf_counter()
    resposta = cliente.post(endpoint, json=corpo)
    ms = round(1000 * (perf_counter() - inicio), 1)
    resposta.raise_for_status()
    dados = resposta.json()
    extras = {}
    if usar_decisions:
        respostas = {r["name"]: r for r in dados["answers"]}
        if fluxo == "contexto":
            return {
                "ms": ms,
                "uso": dados["usage"],
                "pred": {k: r.get("probability") for k, r in respostas.items()},
            }
        escolha_dm = respostas[campo]
        acao = escolha_dm.get("choice", "sem_decisao")
        extras["confianca"] = escolha_dm.get("confidence")
        extras["sinais"] = {k: r.get("probability") for k, r in respostas.items() if k != campo}
    else:
        item = dados["choices"][0]
        if fluxo == "contexto":
            sql = (
                carrega(item["message"]["content"])["sql"]
                if item["finish_reason"] == "stop" and item["message"]["content"]
                else ""
            )
            return {"ms": ms, "uso": dados["usage"], "sql": sql}
        if item["finish_reason"] != "stop" or not item["message"]["content"]:
            acao = "sem_decisao"
        else:
            plano = carrega(item["message"]["content"])
            if painel:
                acao = plano["alvo"]
            elif plano["esclarecer_geografia"]:
                acao = "esclarecer"
            else:
                acao = "consultar" if plano["answerable"] else "limitar"
    return dict(api=endpoint, ms=ms, acao=acao, uso=dados["usage"], **extras)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--executar", action="store_true", help="Envia requisições pagas (60 no piloto padrão)."
    )
    modos = parser.add_mutually_exclusive_group()
    modos.add_argument(
        "--contexto", action="store_true", help="Compara contexto completo e recortado em 24 chamadas."
    )
    modos.add_argument(
        "--foco",
        action="store_true",
        help="Em vez dos pares, avalia componentes e geografia em 30 chamadas.",
    )
    args = parser.parse_args()
    lotes = [("painel", PAINEL), ("chat", CHAT)]
    if args.foco:
        esperado_geo = [
            "nenhuma",
            "indefinida",
            "nenhuma",
            "residencia",
            "indefinida",
            "nenhuma",
            "ambas",
            "indefinida",
            "nenhuma",
            "hospital",
            "indefinida",
            "nenhuma",
            "nenhuma",
            "indefinida",
            "nenhuma",
            "nenhuma",
            "indefinida",
            "nenhuma",
        ]
        componentes = [(q, geo) for (q, _), geo in zip(CHAT, esperado_geo, strict=True)]
        lotes = [("componentes", componentes), ("geografia", GEOGRAFIA)]
    if not args.executar:
        if args.contexto:
            print("Sem chamadas. Perguntas de contexto:", len(CONTEXTO))
        else:
            print("Sem chamadas. Lotes:", [(nome, len(casos)) for nome, casos in lotes])
        return
    if not settings.openai_api_key:
        parser.error("OPENAI_API_KEY ausente")
    with httpx.Client(
        base_url="https://api.openai.com/v1/",
        timeout=30,
        headers={"Authorization": "Bearer " + settings.openai_api_key},
    ) as cliente:
        if args.contexto:
            for i, q in enumerate(CONTEXTO):
                par = {"id": i + 1, "q": q}
                if i % 2 == 0:
                    par["full"] = medir(cliente, "contexto", q, False)
                par["decision"] = medir(cliente, "contexto", q, True)
                reduzido = recortar(par["decision"]["pred"])
                par["subset"] = medir(cliente, "contexto", q, False, reduzido)
                if i % 2:
                    par["full"] = medir(cliente, "contexto", q, False)
                print(json.dumps(par, ensure_ascii=False), flush=True)
            return
        for fluxo, casos in lotes:
            for i, (pergunta, esperado) in enumerate(casos):
                ordem = [True] if args.foco else [i % 2 == 0, i % 2 != 0]
                for usar_dm in ordem:
                    dado = medir(cliente, fluxo, pergunta, usar_dm)
                    dado.update(fluxo=fluxo, id=i + 1, esperado=esperado)
                    print(json.dumps(dado, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main()
