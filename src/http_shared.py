"""Recursos usados por mais de um roteador HTTP."""

import json
from threading import Lock

from .agent import TextToSQLAgent, Turn

_agent: TextToSQLAgent | None = None
_lock = Lock()


def agente() -> TextToSQLAgent:
    """Compartilha uma conexão mesmo com primeiras requisições simultâneas."""
    global _agent
    with _lock:
        if _agent is None:
            _agent = TextToSQLAgent()
        return _agent


def historico(history: str | None) -> list[Turn]:
    if not history:
        return []
    try:
        return [
            Turn(h["question"], h.get("sql"), h.get("clarifyGeography") is True)
            for h in json.loads(history)
            if h.get("question")
        ]
    except (ValueError, TypeError, AttributeError):
        return []  # Um histórico malformado não impede a pergunta.


def sse(evento: dict) -> str:
    return f"data: {json.dumps(evento, ensure_ascii=False)}\n\n"
