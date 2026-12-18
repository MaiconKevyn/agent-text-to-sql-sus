"""API HTTP do agente.

    .venv/bin/uvicorn src.api:app --reload --port 8000

Rotas:
    GET  /api/health          estado do banco e do modelo
    GET  /api/schema          estrutura do banco, para o explorador
    GET  /api/concept?term=…  os códigos que um termo significa nesta base
    POST /api/concept/count   reconta quando o usuário muda a seleção
    GET  /api/ask?q=…         eventos do agente via SSE
    GET  /api/investigate?q=… investigação com várias consultas, via SSE

O SSE usa GET porque `EventSource` no navegador só faz GET. Cada evento é uma
linha `data: {...}` com o mesmo formato que o frontend já consome — o contrato
está em `frontend/src/lib/types.ts` (`StreamEvent`).
"""
from __future__ import annotations

import functools
import logging
from collections.abc import Iterator

import yaml
from fastapi import Body, FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse

from . import concepts, websearch
from .chats import ChatInexistente, Conversas, Rodada as RodadaChat
from .config import settings
from .http_shared import agente, historico, sse
from .investigation import Investigador
from .paineis.routes import router as dashboards
from .storage import DocumentoInexistente
from .themes.routes import router as themes

app = FastAPI(
    title="Consulta SIH/SUS",
    description="Perguntas em português sobre 211 milhões de internações do SUS.",
    version="1.0.0",
)

# ORDEM IMPORTA: este middleware é registrado ANTES do CORS, e `add_middleware`
# empilha do último para o primeiro — então o CORS fica POR FORA dele, e a
# resposta de erro daqui passa pelo CORS na saída.
#
# Sem isso, uma exceção não tratada sobe até a camada de erro do Starlette, que
# é a mais externa de todas: o 500 sai sem `access-control-allow-origin`, o
# navegador o bloqueia antes de o código ler o status, e a interface reporta
# "Failed to fetch". O sintoma aponta para rede quando a causa é uma linha de
# Python — foi assim que um painel salvo em formato antigo virou "backend fora
# do ar" na tela.
@app.middleware("http")
async def erro_com_cors(request: Request, chamar):
    try:
        return await chamar(request)
    except Exception as exc:  # noqa: BLE001
        logging.exception("erro não tratado em %s %s", request.method, request.url.path)
        # O texto vai junto: é ferramenta de análise rodando local, e esconder a
        # causa aqui custa mais do que expõe.
        return JSONResponse(
            {"error": f"{type(exc).__name__}: {exc}"[:500], "path": request.url.path},
            status_code=500,
        )


# O Vite serve em 5173; as portas alternativas cobrem o caso de a principal
# estar ocupada.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):(5173|5174|5175|4173)",
    # PATCH está aqui porque o ajuste de aparência do widget e o renomear do
    # painel o usam. Sem ele o preflight falha e a tela reporta "Failed to
    # fetch" — o mesmo sintoma de rede para uma causa que não é rede.
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["*"],
)


@app.exception_handler(DocumentoInexistente)
async def documento_removido(request: Request, exc: DocumentoInexistente):
    return JSONResponse({"error": "O item não existe mais."}, status_code=404)


conversas = Conversas()


@functools.cache
def investigador() -> Investigador:
    return Investigador(agente())


@app.get("/api/health")
def health() -> JSONResponse:
    try:
        n = agente().db.run("SELECT count(*) FROM internacao", add_limit=False).rows[0][0]
        return JSONResponse(
            {
                "ok": True,
                "internacoes": n,
                "model": settings.sql_model,
                "database": agente().db.path.rsplit("/", 1)[-1],
            }
        )
    except Exception as exc:  # noqa: BLE001
        return JSONResponse({"ok": False, "error": str(exc)}, status_code=503)


@functools.lru_cache(maxsize=1)
def _schema_payload() -> dict:
    """Monta a estrutura do banco a partir do dicionário curado + contagens reais.

    Em cache: o conteúdo só muda se o YAML ou o banco mudarem, e ambos são
    estáticos durante a execução do servidor.
    """
    db = agente().db
    doc = yaml.safe_load(open(settings.schema_file, encoding="utf-8"))
    proibidas = set(doc["forbidden_tables"])

    def colunas_do_banco(nome: str) -> list[dict]:
        try:
            r = db.run(
                "SELECT column_name, data_type FROM information_schema.columns "
                f"WHERE table_schema='main' AND table_name='{nome}' ORDER BY ordinal_position",
                validate=False,
                add_limit=False,
            )
            return [{"name": c, "type": t, "desc": ""} for c, t in r.rows]
        except Exception:
            return []

    def linhas(nome: str, padrao: int = 0) -> int:
        try:
            return int(db.run(f'SELECT count(*) FROM "{nome}"', validate=False, add_limit=False).rows[0][0])
        except Exception:
            return padrao

    tabelas = []
    for nome, spec in doc["tables"].items():
        cols = [
            {"name": c, "type": m.get("type", ""), "desc": m.get("desc", "")}
            if isinstance(m, dict)
            else {"name": c, "type": "", "desc": str(m)}
            for c, m in (spec.get("columns") or {}).items()
        ]
        if not cols:
            cols = colunas_do_banco(nome)
        n = linhas(nome, spec.get("rows", 0))
        tabelas.append(
            {
                "name": nome,
                "role": spec.get("role", "dimensao"),
                "rows": n,
                "description": (spec.get("description") or spec.get("grain") or "").strip(),
                "caveat": (spec.get("caveat") or "").strip() or None,
                "empty": n == 0,
                "forbidden": nome in proibidas,
                "columns": cols,
                "domain": {str(k): v for k, v in spec["values"].items()} if spec.get("values") else None,
            }
        )

    for nome, motivo in doc.get("forbidden_tables", {}).items():
        if any(t["name"] == nome for t in tabelas):
            continue
        n = linhas(nome)
        tabelas.append(
            {
                "name": nome,
                "role": "indisponivel",
                "rows": n,
                "description": motivo,
                "caveat": None,
                "empty": n == 0,
                "forbidden": nome in proibidas,
                "columns": colunas_do_banco(nome),
                "domain": None,
            }
        )

    tabelas.sort(key=lambda t: (t["role"] != "fato", -t["rows"]))
    return {
        "tables": tabelas,
        "rules": [
            {"id": r["id"], "severity": r["severity"], "text": r["text"].strip()}
            for r in doc["rules"]
        ],
        "period": doc["database"]["period"].strip(),
        "grain": doc["database"]["grain"].strip(),
    }


@app.get("/api/schema")
def schema() -> JSONResponse:
    return JSONResponse(_schema_payload())


@app.get("/api/concept")
def concept(
    term: str = Query(..., min_length=3, max_length=60, description="Termo clínico"),
) -> JSONResponse:
    """Resolve um termo nos códigos que ele significa nesta base.

    Existe porque o agente erra a DEFINIÇÃO com mais frequência do que erra SQL,
    e o erro de definição sai plausível: "covid" em U07 devolve zero, "parto" em
    um único procedimento perde 1,19 milhão de partos.
    """
    return JSONResponse(concepts.para_json(concepts.resolve(agente().db, term)))


@app.post("/api/concept/count")
def concept_count(selecao: list[dict] = Body(..., embed=False)) -> JSONResponse:
    """Reconta ao vivo quando o usuário muda a seleção.

    Sem isto o painel teria de SOMAR os candidatos marcados — e somar
    procedimento com diagnóstico conta a mesma internação duas vezes: para
    "parto" a soma dá 43.564.593 onde a união é 25.010.349. O número mostrado
    tem de vir de uma contagem, sempre.
    """
    total = concepts.contar(agente().db, concepts.de_json(selecao))
    return JSONResponse({"total": total})


# ---- busca em fontes confiáveis -------------------------------------------


@app.get("/api/search")
def buscar(
    q: str = Query(..., min_length=3, max_length=300, description="O que procurar"),
) -> JSONResponse:
    """Busca restrita à lista branca e devolve CANDIDATOS, não respostas.

    A escolha é humana: o candidato escolhido preenche o mesmo formulário de
    fonte externa que já existe, com o trecho literal e a URL. Nada daqui entra
    no prompt que gera SQL — a barreira está em themes/contexto.py.
    """
    try:
        return JSONResponse(websearch.buscar(q).para_json())
    except websearch.BuscaIndisponivel as exc:
        # 503 e não 500: a busca é um extra: sem ela o resto do produto funciona.
        return JSONResponse({"error": str(exc)}, status_code=503)


@app.get("/api/search/status")
def status_busca() -> JSONResponse:
    """Se a interface deve oferecer a busca, e em quais domínios."""
    return JSONResponse(
        {"available": websearch.disponivel(), "domains": websearch.dominios_ativos()}
    )


# ---- conversas salvas -----------------------------------------------------
#
# O chat é RASCUNHO: salvo para você poder voltar, não para acumular. Quem fecha
# a aba sem querer deixou de perder a conversa — só isso. A conversa salva NÃO
# vira contexto de outra conversa; essa propriedade é do tema.


@app.get("/api/chats")
def listar_chats() -> JSONResponse:
    return JSONResponse([c.para_json(com_rodadas=False) for c in conversas.listar()])


@app.post("/api/chats")
def criar_chat() -> JSONResponse:
    return JSONResponse(conversas.criar().para_json(), status_code=201)


@app.get("/api/chats/{chat_id}")
def ler_chat(chat_id: str) -> JSONResponse:
    try:
        return JSONResponse(conversas.ler(chat_id).para_json())
    except ChatInexistente:
        return JSONResponse({"error": "Conversa não encontrada."}, status_code=404)


@app.post("/api/chats/{chat_id}/turns")
def acrescentar_rodada(chat_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Salva uma rodada assim que ela termina.

    Incremental e não ao fechar a aba: quem fecha não avisa antes, e é
    justamente aí que a conversa se perderia.
    """
    try:
        chat = conversas.acrescentar(chat_id, RodadaChat.de_json(corpo))
        return JSONResponse(chat.para_json(com_rodadas=False), status_code=201)
    except ChatInexistente:
        return JSONResponse({"error": "Conversa não encontrada."}, status_code=404)


@app.delete("/api/chats/{chat_id}")
def apagar_chat(chat_id: str) -> JSONResponse:
    conversas.apagar(chat_id)
    return JSONResponse({"ok": True})


app.include_router(themes)
app.include_router(dashboards)


@app.get("/api/investigate")
def investigate(
    q: str = Query(..., min_length=8, max_length=2000, description="Pergunta de investigação"),
) -> StreamingResponse:
    """Investigação com várias consultas. Leva minutos — daí o SSE.

    Endpoint separado do /api/ask de propósito: uma investigação custa 7-9
    chamadas de LLM e varre 211 milhões de linhas várias vezes. É um modo que o
    usuário escolhe sabendo que vai esperar, nunca o caminho padrão.
    """

    def fluxo() -> Iterator[str]:
        try:
            for evento in investigador().investigar_stream(q):
                yield sse(evento)
        except Exception as exc:  # noqa: BLE001
            yield sse({"type": "failure", "message": f"Erro inesperado no servidor: {exc}"})
            yield sse({"type": "done"})

    return StreamingResponse(
        fluxo(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/ask")
def ask(
    q: str = Query(..., min_length=2, max_length=2000, description="Pergunta em português"),
    history: str | None = Query(
        None, description="JSON com as rodadas anteriores: [{question, sql}]"
    ),
) -> StreamingResponse:
    turnos = historico(history)

    def fluxo() -> Iterator[str]:
        try:
            for evento in agente().ask_stream(q, turnos):
                yield sse(evento)
        except Exception as exc:  # noqa: BLE001
            yield sse(
                {
                    "type": "failure",
                    "kind": "rede",
                    "message": f"Erro inesperado no servidor: {exc}",
                }
            )
            yield sse({"type": "done"})

    return StreamingResponse(
        fluxo(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "Connection": "keep-alive",
            # Impede buffering se houver um proxy na frente; sem isso o
            # streaming chega todo de uma vez.
            "X-Accel-Buffering": "no",
        },
    )
