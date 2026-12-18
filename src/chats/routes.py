"""Rotas HTTP de conversas salvas. A geração da resposta permanece em /api/ask."""

from fastapi import APIRouter, Body
from fastapi.responses import JSONResponse

from . import ChatInexistente, Conversas, Rodada

router = APIRouter()
conversas = Conversas()


@router.get("/api/chats")
def listar_chats() -> JSONResponse:
    return JSONResponse([c.para_json(com_rodadas=False) for c in conversas.listar()])


@router.post("/api/chats")
def criar_chat() -> JSONResponse:
    return JSONResponse(conversas.criar().para_json(), status_code=201)


@router.get("/api/chats/{chat_id}")
def ler_chat(chat_id: str) -> JSONResponse:
    try:
        return JSONResponse(conversas.ler(chat_id).para_json())
    except ChatInexistente:
        return JSONResponse({"error": "Conversa não encontrada."}, status_code=404)


@router.post("/api/chats/{chat_id}/turns")
def acrescentar_rodada(chat_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Salva uma rodada assim que ela termina.

    Incremental e não ao fechar a aba: quem fecha não avisa antes, e é
    justamente aí que a conversa se perderia.
    """
    try:
        chat = conversas.acrescentar(chat_id, Rodada.de_json(corpo))
        return JSONResponse(chat.para_json(com_rodadas=False), status_code=201)
    except ChatInexistente:
        return JSONResponse({"error": "Conversa não encontrada."}, status_code=404)


@router.delete("/api/chats/{chat_id}")
def apagar_chat(chat_id: str) -> JSONResponse:
    conversas.apagar(chat_id)
    return JSONResponse({"ok": True})
