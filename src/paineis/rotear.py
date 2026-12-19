"""Um pedido do painel é um filtro, um widget, ou uma análise inteira.

Sem este passo, a caixa da tela precisaria de três botões e a pessoa teria de
saber de antemão em qual categoria o pedido dela cai. "Quero ver só mulheres" é
filtro; "quero um gráfico por sexo" é widget; a fronteira é sutil e não é
trabalho de quem usa.

Por padrão, Decisions classifica o pedido. Em caso de dúvida ou falha,
o gerador recebe o pedido original.
"""

from __future__ import annotations

from time import perf_counter
from typing import Any, Literal

from .. import telemetry

from ..config import settings
from ..llm import client, complete

Alvo = Literal["widget", "filtro", "analise"]

ESQUEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["alvo", "motivo"],
    "properties": {
        "alvo": {"type": "string", "enum": ["widget", "filtro", "analise"]},
        "motivo": {"type": "string", "description": "Meia frase, para a interface."},
    },
}

SISTEMA = """Você classifica um pedido feito na caixa de um painel de dados.

"widget" — a pessoa quer VER UMA coisa nova: um gráfico, uma série, um total, um
ranking, um indicador. Ex.: "óbitos por ano", "mostre um gráfico de internações
por região", "quero o total de partos".

"filtro" — a pessoa quer RECORTAR o que já está na tela, e o recorte vale para
todos os gráficos de uma vez. Ex.: "adicione um filtro por sexo", "quero poder
escolher a faixa etária", "filtre por diagnóstico", "quero ver só o RS".

"analise" — a pessoa quer o PAINEL INTEIRO sobre um assunto, e não sabe (nem
deveria precisar saber) quais mostradores ele tem. Ex.: "crie uma análise
completa sobre óbitos de covid", "monte um dashboard sobre AVC", "quero
entender a mortalidade materna", "análise de internações por câncer no Sul".

As duas pistas de "analise" são pedir um CONJUNTO ("análise", "dashboard
completo", "panorama", "estudo") e nomear um ASSUNTO em vez de um recorte.
"Internações por UF" nomeia um recorte e é widget; "análise das internações por
UF" pede o conjunto e é analise.

A pista mais confiável entre widget e filtro não é a palavra "filtro": é se o
pedido acrescenta uma LEITURA (widget) ou um CONTROLE que recorta as leituras
existentes (filtro). "Quero ver só mulheres" é filtro mesmo sem dizer a palavra;
"um gráfico por sexo" é widget mesmo falando de sexo.

Na dúvida, responda "widget": um gráfico a mais é reversível com um clique, um
filtro criado sem querer muda o painel inteiro, e uma análise dispara uma dúzia
de consultas sobre mais de 211 milhões de linhas."""


CONFIANCA_MINIMA = 0.65
MOTIVOS = {
    "widget": "Adicionar uma visualização ou um indicador ao painel.",
    "filtro": "Recortar os dados de visualizações existentes.",
    "analise": "Planejar um conjunto de visualizações sobre o tema.",
}
PERGUNTA = {
    "type": "choice",
    "name": "alvo",
    "instructions": "Classifique um pedido no painel do SIH/SUS.",
    "choices": [
        {
            "value": "widget",
            "description": "Adicionar uma visualização, ranking, indicador ou série.",
        },
        {
            "value": "filtro",
            "description": "Restringir a página ou criar controle que recorte os gráficos.",
        },
        {
            "value": "analise",
            "description": "Criar análise ampla, panorama ou painel inteiro sobre um tema.",
        },
    ],
}


def _decidir(pedido: str) -> Alvo | None:
    inicio = perf_counter()
    dados = {}
    alvo = confianca = None
    try:
        dados = (
            client()
            .with_options(timeout=2.0, max_retries=0)
            .post(
                "/decisions",
                cast_to=dict[str, Any],
                body={"model": "gpt-6-luna", "input": pedido, "questions": [PERGUNTA]},
            )
        )
        (resposta,) = dados["answers"]
        if resposta["name"] != "alvo" or resposta["type"] != "choice":
            return None
        if resposta["choice"] not in MOTIVOS:
            return None
        valor = resposta["confidence"]
        if type(valor) not in (float, int) or not 0 <= valor <= 1:
            return None
        alvo, confianca = resposta["choice"], valor
        return alvo if confianca >= CONFIANCA_MINIMA else None
    except Exception:
        return None
    finally:
        if telemetry.collecting():
            telemetry.record_decision(dados, inicio, alvo, confianca)


def rotear(pedido: str, *, usar_decisions: bool | None = None) -> tuple[Alvo, str]:
    if usar_decisions is None:
        usar_decisions = settings.dashboard_decisions
    if usar_decisions:
        alvo = _decidir(pedido)
        if alvo is not None:
            return alvo, MOTIVOS[alvo]
    return _rotear_chat(pedido)


def _rotear_chat(pedido: str) -> tuple[Alvo, str]:
    """Devolve para onde o pedido vai. Qualquer falha vira `widget`."""
    try:
        bruto = complete(
            model=settings.sql_model,
            system=SISTEMA,
            messages=[{"role": "user", "content": pedido}],
            schema=ESQUEMA,
            schema_name="alvo",
            reasoning_effort="minimal",
        )
    except Exception:  # noqa: BLE001
        return "widget", ""
    assert isinstance(bruto, dict)
    alvo = (
        bruto.get("alvo")
        if bruto.get("alvo") in ("widget", "filtro", "analise")
        else "widget"
    )
    return alvo, str(bruto.get("motivo") or "")[:160]  # type: ignore[return-value]
