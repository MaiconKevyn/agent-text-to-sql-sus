"""Armazenamento de documentos em JSON, um arquivo por documento.

Extraído de `themes/store.py` quando os chats passaram a precisar do mesmo
mecanismo. O que se repete entre tema e chat não é o modelo — são as garantias:

  ESCRITA ATÔMICA. O documento é reescrito inteiro a cada mudança; uma
  interrupção no meio de um `write` deixaria o arquivo truncado e o trabalho
  perdido. Escreve-se ao lado e troca-se com `os.replace`.

  ID CONFERIDO. O id vem do cliente e vira caminho de arquivo. Sem a conferência,
  "../../etc/passwd" é um caminho válido.

O modelo de cada documento fica com quem o usa; aqui só entram as garantias.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
import json
import os
import re
import tempfile
import threading
from pathlib import Path
from typing import Generic, Protocol, TypeVar


class Documento(Protocol):
    id: str
    atualizado_em: str

    def toca(self) -> None: ...
    def para_json(self) -> dict: ...


T = TypeVar("T", bound=Documento)


class DocumentoInexistente(KeyError):
    pass


class Documentos(Generic[T]):
    """Documentos JSON em disco, um arquivo por documento.

    `prefixo` separa os tipos e valida o id: um id de tema nunca abre um chat.
    """

    def __init__(
        self,
        raiz: str | Path,
        prefixo: str,
        de_json: Callable[[dict], T],
        inexistente: type[DocumentoInexistente] = DocumentoInexistente,
    ):
        self.raiz = Path(raiz)
        self.raiz.mkdir(parents=True, exist_ok=True)
        self.prefixo = prefixo
        self._padrao = re.compile(rf"{re.escape(prefixo)}_[0-9a-f]{{12}}")
        self._de_json = de_json
        self._inexistente = inexistente
        self._lock = threading.Lock()

    def _caminho(self, id_: str) -> Path:
        if not self._padrao.fullmatch(id_):
            raise self._inexistente(id_)
        return self.raiz / f"{id_}.json"

    def ler(self, id_: str) -> T:
        try:
            dados = self._caminho(id_).read_text(encoding="utf-8")
        except FileNotFoundError as exc:
            raise self._inexistente(id_) from exc
        return self._de_json(json.loads(dados))

    def listar(self) -> list[T]:
        """Todos os documentos, do mais recente para o mais antigo."""
        saida: list[T] = []
        for caminho in self.raiz.glob(f"{self.prefixo}_*.json"):
            try:
                saida.append(self._de_json(json.loads(caminho.read_text(encoding="utf-8"))))
            except (json.JSONDecodeError, OSError):
                # Um arquivo corrompido não derruba a listagem inteira.
                continue
        return sorted(saida, key=lambda doc: doc.atualizado_em, reverse=True)

    def salvar(self, doc: T) -> T:
        """Grava um documento inteiro. Para alterações parciais use editar."""
        with self._lock:
            self._gravar(doc)
        return doc

    @contextmanager
    def editar(self, id_: str) -> Iterator[T]:
        """Lê, modifica e substitui sob a mesma trava por instância.

        Só para alterações locais curtas. SQL e inferência ficam fora do bloco.
        Em caso de exceção o documento em disco continua intacto.
        """
        with self._lock:
            doc = self.ler(id_)
            yield doc
            if doc.id != id_:
                raise ValueError("A edição não pode mudar o id do documento.")
            doc.toca()
            self._gravar(doc)

    def _gravar(self, doc: T) -> None:
        caminho = self._caminho(doc.id)
        dados = json.dumps(doc.para_json(), ensure_ascii=False, indent=1)
        fd, temporario = tempfile.mkstemp(dir=self.raiz, suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(dados)
            os.replace(temporario, caminho)
        except BaseException:
            Path(temporario).unlink(missing_ok=True)
            raise

    def apagar(self, id_: str) -> None:
        with self._lock:
            try:
                self._caminho(id_).unlink(missing_ok=True)
            except DocumentoInexistente:
                pass
