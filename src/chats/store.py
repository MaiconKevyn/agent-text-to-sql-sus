"""Conversas salvas em disco. As garantias vêm de `src/storage.py`."""

from __future__ import annotations

from pathlib import Path

from ..config import settings
from ..storage import DocumentoInexistente, Documentos
from .models import Chat, Rodada


class ChatInexistente(DocumentoInexistente):
    pass


class Conversas(Documentos[Chat]):
    def __init__(self, raiz: str | Path | None = None):
        super().__init__(raiz or settings.chats_dir, "chat", Chat.de_json, ChatInexistente)

    def criar(self) -> Chat:
        return self.salvar(Chat())

    def acrescentar(self, id_: str, rodada: Rodada) -> Chat:
        """Salva uma rodada assim que ela termina.

        Incremental e não ao fechar: quem fecha a aba não avisa antes, e é
        justamente aí que a conversa se perderia.
        """
        with self.editar(id_) as chat:
            chat.acrescenta(rodada)
        return chat
