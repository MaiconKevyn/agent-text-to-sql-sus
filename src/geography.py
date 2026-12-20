"""Esclarecimento geográfico e recuperação do pedido nos turnos seguintes."""

import re

from .llm import decide
from .value_linker import strip_accents

HISTORY_TURNS = 3

QUESTION = {
    "name": "geografia",
    "type": "choice",
    "instructions": (
        "Consulta de internações SIH/SUS. Falta escolher entre residência do paciente "
        "e endereço do hospital? Ano de alta ou entrada não define o local."
    ),
    "choices": [
        {
            "value": "esclarecer",
            "description": "Recorte ou agrupamento territorial possível e ambíguo, sem perspectiva escolhida.",
        },
        {
            "value": "seguir",
            "description": "Perspectiva explícita, ambas, sem recorte territorial, cadastro ou dado indisponível.",
        },
    ],
}


def should_clarify(mode: str, question: str, hints: str) -> bool:
    if mode == "current":
        return False
    if mode not in ("local", "decisions"):
        raise ValueError(f"Modo geográfico inválido: {mode}")

    text = strip_accents(question.casefold())
    if not re.search(
        r"\b(internacoes|internacao|altas?|obitos?|aihs?|mortalidade)\b", text
    ):
        return False
    if any(
        not 2008 <= int(year) <= 2025
        for year in re.findall(r"\b(?:19|20)\d{2}\b", text)
    ):
        return False
    # Perspectiva já escolhida ou pedido que precisa de avaliação de cobertura.
    if re.search(
        r"\b(resid\w*|moram?|morad\w*|vivem?|viviam?|domicil\w*|hospita(?:l|is)|atend\w*|estabelecimentos?|"
        r"pacientes? (?:de|da|do)|local da internacao|populacao|realizad\w*|ocorr\w*|feitas?|internad\w*|"
        r"munic_res|munic_mov|cnes|ambas|previ\w*|proje\w*|reintern\w*|"
        r"sem (?:dividir|separar|agrupar)|estado de saude|unicos?|cpf|apos a alta|"
        r"causa (?:da|de) morte|cid_morte|leitos disponiveis|renda|exames?|"
        r"nominal|cadastro|cadastrad\w*|mortalidade infantil|localizad\w*|prestad\w*)\b",
        text,
    ):
        return False

    territory = re.search(
        r"\b(municipios?|cidades?|ufs?|estados?|regiao|regioes|capitais|nordeste|"
        r"norte|sul|sudeste|centro[- ]oeste)\b",
        text,
    ) or re.search(
        r"\b(AC|AL|AP|AM|BA|CE|DF|ES|GO|MA|MT|MS|MG|PA|PB|PR|PE|PI|RJ|RN|RS|RO|RR|SC|SP|SE|TO)\b",
        question,
    )
    if not territory:
        # O vínculo normaliza termos comuns (março/Marco, passagem/Passagem).
        # Só antecipe pelo nome próprio quando a grafia do cadastro for preservada.
        names = re.findall(r"^  \d{6} = (.+?) / [A-Z]{2}$", hints, re.M)
        if not any(
            re.search(r"\b(?i:em|na|no|de|entre|e) " + re.escape(n) + r"\b", question)
            for n in names
        ):
            return False
    return mode == "local" or decide(question, QUESTION, 0.65) == "esclarecer"


def _choice(text: str) -> str | None:
    text = strip_accents(text.lower()).strip(" .!?")
    text = re.sub(r"^(?:e )?(?:pelo |pela |por |o |a )?(?:local (?:de |do |da ))?", "", text)
    if re.fullmatch(r"(?:municipio do )?hospital|internacao|atendimento", text):
        return "MUNIC_MOV"
    if re.fullmatch(r"(?:municipio de )?residencia(?: do paciente)?|domicilio(?: do paciente)?", text):
        return "MUNIC_RES"
    return None


def resolve_geography(question, history):
    """Recupera o pedido pendente só para uma escolha ou troca simples de ano."""
    if not history:
        return question, None
    column = _choice(question)
    history = history[-HISTORY_TURNS:]
    previous = history[-1]
    if column and previous.clarify_geography:
        return previous.question, column

    year = re.fullmatch(r"(?:e )?(?:em )?((?:19|20)\d{2})", question.lower().strip(" .!?"))
    if not previous.sql or not (year or column):
        return question, None
    base, prior = resolve_geography(previous.question, history[:-1])
    if not prior:
        return question, None
    if year:
        if len(re.findall(r"\b(?:19|20)\d{2}\b", base)) != 1:
            return question, None
        base = re.sub(r"\b(?:19|20)\d{2}\b", year[1], base)
    return base, column or prior


def contextual_question(question, history):
    base, column = resolve_geography(question, history)
    if not column:
        return question
    place = (
        "município do hospital (CNES → hospital.MUNIC_MOV)"
        if column == "MUNIC_MOV"
        else "residência do paciente (MUNIC_RES)"
    )
    return (
        f"{base}\nPerspectiva confirmada: {place}. "
        "Mantenha os filtros e a granularidade do pedido original. "
        "A escolha da perspectiva não pede uma divisão por município."
    )
