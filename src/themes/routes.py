"""Rotas HTTP dos temas de investigação."""
from __future__ import annotations

from collections.abc import Iterator

from fastapi import APIRouter, Body, Query
from fastapi.responses import JSONResponse, StreamingResponse

from .. import roteador, websearch
from ..http_shared import agente, historico, sse
from . import (
    Armazem,
    Bloco,
    Definicao,
    TemaInexistente,
    contexto as ctx_tema,
    indice as ind_tema,
    resposta as resposta_tema,
)

router = APIRouter()
armazem = Armazem()


@router.get("/api/themes")
def listar_temas() -> JSONResponse:
    """Só os metadados: a lista não precisa carregar as tabelas de cada bloco."""
    return JSONResponse([t.para_json(com_blocos=False) for t in armazem.listar()])


@router.post("/api/themes")
def criar_tema(corpo: dict = Body(default_factory=dict)) -> JSONResponse:
    tema = armazem.criar(
        titulo=str(corpo.get("title") or ""), descricao=str(corpo.get("description") or "")
    )
    return JSONResponse(tema.para_json(), status_code=201)


@router.get("/api/themes/{tema_id}")
def ler_tema(tema_id: str) -> JSONResponse:
    try:
        return JSONResponse(armazem.ler(tema_id).para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)


@router.post("/api/themes/{tema_id}/rename")
def renomear_tema(tema_id: str, corpo: dict = Body(...)) -> JSONResponse:
    try:
        tema = armazem.renomear(
            tema_id, str(corpo.get("title") or ""), corpo.get("description")
        )
        return JSONResponse(tema.para_json(com_blocos=False))
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)


@router.delete("/api/themes/{tema_id}")
def apagar_tema(tema_id: str) -> JSONResponse:
    armazem.apagar(tema_id)
    return JSONResponse({"ok": True})


@router.post("/api/themes/{tema_id}/blocks")
def fixar_bloco(tema_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Fixa um bloco vindo do chat ou de um relatório de investigação."""
    try:
        tema = armazem.fixar(tema_id, Bloco.de_json(corpo))
        return JSONResponse(tema.para_json(), status_code=201)
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)


@router.delete("/api/themes/{tema_id}/blocks/{bloco_id}")
def desafixar_bloco(tema_id: str, bloco_id: str) -> JSONResponse:
    try:
        return JSONResponse(armazem.desafixar(tema_id, bloco_id).para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.post("/api/themes/{tema_id}/blocks/{bloco_id}/note")
def anotar_bloco(tema_id: str, bloco_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """A anotação é o que transforma uma coleção de consultas numa investigação."""
    try:
        tema = armazem.anotar(tema_id, bloco_id, str(corpo.get("note") or ""))
        return JSONResponse(tema.para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.post("/api/themes/{tema_id}/questions")
def criar_pergunta(tema_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Uma pergunta de trabalho do tema — objeto, não turno de conversa."""
    texto = str(corpo.get("text") or "").strip()
    if len(texto) < 5:
        return JSONResponse({"error": "Pergunta muito curta."}, status_code=400)
    try:
        tema, p = armazem.criar_pergunta(tema_id, texto, str(corpo.get("thread") or ""))
        return JSONResponse({"theme": tema.para_json(), "questionId": p.id})
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)


@router.post("/api/themes/{tema_id}/questions/{pergunta_id}/answer")
def responder_pergunta(tema_id: str, pergunta_id: str) -> JSONResponse:
    """Responde a partir dos achados do tema e guarda tudo junto.

    Guarda a resposta, os achados citados, os DESCARTADOS com o motivo, e as
    definições em vigor no momento. As três últimas são o que a tela não tinha
    como mostrar antes: de onde a conclusão veio, o que ela deixou de fora, e
    sob qual recorte ela vale.
    """
    try:
        tema = armazem.ler(tema_id)
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)
    p = next((x for x in tema.perguntas if x.id == pergunta_id), None)
    if p is None:
        return JSONResponse({"error": "Pergunta não encontrada."}, status_code=404)
    if not tema.blocos:
        return JSONResponse({"refused": "O tema ainda não tem achados para responder."})

    r = resposta_tema.responder(p.texto, tema.blocos, assunto=tema.titulo)
    if not r.respondeu:
        return JSONResponse({"refused": r.motivo or "Os achados do tema não respondem a isso."})
    tema = armazem.gravar_resposta(
        tema_id, pergunta_id, texto=r.texto, citados=r.citados, descartados=r.descartados
    )
    return JSONResponse({"refused": "", "theme": tema.para_json()})


@router.delete("/api/themes/{tema_id}/questions/{pergunta_id}")
def apagar_pergunta(tema_id: str, pergunta_id: str) -> JSONResponse:
    """Apaga a pergunta. Os achados que ela citava ficam — eles são do tema."""
    try:
        return JSONResponse(armazem.apagar_pergunta(tema_id, pergunta_id).para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.patch("/api/themes/{tema_id}/questions/{pergunta_id}")
def mover_pergunta(tema_id: str, pergunta_id: str, corpo: dict = Body(...)) -> JSONResponse:
    try:
        tema = armazem.mover_pergunta(tema_id, pergunta_id, str(corpo.get("thread") or ""))
        return JSONResponse(tema.para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.post("/api/themes/{tema_id}/threads")
def criar_fio(tema_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Uma linha de investigação dentro do tema."""
    try:
        tema = armazem.criar_fio(tema_id, str(corpo.get("title") or ""), str(corpo.get("summary") or ""))
        return JSONResponse(tema.para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)


@router.patch("/api/themes/{tema_id}/threads/{fio_id}")
def editar_fio(tema_id: str, fio_id: str, corpo: dict = Body(...)) -> JSONResponse:
    try:
        return JSONResponse(armazem.editar_fio(tema_id, fio_id, corpo).para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.delete("/api/themes/{tema_id}/threads/{fio_id}")
def apagar_fio(tema_id: str, fio_id: str) -> JSONResponse:
    """Apaga o fio e solta os achados dele — nunca os apaga junto."""
    try:
        return JSONResponse(armazem.apagar_fio(tema_id, fio_id).para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.patch("/api/themes/{tema_id}/blocks/{bloco_id}")
def classificar_bloco(tema_id: str, bloco_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """O papel do achado no argumento: sustenta, contradiz ou contextualiza.

    Separado de `/layout` porque são coisas de naturezas diferentes: layout é
    apresentação e pode ser mexido sem consequência, classificação é uma
    afirmação sobre o que a evidência prova — e é ela que alimenta a contagem de
    contradições e a conta de apoio de uma resposta.
    """
    try:
        return JSONResponse(armazem.classificar(tema_id, bloco_id, corpo).para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.post("/api/themes/{tema_id}/blocks/{bloco_id}/layout")
def ajustar_bloco(tema_id: str, bloco_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Formato e tamanho do bloco no painel."""
    try:
        tema = armazem.formatar(
            tema_id,
            bloco_id,
            formato=corpo.get("format"),
            largura=corpo.get("width"),
            altura=corpo.get("height"),
        )
        return JSONResponse(tema.para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.post("/api/themes/{tema_id}/palette")
def pintar_tema(tema_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Paleta própria do tema. String vazia volta para a paleta do site."""
    try:
        tema = armazem.pintar(tema_id, str(corpo.get("palette") or ""))
        return JSONResponse(tema.para_json(com_blocos=False))
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)


@router.post("/api/themes/{tema_id}/grid")
def dispor_grade(tema_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """A grade inteira: posição e tamanho de cada bloco, de uma vez só."""
    try:
        tema = armazem.dispor(tema_id, list(corpo.get("layout") or []))
        return JSONResponse(tema.para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)


@router.post("/api/themes/{tema_id}/reorder")
def reordenar_blocos(tema_id: str, corpo: dict = Body(...)) -> JSONResponse:
    try:
        tema = armazem.reordenar(tema_id, [str(x) for x in (corpo.get("order") or [])])
        return JSONResponse(tema.para_json())
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)


@router.post("/api/themes/{tema_id}/definitions")
def definir_termo(tema_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """A definição vale para o tema inteiro — é o que a torna útil."""
    try:
        tema = armazem.definir(tema_id, Definicao.de_json(corpo))
        return JSONResponse(tema.para_json(com_blocos=False), status_code=201)
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)


@router.delete("/api/themes/{tema_id}/definitions/{termo}")
def remover_definicao(tema_id: str, termo: str) -> JSONResponse:
    try:
        return JSONResponse(armazem.remover_definicao(tema_id, termo).para_json(com_blocos=False))
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)


@router.get("/api/themes/{tema_id}/ask")
def perguntar_no_tema(
    tema_id: str,
    q: str = Query(..., min_length=2, max_length=2000),
    history: str | None = Query(None),
) -> StreamingResponse:
    """Pergunta feita DENTRO de um tema, com os blocos já fixados como contexto.

    É o que separa um tema de uma pasta: sem isto os blocos são arquivos
    guardados; com isto, "compare com o gráfico de sexo que já está aqui"
    funciona, porque o modelo sabe o que já foi apurado.

    Aqui — e só aqui — a pergunta passa antes por um roteador: "busque na
    internet quantos mortos a covid teve" tem de virar busca, não SQL. Ver
    src/roteador.py. O /api/ask normal, que é o caminho da avaliação, não tem
    esse passo.

    O contexto vai só para a geração de SQL — nunca para a redação da resposta.
    Ver src/themes/contexto.py para o porquê.
    """
    try:
        tema = armazem.ler(tema_id)
    except TemaInexistente:
        return JSONResponse({"error": "Tema não encontrado."}, status_code=404)

    turnos = historico(history)

    contexto = ctx_tema.montar(tema)

    def fluxo() -> Iterator[str]:
        try:
            rota = roteador.rotear(
                q, assunto=tema.titulo, catalogo=ind_tema.indexar(tema)
            )
            yield sse({"type": "route", **rota.para_json()})

            # O TEMA COMO FONTE. Antes de consultar o banco: se a resposta já
            # está num bloco fixado, reconsultar varreria 211 milhões de linhas
            # para reproduzir um número que está na tela.
            #
            # A recusa é o que torna isso seguro. `respondeu=False` devolve a
            # pergunta ao banco em vez de espremer uma resposta do material
            # errado — ver src/themes/resposta.py.
            if rota.usa_tema:
                # Panorama usa o tema inteiro: explicar a investigação com três
                # blocos escolhidos a dedo descreveria outra investigação.
                escolhidos = (
                    tema.blocos
                    if rota.escopo == "panorama"
                    else [b for b in tema.blocos if b.id in rota.blocos]
                )
                do_tema = resposta_tema.responder(
                    q, escolhidos, assunto=tema.titulo, escopo=rota.escopo
                )
                if do_tema.respondeu:
                    yield sse({"type": "theme_answer", **do_tema.para_json()})
                    yield sse({"type": "token", "text": do_tema.texto})
                    yield sse({"type": "done"})
                    return
                yield sse({"type": "theme_miss", "reason": do_tema.motivo})

            if rota.usa_web:
                # Primeiro a busca: ela leva segundos e a consulta leva dezenas,
                # então em "ambos" a tela já tem o que mostrar enquanto o SQL roda.
                try:
                    achados = websearch.buscar(rota.consulta_web)
                    yield sse({"type": "search", **achados.para_json()})
                except websearch.BuscaIndisponivel as exc:
                    yield sse({"type": "search_failed", "message": str(exc)})

            if rota.usa_banco or rota.usa_tema:
                # Em "ambos", vai só a metade que o SIH responde. Mandar a
                # pergunta inteira faz o gerador de SQL recusar por causa da
                # outra metade — e aí se perde também o número que ele daria.
                for evento in agente().ask_stream(
                    rota.para_o_banco(q), turnos, contexto_tema=contexto
                ):
                    yield sse(evento)
            else:
                # Os candidatos NÃO viram texto redigido. Um resumo de páginas
                # de terceiros seria um parágrafo sem fonte única, impossível de
                # conferir — e o canal por onde uma página injetaria instrução.
                # O que a tela mostra é trecho, domínio e link.
                yield sse({"type": "done"})
        except Exception as exc:  # noqa: BLE001
            yield sse({"type": "failure", "kind": "rede", "message": f"Erro: {exc}"})
            yield sse({"type": "done"})

    return StreamingResponse(
        fluxo(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
