"""Armazenamento dos painéis. Um arquivo JSON por painel, como os temas.

Separado do armazém de temas de propósito: são objetos com ciclos de vida
diferentes, e um `Documentos[T]` por tipo mantém os prefixos de id distintos —
`dash_` e `tema_` — o que faz um id trocado falhar alto em vez de ler o
documento errado.
"""

from __future__ import annotations

import re
from pathlib import Path

from ..config import settings
from ..storage import DocumentoInexistente, Documentos
from .filtros import Filtro
from .models import (
    ALTURA_MAX,
    ALTURA_MIN,
    COLUNAS,
    LARGURA_MIN,
    Painel,
    Widget,
    exibicao_de,
)


_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class PainelInexistente(DocumentoInexistente):
    pass


class Paineis(Documentos[Painel]):
    def __init__(self, raiz: str | Path | None = None):
        super().__init__(raiz or settings.dashboards_dir, "dash", Painel.de_json, PainelInexistente)

    def criar(self, titulo: str = "") -> Painel:
        return self.salvar(Painel(titulo=titulo.strip() or "Novo painel"))

    # -- conteúdo ------------------------------------------------------------
    def acrescentar(self, id_: str, widget: Widget) -> Painel:
        with self.editar(id_) as painel:
            painel.widgets.append(widget)
        return painel

    def substituir(self, id_: str, widget_id: str, novo: Widget) -> Painel:
        """Troca o conteúdo de um widget, mantendo id, lugar e exclusões.

        Editar não é apagar e criar. Um widget novo nasceria no fim da grade, e
        o painel inteiro se reorganizaria porque alguém trocou "internações" por
        "óbitos" — quem edita quer o mesmo cartão dizendo outra coisa, no mesmo
        lugar. O ID também precisa sobreviver: as exclusões da lupa vivem nos
        widgets e apontam para filtros, mas a restrição de um filtro a widgets
        específicos aponta de volta para o id daqui.
        """
        with self.editar(id_) as painel:
            atual = painel.widget(widget_id)
            if atual is None:
                raise PainelInexistente(widget_id)
            novo.id = atual.id
            novo.x, novo.y = atual.x, atual.y
            novo.excluidos = list(atual.excluidos)
            novo.criado_em = atual.criado_em
            # O tamanho fica, a menos que o formato mude: um indicador ocupando o
            # espaço de um gráfico de linha é um número perdido no meio do branco.
            if novo.formato == atual.formato:
                novo.largura, novo.altura = atual.largura, atual.altura
            novo.exibicao = dict(atual.exibicao or {})
            painel.widgets = [novo if w.id == widget_id else w for w in painel.widgets]
        return painel

    def substituir_filtro(self, id_: str, filtro_id: str, novo: Filtro) -> Painel:
        """Troca o conteúdo de um filtro, mantendo o id e a posição na lista.

        O id sobrevive porque as exclusões por widget o referenciam: recriar o
        filtro com id novo faria todo widget que o dispensava voltar a obedecê-lo
        em silêncio.
        """
        with self.editar(id_) as painel:
            atual = painel.filtro(filtro_id)
            if atual is None:
                raise PainelInexistente(filtro_id)
            novo.id = atual.id
            painel.filtros = [novo if f.id == filtro_id else f for f in painel.filtros]
        return painel

    def exibir(self, id_: str, widget_id: str, exibicao: dict) -> Painel:
        """Como o widget se mostra: compacto, tamanho do número."""
        with self.editar(id_) as painel:
            w = painel.widget(widget_id)
            if w is None:
                raise PainelInexistente(widget_id)
            w.exibicao = exibicao_de(exibicao)
        return painel

    def remover(self, id_: str, widget_id: str) -> Painel:
        with self.editar(id_) as painel:
            painel.widgets = [w for w in painel.widgets if w.id != widget_id]
        return painel

    def acrescentar_filtro(self, id_: str, filtro: Filtro, apenas: list[str] | None = None) -> Painel:
        with self.editar(id_) as painel:
            painel.filtros.append(filtro)
            alvos = {wid for wid in apenas or [] if painel.widget(wid)}
            if alvos:
                for w in painel.widgets:
                    if w.id not in alvos:
                        w.excluidos.append(filtro.id)
        return painel

    def remover_filtro(self, id_: str, filtro_id: str) -> Painel:
        with self.editar(id_) as painel:
            painel.filtros = [f for f in painel.filtros if f.id != filtro_id]
        return painel

    def selecionar(self, id_: str, filtro_id: str, selecao: list) -> Painel:
        """Troca o que está selecionado num filtro. Fica no painel, não na sessão."""
        with self.editar(id_) as painel:
            f = painel.filtro(filtro_id)
            if f is None:
                raise PainelInexistente(filtro_id)
            # Só valores que existem no domínio: um valor inventado não filtraria
            # nada e pareceria "não há dado".
            if f.tipo == "data":
                # Data ISO, dentro dos limites lidos do banco. Uma data fora deles
                # não é erro de digitação inofensivo: recortar de 1990 a 1995 numa
                # base que começa em 2007 devolve zero linhas, e zero linhas na tela
                # se lê como "não houve".
                datas = sorted(
                    v
                    for v in selecao
                    if isinstance(v, str) and _ISO.match(v) and str(f.minimo) <= v <= str(f.maximo)
                )[:2]
                f.selecao = datas if len(datas) == 2 else f.selecao
            elif f.tipo == "faixa":
                nums = [v for v in selecao if isinstance(v, (int, float))][:2]
                f.selecao = sorted(int(v) for v in nums) if len(nums) == 2 else f.selecao
            else:
                validos = {o.valor for o in f.opcoes}
                f.selecao = [v for v in selecao if v in validos]
        return painel

    def alternar_filtro_do_widget(self, id_: str, widget_id: str, filtro_id: str) -> Painel:
        """Liga ou desliga um filtro NAQUELE widget."""
        with self.editar(id_) as painel:
            w = painel.widget(widget_id)
            if w is None or painel.filtro(filtro_id) is None:
                raise PainelInexistente(f"{widget_id}/{filtro_id}")
            if filtro_id in w.excluidos:
                w.excluidos.remove(filtro_id)
            else:
                w.excluidos.append(filtro_id)
        return painel

    def dispor(self, id_: str, arranjo: list[dict]) -> Painel:
        """A grade inteira de uma vez — mesma razão do tema: um movimento
        reposiciona vários, e gravar um por vez passaria por estados
        sobrepostos."""
        with self.editar(id_) as painel:
            por_id = {w.id: w for w in painel.widgets}
            for item in arranjo:
                w = por_id.get(str(item.get("id")))
                if w is None:
                    continue
                w.largura = max(LARGURA_MIN, min(COLUNAS, int(item.get("width", w.largura))))
                w.altura = max(ALTURA_MIN, min(ALTURA_MAX, int(item.get("height", w.altura))))
                w.x = max(0, min(COLUNAS - w.largura, int(item.get("x", w.x))))
                w.y = max(0, int(item.get("y", w.y)))
            painel.widgets.sort(key=lambda w: (w.y, w.x))
        return painel

    def renomear(self, id_: str, titulo: str) -> Painel:
        with self.editar(id_) as painel:
            if titulo.strip():
                painel.titulo = titulo.strip()[:120]
        return painel
