"""Rotas HTTP dos painéis."""
from __future__ import annotations

import logging
import queue
import threading
from collections.abc import Iterator

from fastapi import APIRouter, Body, HTTPException, Query
from fastapi.responses import JSONResponse, StreamingResponse

from ..http_shared import agente, sse
from . import Paineis, PainelInexistente
from . import (
    catalogo as catalogo_painel,
    executar as executar_painel,
    gerar as gerar_widget,
    gerar_filtro,
    montar as montar_painel,
    planejar as planejar_painel,
    progresso as prog,
    rotear as rotear_painel,
)

router = APIRouter()
paineis = Paineis()


@router.get("/api/dashboards")
def listar_paineis() -> JSONResponse:
    return JSONResponse([p.para_json(com_widgets=False) for p in paineis.listar()])


@router.post("/api/dashboards")
def criar_painel(corpo: dict = Body(default={})) -> JSONResponse:
    return JSONResponse(paineis.criar(str(corpo.get("title") or "")).para_json())


@router.get("/api/dashboards/catalog")
def catalogo_do_painel() -> JSONResponse:
    """Os campos, medidas e formas que o menu manual oferece.

    Registrado ANTES de `/{painel_id}`: o FastAPI casa as rotas na ordem em que
    foram declaradas, e depois dela "catalog" viraria um id de painel.

    É uma constante — nada de banco no caminho —, então o cliente pode guardá-la
    e o menu abre sem esperar rede.
    """
    return JSONResponse(catalogo_painel.para_json())


@router.get("/api/dashboards/{painel_id}")
def ler_painel(painel_id: str) -> JSONResponse:
    try:
        return JSONResponse(paineis.ler(painel_id).para_json())
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)


@router.patch("/api/dashboards/{painel_id}")
def renomear_painel(painel_id: str, corpo: dict = Body(...)) -> JSONResponse:
    try:
        return JSONResponse(paineis.renomear(painel_id, str(corpo.get("title") or "")).para_json())
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)


@router.delete("/api/dashboards/{painel_id}")
def apagar_painel(painel_id: str) -> JSONResponse:
    paineis.apagar(painel_id)
    return JSONResponse({"ok": True})


@router.post("/api/dashboards/{painel_id}/ask")
def pedir_ao_painel(painel_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """A caixa do painel: um pedido vira widget ou filtro, conforme a intenção.

    Existe para a pessoa não ter de saber de antemão em qual categoria o pedido
    dela cai. "Quero ver só mulheres" é filtro; "um gráfico por sexo" é widget;
    a fronteira é sutil e não é trabalho de quem usa.
    """
    pedido = str(corpo.get("request") or "").strip()
    if len(pedido) < 3:
        return JSONResponse({"error": "Pedido muito curto."}, status_code=400)
    try:
        paineis.ler(painel_id)
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)

    return JSONResponse(_atender(painel_id, pedido))


def _atender(painel_id: str, pedido: str, relatar: prog.Relator = None) -> dict:
    """O stream informa o id criado. O POST também devolve o painel completo."""
    prog.relata(relatar, "rotear", "Entendendo o pedido")
    alvo, motivo = rotear_painel.rotear(pedido)
    prog.fecha(relatar, "rotear", "Entendendo o pedido", ROTULO_ALVO.get(alvo, alvo))

    if alvo == "analise":
        plano = planejar_painel.planejar(pedido, relatar)
        return {"kind": "analise", "reason": motivo, **plano.para_json()}

    if alvo == "filtro":
        atual = paineis.ler(painel_id)
        catalogo = "\n".join(f"- {w.id} | {w.titulo}" for w in atual.widgets)
        r = gerar_filtro.gerar(pedido, agente().db, catalogo, relatar)
        if r.filtro is None:
            return {"kind": "filtro", "refused": r.recusa, "reason": motivo}
        prog.relata(relatar, "salvar", "Guardando no painel")
        painel = paineis.acrescentar_filtro(painel_id, r.filtro, r.apenas)
        prog.fecha(relatar, "salvar", "Guardando no painel", r.filtro.rotulo)
        criado = r.filtro.id
    else:
        rw = gerar_widget.gerar(pedido, agente().db, relatar)
        if rw.widget is None:
            return {"kind": "widget", "refused": rw.recusa, "reason": motivo}
        prog.relata(relatar, "salvar", "Guardando no painel")
        painel = paineis.acrescentar(painel_id, rw.widget)
        prog.fecha(relatar, "salvar", "Guardando no painel", rw.widget.titulo[:50])
        criado = rw.widget.id

    resultado = {"kind": alvo, "refused": "", "reason": motivo, "createdId": criado}
    if relatar is None:
        resultado["dashboard"] = painel.para_json()
    return resultado


@router.post("/api/dashboards/{painel_id}/widgets")
def criar_widget(painel_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Monta um widget a partir de uma pergunta em linguagem natural.

    A recusa é resposta legítima e vem com o motivo: um widget que só falha
    quando alguém mexe no filtro é pior que um widget que nunca foi criado.
    """
    pergunta = str(corpo.get("question") or "").strip()
    if len(pergunta) < 3:
        return JSONResponse({"error": "Pergunta muito curta."}, status_code=400)
    try:
        paineis.ler(painel_id)
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)

    r = gerar_widget.gerar(pergunta, agente().db)
    if r.widget is None:
        return JSONResponse({"refused": r.recusa}, status_code=200)
    painel = paineis.acrescentar(painel_id, r.widget)
    return JSONResponse({"refused": "", "dashboard": painel.para_json(), "widgetId": r.widget.id})


def _com_relato(trabalho) -> Iterator[str]:
    """Roda `trabalho(relatar)` numa thread e transmite os passos conforme saem.

    A thread existe porque as etapas nascem NO FUNDO da pilha — dentro de
    `gerar`, de `gerar_filtro`, do laço que lê o JSON do planejador — e um
    gerador não consegue ceder de lá. Uma fila atravessa qualquer profundidade
    sem que nenhuma dessas funções precise saber que existe HTTP do outro lado:
    elas recebem uma função de um argumento e a chamam.

    O DuckDB é acessado por essa thread, e isso é seguro porque `Database.run`
    serializa tudo num lock — a mesma proteção que já valia para as requisições
    concorrentes do painel.
    """
    fila: queue.Queue = queue.Queue()
    caixa: dict = {}

    def rodar() -> None:
        try:
            caixa["resultado"] = trabalho(fila.put)
        except Exception as exc:  # noqa: BLE001
            logging.exception("erro no trabalho com relato")
            caixa["erro"] = f"{type(exc).__name__}: {exc}"[:300]
        finally:
            fila.put(None)

    threading.Thread(target=rodar, daemon=True).start()

    while True:
        item = fila.get()
        if item is None:
            break
        yield sse({"type": "step", **item.para_json()})

    if "erro" in caixa:
        yield sse({"type": "done", "refused": caixa["erro"], "kind": "widget"})
    else:
        yield sse({"type": "done", **caixa.get("resultado", {})})


@router.get("/api/dashboards/{painel_id}/ask/stream")
def pedir_ao_painel_transmitindo(
    painel_id: str, request: str = Query(..., min_length=3, max_length=600)
) -> StreamingResponse:
    """O mesmo que `/ask`, relatando cada etapa enquanto ela acontece.

    É GET porque `EventSource` no navegador só faz GET — o mesmo motivo de
    `/api/ask` e `/api/investigate` serem GET.

    Toda etapa transmitida aqui é um FATO: ela abre quando aquele trabalho
    começa e fecha quando termina, com o que produziu. Nada avança por
    temporizador. Uma barra que anda sozinha chegaria ao fim antes do modelo e
    ficaria parada ali, e a pessoa não teria como distinguir isso de travado —
    que é exatamente o problema que este endpoint existe para resolver.
    """
    pedido = request.strip()

    def trabalho(relatar) -> dict:
        try:
            paineis.ler(painel_id)
        except PainelInexistente:
            return {"kind": "widget", "refused": "Painel não encontrado."}

        return _atender(painel_id, pedido, relatar)

    return StreamingResponse(
        _com_relato(trabalho),
        media_type="text/event-stream",
        # Sem isto um proxy pode segurar os pedaços e entregar tudo no fim —
        # que é precisamente o que este endpoint existe para não fazer.
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


ROTULO_ALVO = {"widget": "um gráfico", "filtro": "um filtro", "analise": "uma análise inteira"}


@router.get("/api/dashboards/{painel_id}/plan/stream")
def planejar_transmitindo(
    painel_id: str, request: str = Query(..., min_length=3, max_length=600)
) -> StreamingResponse:
    """O plano, com os itens aparecendo conforme o modelo os escreve.

    Sem roteador no caminho: quem clicou no botão "Análise completa" já disse a
    intenção, e passar pela classificação só acrescentaria uma chance de errar.
    """
    pedido = request.strip()

    def trabalho(relatar) -> dict:
        try:
            paineis.ler(painel_id)
        except PainelInexistente:
            return {"refused": "Painel não encontrado.", "items": []}
        return planejar_painel.planejar(pedido, relatar).para_json()

    return StreamingResponse(
        _com_relato(trabalho),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/api/dashboards/{painel_id}/plan")
def planejar_painel_completo(painel_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Transforma um assunto num plano de mostradores, sem criar nenhum.

    Separado do `/ask` para o botão "Análise completa" do menu não depender da
    classificação: quando a pessoa escolheu o botão, a intenção já é conhecida e
    passar pelo roteador só acrescentaria uma chance de errar.
    """
    pedido = str(corpo.get("request") or "").strip()
    if len(pedido) < 3:
        return JSONResponse({"error": "Pedido muito curto."}, status_code=400)
    try:
        paineis.ler(painel_id)
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)
    return JSONResponse(planejar_painel.planejar(pedido).para_json())


@router.post("/api/dashboards/{painel_id}/widgets/manual")
def criar_widget_manual(painel_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Monta um gráfico a partir de escolhas de menu. Sem modelo no caminho.

    O corpo traz ids do catálogo e números — nunca SQL. Se a tela pudesse mandar
    a consulta, o menu manual seria um console de SQL com aparência de menu, e o
    validador viraria enfeite.
    """
    try:
        paineis.ler(painel_id)
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)

    pedido = montar_painel.Pedido(
        medida=str(corpo.get("measure") or ""),
        campo=str(corpo.get("field") or ""),
        serie=str(corpo.get("series") or ""),
        forma=str(corpo.get("form") or "barra"),
        ordem=str(corpo.get("order") or "valor_desc"),
        limite=int(corpo.get("limit") or montar_painel.LIMITE_PADRAO),
        titulo=str(corpo.get("title") or ""),
        aparencia=corpo.get("appearance") if isinstance(corpo.get("appearance"), dict) else None,
    )
    r = montar_painel.widget(pedido, agente().db)
    if r.widget is None:
        return JSONResponse({"refused": r.recusa})
    painel = paineis.acrescentar(painel_id, r.widget)
    return JSONResponse({"refused": "", "dashboard": painel.para_json(), "widgetId": r.widget.id})


@router.put("/api/dashboards/{painel_id}/widgets/{widget_id}/manual")
def reeditar_widget(painel_id: str, widget_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Refaz um widget a partir de novas escolhas de menu, no mesmo lugar.

    Editar não é apagar e criar: o widget novo nasceria no fim da grade e o
    painel se reorganizaria porque alguém trocou "internações" por "óbitos". O
    id, a posição e as exclusões da lupa sobrevivem.

    Só vale para quem nasceu do menu — quem tem `build`. Um widget escrito por
    modelo não guarda escolhas, e reconstruí-las a partir do SQL seria
    adivinhação que troca em silêncio o que o gráfico mede. Para esses o caminho
    é "recriar", que reusa a pergunta original.
    """
    try:
        painel = paineis.ler(painel_id)
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)
    if painel.widget(widget_id) is None:
        return JSONResponse({"error": "Widget não encontrado."}, status_code=404)

    r = montar_painel.widget(montar_painel.Pedido.de_json(corpo), agente().db)
    if r.widget is None:
        return JSONResponse({"refused": r.recusa})
    painel = paineis.substituir(painel_id, widget_id, r.widget)
    return JSONResponse({"refused": "", "dashboard": painel.para_json()})


@router.patch("/api/dashboards/{painel_id}/widgets/{widget_id}/display")
def exibicao_do_widget(painel_id: str, widget_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Compacto e tamanho do número. Não toca em SQL nem em gráfico."""
    try:
        return JSONResponse({"refused": "", "dashboard": paineis.exibir(painel_id, widget_id, corpo).para_json()})
    except PainelInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.put("/api/dashboards/{painel_id}/filters/{filtro_id}")
def reeditar_filtro(painel_id: str, filtro_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Troca coluna, controle ou nome de um filtro que já existe.

    O id sobrevive porque as exclusões por widget o referenciam: recriar com id
    novo faria todo widget que o dispensava voltar a obedecê-lo em silêncio.

    A SELEÇÃO NÃO SOBREVIVE a uma troca de coluna, e não tem como: os valores de
    UF não significam nada em SEXO. O filtro volta a nascer sem recortar, que é
    o padrão — e é melhor que herdar uma seleção que não casa com o domínio novo
    e some sem explicação.
    """
    try:
        painel = paineis.ler(painel_id)
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)
    atual = painel.filtro(filtro_id)
    if atual is None:
        return JSONResponse({"error": "Filtro não encontrado."}, status_code=404)

    campo = str(corpo.get("field") or "")
    tipo = str(corpo.get("kind") or "")
    rotulo = str(corpo.get("label") or "")

    # Só o nome mudou: nada a reconstruir, e refazer o domínio custaria uma
    # varredura no banco para trocar uma palavra na tela.
    if not campo or (campo == atual.campo and tipo == atual.tipo):
        with paineis.editar(painel_id) as painel:
            alvo = painel.filtro(filtro_id)
            if alvo is None:
                raise PainelInexistente(filtro_id)
            if rotulo.strip():
                alvo.rotulo = rotulo.strip()[:40]
        return JSONResponse({"refused": "", "dashboard": painel.para_json()})

    r = montar_painel.filtro(campo, tipo, agente().db, rotulo)
    if r.filtro is None:
        return JSONResponse({"refused": r.recusa})
    return JSONResponse(
        {"refused": "", "dashboard": paineis.substituir_filtro(painel_id, filtro_id, r.filtro).para_json()}
    )


@router.patch("/api/dashboards/{painel_id}/widgets/{widget_id}/chart")
def ajustar_grafico(painel_id: str, widget_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Troca a forma, os eixos e as cores de um widget que já existe.

    Só a APARÊNCIA: o SQL não é tocado, e por isso o ajuste vale para qualquer
    widget, inclusive os que um modelo escreveu. Os eixos são conferidos contra
    as colunas que a consulta devolve de fato — apontar `x` para uma coluna
    inexistente não dá erro, faz o gráfico sumir, que é pior.
    """
    try:
        painel = paineis.ler(painel_id)
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)
    w = painel.widget(widget_id)
    if w is None or w.formato != "grafico":
        return JSONResponse({"error": "Widget não encontrado ou não é gráfico."}, status_code=404)

    try:
        amostra = agente().db.run(w.sql.replace(montar_painel.TOKEN, ""), max_rows=20)
        colunas = amostra.columns
    except Exception as exc:  # noqa: BLE001
        return JSONResponse({"refused": f"A consulta do widget não executa: {str(exc)[:200]}"})

    atual = dict(w.chart or {})
    x = str(corpo.get("x") or atual.get("x") or "")
    y = str(corpo.get("y") or atual.get("y") or "")
    serie = str(corpo.get("series") if corpo.get("series") is not None else atual.get("series") or "")
    for nome, valor in (("X", x), ("Y", y)):
        if valor not in colunas:
            return JSONResponse(
                {"refused": f"O eixo {nome} aponta para '{valor}', que a consulta não devolve."}
            )
    if x == y:
        return JSONResponse({"refused": "Os dois eixos não podem ser a mesma coluna."})
    if serie and serie not in colunas:
        return JSONResponse({"refused": f"A série aponta para '{serie}', que a consulta não devolve."})

    # O eixo Y é o do VALOR, e um texto ali não desenha nada — nem dá erro. O
    # gráfico simplesmente fica em branco, e um gráfico em branco parece "não
    # há dado". Foi exatamente o que aconteceu ao trocar os eixos de um gráfico
    # de mortalidade por faixa etária: as barras sumiram sem uma palavra.
    if not _tem_numero(amostra.rows, colunas.index(y)):
        return JSONResponse(
            {
                "refused": (
                    f"O eixo Y é o do valor, e '{y}' é categoria — o gráfico sairia em "
                    "branco. Para deitar as barras, mantenha os eixos e escolha a forma "
                    "'Barras horizontais'."
                )
            }
        )

    forma = catalogo_painel.forma(str(corpo.get("kind") or atual.get("kind") or "barra"))
    if forma is None:
        return JSONResponse({"refused": "Forma de gráfico desconhecida."})
    if forma["needsSeries"] and not serie:
        return JSONResponse({"refused": f"{forma['label']} exige uma série além do eixo."})

    novo_chart = {
        **atual,
        "kind": forma["id"],
        "x": x,
        "y": y,
        "series": serie,
        "title": str(corpo.get("title") or atual.get("title") or w.titulo)[:120],
        "reason": str(atual.get("reason") or ""),
        **montar_painel.aparencia(corpo.get("appearance")),
    }
    # A consulta acima pode demorar. Preserve alterações em outros widgets.
    with paineis.editar(painel_id) as painel:
        alvo = painel.widget(widget_id)
        if alvo is None:
            raise PainelInexistente(widget_id)
        if alvo.sql != w.sql or alvo.chart != w.chart or alvo.formato != w.formato:
            raise HTTPException(409, "O gráfico foi alterado. Atualize o painel e tente novamente.")
        alvo.chart = novo_chart
        if corpo.get("title"):
            alvo.titulo = str(corpo["title"])[:120]
    return JSONResponse({"refused": "", "dashboard": painel.para_json()})


def _tem_numero(linhas: list, coluna: int) -> bool:
    """Se aquela coluna traz número em alguma linha da amostra.

    `bool` é subclasse de `int` em Python, e uma coluna de True/False plotada
    como valor dá um gráfico de zeros e uns — tecnicamente numérico, na prática
    inútil. Fica de fora.
    """
    return any(
        isinstance(l[coluna], (int, float)) and not isinstance(l[coluna], bool)
        for l in linhas
        if len(l) > coluna
    )


@router.delete("/api/dashboards/{painel_id}/widgets/{widget_id}")
def remover_widget(painel_id: str, widget_id: str) -> JSONResponse:
    try:
        return JSONResponse(paineis.remover(painel_id, widget_id).para_json())
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)


@router.post("/api/dashboards/{painel_id}/filters")
def criar_filtro(painel_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Cria um filtro a partir de um pedido em linguagem natural.

    O domínio é lido do banco, não inventado: um filtro de sexo com rótulos
    escritos à mão erraria, porque nesta base os valores são 1 e 3.
    """
    pedido = str(corpo.get("request") or "").strip()
    if len(pedido) < 3:
        return JSONResponse({"error": "Pedido muito curto."}, status_code=400)
    try:
        paineis.ler(painel_id)
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)

    r = gerar_filtro.gerar(pedido, agente().db)
    if r.filtro is None:
        return JSONResponse({"refused": r.recusa})
    painel = paineis.acrescentar_filtro(painel_id, r.filtro)
    return JSONResponse({"refused": "", "dashboard": painel.para_json(), "filterId": r.filtro.id})


@router.post("/api/dashboards/{painel_id}/filters/manual")
def criar_filtro_manual(painel_id: str, corpo: dict = Body(...)) -> JSONResponse:
    """Cria um filtro a partir de um campo do catálogo e um tipo de controle.

    Registrado antes de `/filters/{filtro_id}/selection` não faz diferença — os
    caminhos têm formatos distintos —, mas o corpo sim: aqui vêm ids, nunca o
    fragmento SQL. Quem monta o fragmento é o catálogo.
    """
    try:
        paineis.ler(painel_id)
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)

    r = montar_painel.filtro(
        str(corpo.get("field") or ""),
        str(corpo.get("kind") or ""),
        agente().db,
        str(corpo.get("label") or ""),
    )
    if r.filtro is None:
        return JSONResponse({"refused": r.recusa})
    painel = paineis.acrescentar_filtro(painel_id, r.filtro)
    return JSONResponse({"refused": "", "dashboard": painel.para_json(), "filterId": r.filtro.id})


@router.post("/api/dashboards/{painel_id}/widgets/{widget_id}/filters/{filtro_id}")
def alternar_filtro_do_widget(painel_id: str, widget_id: str, filtro_id: str) -> JSONResponse:
    """Liga ou desliga um filtro naquele widget. É o que a lupa controla."""
    try:
        painel = paineis.alternar_filtro_do_widget(painel_id, widget_id, filtro_id)
        return JSONResponse(painel.para_json())
    except PainelInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.delete("/api/dashboards/{painel_id}/filters/{filtro_id}")
def apagar_filtro(painel_id: str, filtro_id: str) -> JSONResponse:
    try:
        return JSONResponse(paineis.remover_filtro(painel_id, filtro_id).para_json())
    except PainelInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.post("/api/dashboards/{painel_id}/filters/{filtro_id}/selection")
def selecionar_filtro(painel_id: str, filtro_id: str, corpo: dict = Body(...)) -> JSONResponse:
    try:
        painel = paineis.selecionar(painel_id, filtro_id, list(corpo.get("selection") or []))
        return JSONResponse(painel.para_json())
    except PainelInexistente:
        return JSONResponse({"error": "Não encontrado."}, status_code=404)


@router.post("/api/dashboards/{painel_id}/grid")
def dispor_painel(painel_id: str, corpo: dict = Body(...)) -> JSONResponse:
    try:
        return JSONResponse(paineis.dispor(painel_id, list(corpo.get("layout") or [])).para_json())
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)


@router.get("/api/dashboards/{painel_id}/data")
def dados_do_painel(painel_id: str, only: str | None = Query(None)) -> JSONResponse:
    """Roda os widgets sob os filtros atuais. Sem modelo no caminho.

    `only` limita aos ids pedidos: um painel de vinte widgets seriam vinte
    varreduras a cada arrasto de slider, e o que está fora da tela pode esperar.
    """
    try:
        painel = paineis.ler(painel_id)
    except PainelInexistente:
        return JSONResponse({"error": "Painel não encontrado."}, status_code=404)
    ids = [s for s in (only or "").split(",") if s] or None
    return JSONResponse({"data": executar_painel.executar_painel(painel, agente().db, ids)})
