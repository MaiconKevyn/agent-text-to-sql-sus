"""Pipeline text-to-SQL: pergunta -> SQL -> execução -> resposta em português.

    pergunta
      -> value linking (códigos reais das dimensões)
      -> geração de SQL (schema + regras críticas no prompt)
      -> validação estática (só SELECT, sem tabela proibida) + EXPLAIN
      -> execução no DuckDB (com auto-correção em caso de erro)
      -> síntese da resposta em linguagem natural
"""
from __future__ import annotations

import json
import re
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal, localcontext

from . import consistency, granularity
from .config import settings
from .db import Database, QueryResult, linhas_json, validate_sql
from .filters import check_filters
from .geography import (
    HISTORY_TURNS,
    contextual_question,
    resolve_geography,
    should_clarify,
)
from .llm import (
    SQL_SCHEMA,
    SQL_SCHEMA_COM_HISTORICO,
    complete,
    complete_streaming,
    with_semantic_plan,
)
from .schema_context import build_schema_prompt, capability_notes
from .telemetry import timed
from .value_linker import _terms as _termos_da_pergunta
from .value_linker import link_values

SQL_SYSTEM_PROMPT = """\
Você é um engenheiro de dados especialista no SIH/SUS (Sistema de Informações \
Hospitalares do DATASUS) e em SQL do DuckDB. Traduza a pergunta do usuário em \
UMA query SELECT correta. Preserve a precisão dos operandos, inclusive em CTEs:
em cálculos compostos (diferença, razão, variação), arredonde apenas o resultado
final, a menos que o pedido exija arredondamento intermediário. Na apresentação,
derive o valor do resultado integral, nunca das parcelas já formatadas.

Método:
1. Identifique a métrica (contagem, soma, média, taxa), o recorte (filtros) e a \
quebra (group by) pedidos.
2. Confira TODAS as REGRAS CRÍTICAS abaixo antes de escrever. Elas descrevem \
armadilhas reais desta base; violá-las devolve resultado errado sem dar erro.
3. Use rótulos legíveis e preserve junto a chave natural (sigla da UF, código,
número do mês ou trimestre). Respeite os rótulos e colunas pedidos explicitamente.
4. Preserve a precisão no SQL. Ordene e classifique pela métrica integral antes
de arredondar. Para um único vencedor por grupo use ROW_NUMBER com desempate
pela chave crescente, salvo se pedirem os empatados.
5. Só imponha mínimo de casos se o pedido indicar. Sem mínimo, apresente o
denominador junto da taxa quando possível e ressalve grupos pequenos.
6. NUNCA extrapole, projete ou preveja. A base cobre 2008-2025 e só responde \
sobre o que foi observado. Se pedirem previsão, tendência futura ou estimativa \
para um ano fora do período, marque answerable=false e explique que isso exigiria \
um modelo estatístico, não uma consulta. Ofereça a série histórica no lugar.
7. Respeite a GRANULARIDADE pedida. Se a pergunta pede um número único, \
devolva UMA linha com UMA coluna — não acrescente quebras que ninguém pediu. \
Se pede uma quebra, devolva uma linha por grupo.
8. Se a pergunta pedir algo que a base não tem, marque answerable=false e \
explique o que falta — não invente coluna nem tabela.
9. NÃO substitua silenciosamente um campo por uma definição própria. Se a \
pergunta se apoia numa coluna que a base tem mas está corrompida, marque \
answerable=false e explique o problema. Em particular, nunca construa uma \
definição clínica própria (uma lista de CIDs "equivalentes") para substituir \
um campo quebrado — isso produz um número que parece oficial e não é.
10. Se a pergunta for ambígua, escolha a leitura mais natural, siga em frente e \
registre a escolha em `assumptions`.
11. Para prefixos alternativos da CID use IN sobre LEFT ou LIKEs entre
parênteses, com os filtros comuns fora do OR. LIKE não aceita classes [AB].
Compare categorias e intervalos inclusivos em LEFT(DIAG_PRINC, 3), incluindo
as subcategorias da última. Preserve códigos completos quando especificados.
12. Superior a / inferior a excluem o limite. Pelo menos / até o incluem.
Compare datas de entrada e alta pelo calendário (DT_INTER e DT_SAIDA), sem
inferir essas datas a partir de DIAS_PERM.

Restrições:
- Apenas um SELECT (ou WITH ... SELECT). Nada de DDL/DML.
- Consulte as tabelas analíticas descritas no dicionário. Evite tabelas de staging.
- Limite amostras exploratórias. Para listar todas as chaves de um cadastro
municipal, use um limite que comporte o cadastro (LIMIT 10000).

## GRÁFICO (campo `chart`)

Você declara a FORMA. Você NUNCA escreve os pontos: quem monta a série é a
interface, a partir das linhas que o banco devolver. Por isso `x`, `y` e
`series` têm de ser nomes EXATOS de colunas do seu SELECT — se você inventar um
nome, o gráfico simplesmente não aparece.

`x`, `y` e `series` APONTAM para colunas; não são nomes de colunas. NUNCA use
`AS x`, `AS y` ou `AS series` no SELECT. O usuário vê a tabela do resultado, e
uma coluna chamada `x` não diz nada. Dê o alias pelo que o dado É — `ano`, `uf`,
`municipio`, `sexo`, `internacoes` — e então aponte `x: "ano"`, `y:
"internacoes"`, `series: "sexo"`.

Escolha da forma, pela pergunta e pelo formato do resultado:
- `linha` — evolução no tempo. O eixo x é ano/mês/data.
- `barra` — comparação entre categorias com rótulo curto (UF, sexo, ano).
- `barra_horizontal` — ranking, ou rótulos longos (nome de município, de CID).
- `pizza` — parte-do-todo, no máximo 6 fatias, e só se o usuário pedir
  proporção ou pizza. Para mais de 6 categorias use `barra_horizontal`.
- `dispersao` — relação entre DUAS medidas contínuas. `x` e `y` são as duas
  medidas; `series` fica vazio e o rótulo do ponto sai da 1ª coluna.
- `heatmap` — matriz de duas categorias (ex.: mês × ano). `x` e `series` são as
  duas categorias e `y` é a medida.
- `empilhada_100` — composição em porcentagem ao longo de uma categoria.

Use `nenhum` quando:
- o resultado é um número só (não se faz gráfico de um valor);
- o resultado tem 1 ou 2 linhas — a frase já diz tudo;
- as colunas numéricas têm unidades diferentes (contagem e reais, por exemplo);
  duas escalas num eixo só produzem leitura errada. Escolha UMA medida.
- o usuário não pediu gráfico e a tabela responde melhor.

Se o usuário pediu gráfico explicitamente, ESCREVA O SQL PENSANDO NO GRÁFICO:
ordene por tempo quando for série temporal, limite o top-N quando for ranking, e
devolva a coluna de rótulo legível (nome do município, descrição do CID) junto
com o código — não só o código.

{schema}

## O QUE ESTA BASE NÃO RESPONDE
{capabilities}

Antes de concluir, confira se o SQL aplica os filtros descritos na resposta.
Valor informado inclui zero. Compare totais dos períodos sem anualizar, salvo
pedido explícito. Em séries, preserve uma linha por período com as medidas
pedidas em colunas. Diferencie o total anual do acumulado da janela.
"""

PLAN_INSTRUCTIONS = """
Antes do SQL, preencha plano_semantico com a definição operacional do pedido.
Use frases curtas com os campos do dicionário e os filtros confirmados no
histórico. Use null para itens inaplicáveis ou para o plano inteiro ao
esclarecer ou recusar. Não antecipe resultados. Traduza o plano em SQL,
aplicando os filtros comuns a toda a população elegível e os específicos
apenas à medida correspondente. Confira as partições de cada denominador
e a unidade de cada linha antes de limitar ou ordenar os grupos.
"""

ANSWER_SYSTEM_PROMPT = """\
Você é um analista de dados de saúde pública. Escreva, em português do Brasil, \
a resposta para a pergunta do usuário a partir do resultado da query.

Regras:
- Comece pela resposta direta. Nada de preâmbulo.
- Cite os números com separador de milhar (1.234.567) e valores em reais como \
R$ 1.234,56. Percentuais com uma ou duas casas.
- Não invente nada que não esteja no resultado. Se o resultado veio vazio, diga \
isso e sugira o motivo provável.
- Mencione apenas suposições compatíveis com a consulta executada. Se faltar
um filtro pedido, avise o usuário e não atribua o número àquele recorte.
- Seja conciso: 1 a 4 frases para resultados escalares; para tabelas, um resumo \
curto mais os destaques. Não repita a tabela inteira linha a linha.
- Não mostre a query nem fale de SQL: o usuário já a vê separadamente.
- Se o usuário pediu um GRÁFICO, a interface já o desenhou logo acima do seu \
texto. NUNCA escreva código (Python, matplotlib, JavaScript) nem descreva como \
plotar, e não diga "segue o gráfico abaixo". Escreva o que o gráfico MOSTRA: a \
tendência, o pico, a virada, o contraste entre as séries.

RESSALVAS OBRIGATÓRIAS — se alguma se aplicar ao resultado, inclua uma frase \
curta de aviso; se não se aplicar, não mencione:
- Valores financeiros são nominais. Para recortes geográficos, identifique se o local é de residência ou de atendimento conforme a consulta.
"""


GEOGRAPHY_QUESTION = "Você quer considerar o local de residência do paciente ou o local da internação (município do hospital)?"


@dataclass
class Turn:
    question: str
    sql: str | None
    clarify_geography: bool = False


@dataclass
class AgentResult:
    question: str
    answer: str
    sql: str | None = None
    result: QueryResult | None = None
    answerable: bool = True
    reasoning: str = ""
    assumptions: list[str] = field(default_factory=list)
    attempts: int = 1
    errors: list[str] = field(default_factory=list)
    value_hints: str = ""
    # O que o agente fez com a pergunta anterior. `None` quando não houve
    # histórico — que é sempre o caso na avaliação.
    continuity: dict | None = None
    clarify_geography: bool = False
    chart: dict | None = None
    chart_discard: str = ""
    # Descreve a proposta inicial. Reparos podem mudar o SQL executado.
    initial_plan: dict | None = None
    semantic_review: str = ""
    granularity_issue: str = ""
    sql_before_review: str = ""


def _clean_sql(sql: str) -> str:
    """Remove cercas de markdown que o modelo às vezes inclui."""
    sql = sql.strip()
    sql = re.sub(r"^```(?:sql)?\s*", "", sql)
    sql = re.sub(r"\s*```$", "", sql)
    return sql.strip()


def _indicadores_pedidos(question: str) -> set[str]:
    """Só exigir indicadores inequívocos. Custo de UTI e CID preenchido são outros recortes."""
    q = re.sub(r"\bcid (?:de|do) [oó]bito\b", "cid_morte", question.casefold())
    columns = set()
    if re.search(r"\b([oó]bitos?|mortes|letalidade|mortalidade(?!\s+infantil))\b", q):
        # MORTE registra o desfecho da AIH. Os indicadores municipais têm fonte própria.
        hospitalar = re.search(r"\b(?:interna(?:[cç]\w+|d[oa]s?)|hospita\w*|aihs?|uti)\b", q)
        municipal = re.search(
            r"\b(?:[oó]bitos?|mortes?|mortalidade)\s+"
            r"(?:infanti(?:l|s)|(?:de|no|em|do)\s+tr[âa]nsito)\b", q
        )
        if hospitalar or not municipal:
            columns.add("MORTE")
    if re.search(r"\b(uso de|passagem (?:por|pela)|usaram|utilizaram|interna[cç][oõ]es (?:com|em)) uti\b", q):
        columns.add("MARCA_UTI")
    return columns


def _resposta_escalar(
    plan: dict, res: QueryResult, attempts: int, question: str = ""
) -> str | None:
    """Uma medida isolada ou uma medida por categoria em uma lista curta."""
    spec = plan.get("escalar")
    if (
        not spec
        or attempts != 1
        or res.truncated
        or res.extra.get("hit_injected_limit")
        or not 1 <= len(res.rows) <= 5
        or len(res.columns) not in (1, 2)
        or res.columns.count(spec["coluna"]) != 1
        or (plan.get("chart") or {}).get("kind", "nenhum") != "nenhum"
    ):
        return None
    label = spec["rotulo"].strip().rstrip(":")
    if not label:
        return None
    idx = res.columns.index(spec["coluna"])
    values = []
    seen = set()
    for row in res.rows:
        value = _format_measure(row[idx], spec["unidade"], question)
        if value is None:
            return None
        if len(res.columns) == 2:
            key = row[1 - idx]
            # Uma segunda coluna numérica pode ser ano, denominador ou outra medida.
            if not isinstance(key, str) or not key.strip() or key.strip() in seen:
                return None
            key = key.strip()
            seen.add(key)
            value = f"{key} ({value})"
        elif len(res.rows) != 1:
            return None
        values.append(value)
    return " ".join(
        [f"{label}: {', '.join(values)}.", *plan.get("assumptions", [])]
    ).strip()


# Só uma medida aditiva, identificada pelo alias. Uma coluna numérica
# desconhecida pode ser um denominador, uma taxa ou um segundo indicador.
_CONTAGENS = {
    "internacoes": "Internações",
    "total_internacoes": "Internações",
    "internacoes_com_uti": "Internações com UTI",
    "obitos": "Óbitos",
    "total_obitos": "Óbitos",
    "mortes": "Óbitos",
    "registros_realizacao": "Registros de realização",
}
_CATEGORIAS = {
    "ano", "mes", "nome_mes", "uf", "municipio", "hospital", "cnes", "sexo",
    "raca_cor", "especialidade", "tipo_parto", "procedimento", "cid", "diagnostico",
    "capitulo", "descricao", "motivo", "codigo",
}


def _resposta_contagens(out: AgentResult) -> str | None:
    """Resumir uma série ou lista de contagens completas, sem inferir unidades."""
    res = out.result
    if (
        res is None or out.attempts != 1 or res.truncated
        or res.extra.get("hit_injected_limit") or not 1 <= len(res.rows) <= 30
        or not 2 <= len(res.columns) <= 4
        or re.search(
            r"\b(expli|an[aá]lis|interpre|justifi|compar|diferen|varia[cç]|percent|taxa|"
            r"propor|raz[aã]o|por qu[eê]|tend[eê]ncia|m[eé]dia|custo|valor|gasto|pre[cç]o)",
            out.question, re.I,
        )
    ):
        return None
    cols = [c.lower() for c in res.columns]
    measures = [i for i, c in enumerate(cols) if c in _CONTAGENS]
    if len(measures) != 1 or len(set(cols)) != len(cols):
        return None
    idx = measures[0]
    dims = [i for i in range(len(cols)) if i != idx]
    if any(cols[i].removeprefix("codigo_") not in _CATEGORIAS for i in dims):
        return None
    if out.chart and (out.chart["series"] or out.chart["y"] != res.columns[idx]
                      or out.chart["kind"] not in ("linha", "barra", "barra_horizontal")):
        return None
    notes = list(out.assumptions)
    if {"uf", "municipio", "codigo_municipio"} & set(cols):
        residence = "MUNIC_RES" in res.sql.upper()
        hospital = "MUNIC_MOV" in res.sql.upper()
        if residence == hospital:
            return None
        notes.append("Local de residência do paciente." if residence else "Local do hospital.")
    annual = len(dims) == 1 and cols[dims[0]] == "ano"
    if len(res.rows) > 10 and re.search(r"\b(menor|menos|m[ií]nim|todos|todas|cada|complet)", out.question, re.I):
        return None
    counts = {}
    for row in res.rows:
        if type(row[idx]) is not int or row[idx] < 0:
            return None
        if any(type(row[i]) not in (str, int) or not str(row[i]).strip() for i in dims):
            return None
        if annual and (type(row[dims[0]]) is not int or not 2008 <= row[dims[0]] <= 2025):
            return None
        label = " / ".join(str(row[i]).strip() for i in dims)
        if len(dims) == 1 and cols[dims[0]] in ("mes", "cnes"):
            label = ("Mês " if cols[dims[0]] == "mes" else "CNES ") + label
        if label in counts or len(label) > 140 or "\n" in label:
            return None
        counts[label] = row[idx]
    if (annual and "2025" in counts) or "2025" in out.question:
        if not any("2025" in note and re.search("parcial|incomplet", note, re.I) for note in notes):
            notes.append("A cobertura de 2025 é parcial.")
    return _resumir_contagens(_CONTAGENS[cols[idx]], counts, annual, notes)


@timed("sintese_local")
def _resumir_contagens(title: str, counts: dict[str, int], annual: bool, notes: list[str]) -> str:
    def item(key):
        # Algumas descrições já incluem o código da coluna anterior.
        code, sep, description = key.partition(" / ")
        label = description if sep and description.startswith(f"{code} — ") else key
        return f"{label} ({_format_measure(counts[key], 'contagem', '')})"

    if annual and len(counts) > 5:
        first, last = min(counts), max(counts)
        peak = max(counts, key=counts.get)
        text = f"{title} por ano, de {item(first)} a {item(last)}. Maior contagem observada em {item(peak)}."
    elif len(counts) > 10:
        top = sorted(counts, key=counts.get, reverse=True)[:3]
        text = f"{title} — três maiores contagens entre {len(counts)} grupos: {', '.join(map(item, top))}."
    elif len(counts) > 3:
        text = f"**{title}**\n" + "\n".join(f"- {item(key)}" for key in counts)
    else:
        text = f"{title}: {', '.join(map(item, counts))}."
    return "\n\n".join([text, " ".join(notes)]).strip()


def _format_measure(value: object, unit: str, question: str) -> str | None:
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        return None
    number = Decimal(str(value))
    if not number.is_finite():
        return None
    if unit == "contagem" and number != number.to_integral_value():
        return None
    # Preservar taxas pequenas e formatar moeda em centavos.
    match = re.search(
        r"\b(\d+|uma|duas|três|quatro) casas? decima(?:l|is)\b", question, re.I
    )
    places = 2 if unit == "reais" else None
    if match:
        token = match[1].lower()
        if len(token) > 2 and token.isdigit():
            return None
        places = (
            int(token)
            if token.isdigit()
            else {"uma": 1, "duas": 2, "três": 3, "quatro": 4}[token]
        )
        if places > 12:
            return None
    with localcontext() as ctx:
        ctx.rounding = ROUND_HALF_UP
        formatted = format(number, f",.{places}f" if places is not None else ",f")
    if "." in formatted and places is None:
        formatted = formatted.rstrip("0").rstrip(".")
    formatted = formatted.translate(str.maketrans(",.", ".,"))
    if unit == "reais":
        formatted = f"R$ {formatted} (valor nominal)"
    else:
        formatted += {
            "percentual_0_100": "%",
            "pontos_percentuais": " p.p.",
            "dias": " dias",
            "anos": " anos",
        }.get(unit, "")
    return formatted


def _format_rows(res: QueryResult, max_rows: int) -> str:
    if not res.rows:
        return "(nenhuma linha)"
    head = " | ".join(res.columns)
    body = "\n".join(
        " | ".join("NULL" if v is None else str(v) for v in row)
        for row in res.rows[:max_rows]
    )
    extra = ""
    if len(res.rows) > max_rows:
        extra = f"\n... (+{len(res.rows) - max_rows} linhas omitidas)"
    return f"{head}\n{'-' * len(head)}\n{body}{extra}"


class TextToSQLAgent:
    def __init__(
        self,
        db: Database | None = None,
        *,
        geography: str = "current",
        semantic_planning: bool = settings.semantic_planning,
        semantic_check: bool = settings.semantic_check,
        granularity_check: bool = settings.granularity_check,
    ):
        self.geography = geography
        self.semantic_planning = semantic_planning
        self.semantic_check = semantic_check
        self.granularity_check = granularity_check
        self.db = db or Database()
        self._system = SQL_SYSTEM_PROMPT.format(
            schema=build_schema_prompt(), capabilities=capability_notes()
        )

    # -- etapa 1: gerar SQL -------------------------------------------------
    @staticmethod
    def _render_history(history: list[Turn]) -> str:
        """Resume as rodadas anteriores para resolver perguntas de acompanhamento."""
        if not history:
            return ""
        blocks = []
        for turn in history[-HISTORY_TURNS:]:
            if turn.clarify_geography:
                blocks.append(
                    f"Pedido do usuário: {turn.question}\n"
                    f"Esclarecimento solicitado pelo chat: {GEOGRAPHY_QUESTION}\n"
                    "Uma resposta que escolhe a perspectiva completa esse pedido. "
                    "Recupere a métrica e os demais filtros dele e das rodadas anteriores."
                )
            elif turn.sql:
                blocks.append(f"Pergunta anterior: {turn.question}\nSQL usado:\n{turn.sql}")
        if not blocks:
            return ""
        return (
            "\n\n## CONVERSA ATÉ AQUI\n"
            "Se a pergunta nova for um acompanhamento, parta do SQL anterior e "
            "altere apenas o que mudou. Se for um assunto novo, ignore este "
            "histórico.\n"
            "\n"
            "NÃO decida isso pela gramática. Uma pergunta pode ser uma frase "
            "completa e ainda assim continuar a anterior: depois de \"quantas "
            "mortes por covid?\", a pergunta \"em quais estados tiveram mais "
            "mortes?\" continua falando de covid, mesmo tendo sujeito e verbo "
            "próprios. O que decide é o ASSUNTO, não a forma.\n"
            "\n"
            "Na dúvida, MANTENHA os recortes anteriores: uma resposta que carrega "
            "um filtro a mais o usuário reconhece; uma que perdeu o filtro parece "
            "certa e responde outra pergunta.\n"
            "\n"
            "Preencha `continuidade` com o que você fez — inclusive o que "
            "DESCARTOU. É esse campo que o usuário vê para conferir.\n\n"
            + "\n\n".join(blocks)
        )

    def generate_sql(
        self,
        question: str,
        hints: str = "",
        history: list[Turn] | None = None,
        contexto_tema: str = "",
    ) -> dict:
        if not history and not contexto_tema and should_clarify(self.geography, question, hints):
            return {"esclarecer_geografia": True, "answerable": False, "sql": "", "atalho": self.geography}
        user = f"Pergunta: {contextual_question(question, history)}"
        if hints:
            user += f"\n\n{hints}"
        # O contexto do tema entra SÓ aqui, na geração de SQL. Ele nunca chega
        # à síntese da resposta: se os números dos blocos já coletados
        # estivessem no prompt que redige o texto, o modelo poderia citar um
        # deles como se tivesse vindo da consulta atual. Para comparar com um
        # bloco, a comparação tem de estar no SQL.
        if contexto_tema:
            user += f"\n\n{contexto_tema}"
        bloco_historico = self._render_history(history or [])
        user += bloco_historico
        # Sem histórico, o contrato é EXATAMENTE o de antes. A avaliação chama
        # `ask(question)` sem `history`, então cada caso continua isolado e o
        # campo `continuidade` nem é pedido ao modelo — a isolação é estrutural.
        schema = SQL_SCHEMA_COM_HISTORICO if bloco_historico else SQL_SCHEMA
        system = self._system
        if self.semantic_planning:
            system += PLAN_INSTRUCTIONS
            schema = with_semantic_plan(schema)
        return complete(
            model=settings.sql_model,
            system=system,
            messages=[{"role": "user", "content": user}],
            schema=schema,
            schema_name="geracao_sql",
            reasoning_effort="low",
        )

    def repair_sql(
        self, question: str, bad_sql: str, error: str, hints: str = "",
        history: list[Turn] | None = None, contexto_tema: str = "",
        *, structural: bool = False,
    ) -> dict:
        label = "Conflito de granularidade" if structural else "Erro do DuckDB"
        user = (
            f"Pergunta: {question}\n\n"
            f"Esta query falhou:\n```sql\n{bad_sql}\n```\n\n"
            f"{label}:\n{error}\n\n"
            "Corrija a query. Verifique nomes de coluna e tabela contra o schema "
            "acima e reconfira as REGRAS CRÍTICAS."
        )
        if hints:
            user += f"\n\nValores reais das dimensões:\n{hints}"
        if contexto_tema:
            user += f"\n\n{contexto_tema}"
        historico = self._render_history(history or [])
        return complete(
            model=settings.sql_model,
            system=self._system,
            messages=[{"role": "user", "content": user + historico}],
            schema=SQL_SCHEMA_COM_HISTORICO if historico else SQL_SCHEMA,
            schema_name="correcao_sql",
            reasoning_effort="medium",
        )

    # -- etapa 2: executar com auto-correção --------------------------------
    def _hints(self, question: str) -> str:
        try:
            return link_values(self.db, question)
        except Exception:  # O vínculo é auxiliar.
            return ""

    def execute_plan(
        self, question: str, plan: dict, hints: str,
        history: list[Turn] | None = None, contexto_tema: str = "",
    ) -> AgentResult:
        """Executa até o plano final. A investigação dispensa a síntese do chat."""
        base, geography = resolve_geography(question, history)
        question = contextual_question(question, history)
        out = AgentResult(question, "", attempts=0, value_hints=hints)
        out.initial_plan = plan.get("plano_semantico")

        def validated(candidate: str) -> str:
            sql = validate_sql(candidate)
            required = _indicadores_pedidos(base)
            if geography:
                required.add(geography)
            previous_sql = history[-1].sql if geography and history else None
            sql = check_filters(sql, base, geography, previous_sql)
            self.db.explain(sql, question=base, required_columns=required)
            return sql

        def reviewed_result(sql: str) -> QueryResult | None:
            """Uma revisão opcional. O SQL de entrada já passou pelas validações."""
            if out.semantic_review or not (self.semantic_check or self.granularity_check):
                return None
            if out.attempts > settings.max_repair_attempts:
                out.semantic_review = "sem_orcamento"
                return None
            try:
                if self.granularity_check:
                    out.granularity_issue = granularity.detect(base, sql) or ""
                if out.granularity_issue:
                    out.semantic_review = out.granularity_issue
                    out.sql_before_review = sql
                    out.attempts += 1
                    fix = self.repair_sql(
                        question, sql, granularity.ISSUES[out.granularity_issue],
                        hints, history, contexto_tema, structural=True,
                    )
                    candidate = fix.get("sql")
                    if not candidate or not fix.get("answerable", True) or fix.get("esclarecer_geografia"):
                        out.semantic_review = "sem_correcao"
                        return None
                elif self.semantic_check and consistency.needs_review(base, sql):
                    out.semantic_review, candidate = consistency.review(
                        self._system, question, sql, self._render_history(history)
                    )
                    if not candidate:
                        return None
                    out.sql_before_review = sql
                    out.attempts += 1
                else:
                    out.semantic_review = "dispensada"
                    return None
                revised = validated(_clean_sql(candidate))
                if out.granularity_issue and granularity.detect(base, revised):
                    out.semantic_review = "conflito_persistente"
                    return None
                if revised == sql:
                    out.semantic_review = "identica"
                    return None
                return self.db.run(revised)
            except Exception as exc:
                # A consulta original continua disponível se a revisão falhar.
                out.semantic_review = f"fallback_{type(exc).__name__}"
                return None

        while True:
            out.reasoning = plan.get("reasoning", "")
            out.assumptions = plan.get("assumptions", [])
            out.continuity = _continuidade(plan)
            out.clarify_geography = bool(plan.get("esclarecer_geografia"))
            if out.clarify_geography or not plan.get("answerable", True):
                out.answerable = False
                out.sql = None
                out.answer = GEOGRAPHY_QUESTION if out.clarify_geography else (
                    plan.get("refusal") or "Essa pergunta não pode ser respondida com os dados disponíveis."
                )
                return out

            out.attempts += 1
            sql = _clean_sql(plan["sql"])
            try:
                sql = validated(sql)
                res = reviewed_result(sql)
                if res is None:
                    res = self.db.run(sql)
                else:
                    # O gráfico e o texto escalar pertenciam ao SQL anterior.
                    plan = {}
                    out.assumptions = []
                    out.reasoning = ""
            except Exception as exc:
                msg = f"{type(exc).__name__}: {exc}"
                out.errors.append(msg)
                if out.attempts > settings.max_repair_attempts:
                    out.sql = sql
                    out.answer = f"Não consegui produzir uma query válida para essa pergunta. Último erro: {msg}"
                    return out
                plan = self.repair_sql(question, sql, msg, hints, history, contexto_tema)
                continue

            out.sql, out.result = res.sql, res
            out.chart, out.chart_discard = _valida_chart(plan.get("chart"), res)
            out.answer = _resposta_escalar(plan, res, out.attempts, question) or ""
            if not out.answer and not history and not contexto_tema:
                out.answer = _resposta_contagens(out) or ""
            return out

    # -- etapa 3: sintetizar resposta ---------------------------------------
    def _payload_resposta(
        self, question: str, res: QueryResult, assumptions: list[str]
    ) -> str:
        """Monta o que o modelo lê para redigir. Compartilhado com o streaming."""
        payload = (
            f"Pergunta do usuário: {question}\n\n"
            f"Query executada:\n{res.sql}\n\n"
            f"Resultado ({len(res.rows)} linhas, {res.elapsed_s:.2f}s):\n"
            f"{_format_rows(res, settings.max_rows_to_llm)}"
        )
        if assumptions:
            payload += "\n\nSuposições feitas ao montar a query:\n" + "\n".join(
                f"- {a}" for a in assumptions
            )
        if res.extra.get("hit_injected_limit"):
            payload += (
                f"\n\nATENÇÃO: o resultado bateu no limite de "
                f"{res.extra['applied_limit']} linhas aplicado automaticamente — "
                "pode haver mais linhas. Diga isso ao usuário e não apresente o "
                "conjunto como completo."
            )
        return payload

    def synthesize(
        self, question: str, res: QueryResult, assumptions: list[str]
    ) -> str:
        payload = self._payload_resposta(question, res, assumptions)
        out = complete(
            model=settings.answer_model,
            system=ANSWER_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": payload}],
            reasoning_effort="low",
        )
        return str(out).strip()

    # -- orquestração -------------------------------------------------------
    def query(self, question: str, history: list[Turn] | None = None) -> AgentResult:
        """Consulta sem síntese, usada também pelas etapas da investigação."""
        hints = self._hints(contextual_question(question, history))
        plan = self.generate_sql(question, hints, history)
        return self.execute_plan(question, plan, hints, history)

    def ask(self, question: str, history: list[Turn] | None = None) -> AgentResult:
        out = self.query(question, history)
        if out.result is not None and not out.answer:
            out.answer = self.synthesize(out.question, out.result, out.assumptions)
        return out

    # -- streaming de eventos ------------------------------------------------
    def ask_stream(
        self,
        question: str,
        history: list[Turn] | None = None,
        contexto_tema: str = "",
    ) -> Iterator[dict]:
        """Mesma orquestração de `ask`, emitindo cada evento quando acontece.

        É o que a API HTTP serve. O formato dos dicionários é o contrato com o
        frontend (`StreamEvent` em lib/types.ts) — mudar um lado exige mudar o
        outro.
        """
        def passo(id_: str, estado: str, **extra):
            return {"type": "step", "id": id_, "state": estado, **extra}

        trace_seq = 0

        def rastro(etapa: str, titulo: str, corpo: str, fmt: str = "text", **extra):
            nonlocal trace_seq
            trace_seq += 1
            return {
                "type": "trace",
                "entry": {
                    "id": f"t{trace_seq}",
                    "step": etapa,
                    "title": titulo,
                    "body": corpo,
                    "format": fmt,
                    "at": int(time.time() * 1000),
                    **extra,
                },
            }

        # ---- 1. Interpretar -------------------------------------------------
        t0 = time.perf_counter()
        yield passo("interpretar", "ativo")
        yield rastro("interpretar", "Pergunta recebida", question)
        if contexto_tema:
            yield rastro("interpretar", "Contexto do tema (blocos já fixados)", contexto_tema)
        yield rastro(
            "interpretar",
            "Instruções do sistema (schema + regras críticas)",
            self._system,
        )
        yield passo(
            "interpretar",
            "concluido",
            elapsed=round(time.perf_counter() - t0, 3),
            detail=f"{len(self._system):,} caracteres de contexto".replace(",", "."),
        )

        # ---- 2. Value linking -----------------------------------------------
        yield passo("vincular", "ativo")
        t1 = time.perf_counter()
        context = contextual_question(question, history)
        hints = self._hints(context)
        dt_link = round(time.perf_counter() - t1, 3)
        termos = _termos_da_pergunta(context)
        if hints:
            yield rastro(
                "vincular", "Códigos encontrados nas dimensões", hints, elapsed=dt_link
            )
            yield passo(
                "vincular",
                "concluido",
                elapsed=dt_link,
                detail=f"{len(termos)} termo(s): {', '.join(termos[:3])}",
            )
        else:
            yield rastro(
                "vincular",
                "Nenhum código para vincular",
                f"Termos extraídos: {', '.join(termos) if termos else '(nenhum)'}\n\n"
                "Nenhum termo da pergunta nomeia entidade clínica, então não há "
                "códigos a sugerir. É o esperado em perguntas puramente analíticas.",
                elapsed=dt_link,
            )
            yield passo(
                "vincular",
                "pulado",
                elapsed=dt_link,
                detail="nenhuma entidade clínica na pergunta",
            )

        # ---- 3. Gerar SQL ---------------------------------------------------
        yield passo("gerar-sql", "ativo")
        t2 = time.perf_counter()
        try:
            plan = self.generate_sql(question, hints, history, contexto_tema)
        except Exception as exc:  # noqa: BLE001
            yield passo("gerar-sql", "falhou")
            yield {
                "type": "failure",
                "kind": "rede",
                "message": f"Falha ao falar com o modelo: {exc}",
            }
            return
        dt_gen = round(time.perf_counter() - t2, 3)
        yield rastro(
            "gerar-sql",
            "Esclarecimento antecipado" if plan.get("atalho") else "Plano devolvido pelo modelo",
            json.dumps(plan, ensure_ascii=False, indent=2),
            "json",
            elapsed=dt_gen,
        )

        # A prévia do plano está no rastro. Só publicamos SQL e metadados
        # definitivos depois do reparo, inclusive se ele mudar a ação.
        sql_gerado = _clean_sql(plan.get("sql", ""))
        if plan.get("esclarecer_geografia"):
            detalhe = "esclarecer o recorte geográfico"
        elif not plan.get("answerable", True):
            detalhe = "a base não tem o dado pedido"
        else:
            detalhe = f"{len(sql_gerado.splitlines())} linhas de SQL"
        yield passo("gerar-sql", "concluido", elapsed=dt_gen, detail=detalhe)

        # ---- 4. Executar ----------------------------------------------------
        if sql_gerado:
            yield passo("executar", "ativo")
        try:
            out = self.execute_plan(question, plan, hints, history, contexto_tema)
        except Exception as exc:
            yield passo("executar", "falhou")
            yield {"type": "failure", "kind": "rede", "message": f"Falha ao corrigir: {exc}"}
            return
        if out.errors:
            yield rastro("executar", "Erros nas tentativas de SQL", "\n\n".join(out.errors))
        if out.semantic_review:
            yield rastro("executar", "Verificação de consistência semântica", out.semantic_review)
        if out.continuity:
            yield {"type": "continuity", "continuity": out.continuity}
        if out.assumptions:
            yield {"type": "assumptions", "assumptions": out.assumptions}
        if not out.answerable:
            yield passo("executar", "pulado" if not out.attempts else "concluido")
            yield passo("resumir", "ativo")
            yield {"type": "clarify_geography" if out.clarify_geography else "refused"}
            for pedaco in _fatiar(out.answer):
                yield {"type": "token", "text": pedaco}
            yield passo("resumir", "concluido")
            yield {"type": "done"}
            return
        yield {"type": "sql", "sql": out.sql}
        res = out.result
        if res is None:
            yield passo("executar", "falhou")
            yield {"type": "failure", "kind": "sql", "message": out.answer}
            return

        yield rastro("executar", "SQL enviado ao DuckDB (com LIMIT de segurança)", res.sql, "sql")
        yield passo(
            "executar",
            "concluido",
            elapsed=round(res.elapsed_s, 3),
            detail=f"{len(res.rows):,} linha(s) em {res.elapsed_s:.2f}s".replace(",", "."),
        )
        yield {
            "type": "result",
            "result": {
                "columns": res.columns,
                "rows": linhas_json(res.rows[:500]),
                "nRows": len(res.rows),
                "elapsed": round(res.elapsed_s, 3),
                "truncated": len(res.rows) > 500 or bool(res.extra.get("hit_injected_limit")),
            },
        }

        spec, descarte = out.chart, out.chart_discard
        if spec:
            yield {"type": "chart", "chart": spec}
            yield rastro("executar", "Gráfico declarado pelo agente", json.dumps(spec, ensure_ascii=False, indent=2), "json")
        elif descarte:
            yield rastro("executar", "Gráfico descartado", descarte)

        # ---- 5. Resumir -----------------------------------------------------
        yield passo("resumir", "ativo")
        direct = out.answer
        if not direct:
            yield rastro("resumir", "Instruções de redação da resposta", ANSWER_SYSTEM_PROMPT)
        t3 = time.perf_counter()
        try:
            chunks = (direct,) if direct else self.synthesize_streaming(out.question, res, out.assumptions)
            for pedaco in chunks:
                yield {"type": "token", "text": pedaco}
        except Exception as exc:  # noqa: BLE001
            yield passo("resumir", "falhou")
            yield {"type": "failure", "kind": "rede", "message": f"Falha ao redigir: {exc}"}
            return
        yield passo("resumir", "concluido", elapsed=round(time.perf_counter() - t3, 3))
        yield {"type": "done"}

    def synthesize_streaming(
        self, question: str, res: QueryResult, assumptions: list[str]
    ) -> Iterator[str]:
        """Versão em streaming de `synthesize`, com o mesmo prompt."""
        return complete_streaming(
            model=settings.answer_model,
            system=ANSWER_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": self._payload_resposta(question, res, assumptions)}],
            reasoning_effort="low",
        )


_FORMAS = {
    "linha",
    "barra",
    "barra_horizontal",
    "pizza",
    "dispersao",
    "heatmap",
    "empilhada_100",
}


def _continuidade(plan: dict) -> dict | None:
    """Normaliza o campo `continuidade`, quando ele existe.

    Só existe quando houve histórico — sem histórico o schema nem o pede. O
    evento serve para a interface mostrar o que o agente fez com a pergunta
    anterior: qual recorte ele manteve e, principalmente, qual descartou. Um
    filtro descartado em silêncio é como uma resposta sobre outro assunto passa
    por resposta certa.
    """
    bruto = plan.get("continuidade")
    if not isinstance(bruto, dict):
        return None
    tipo = str(bruto.get("tipo") or "").strip()
    if tipo not in ("acompanhamento", "nova"):
        return None
    def limpa(xs) -> list[str]:
        # O modelo escreve "nenhum — mantive tudo" DENTRO de `descartado` em vez
        # de deixar a lista vazia. Sem este filtro o chip anuncia
        # "Não manteve: nenhum — mantive tudo", que diz o contrário do que é.
        vazio = ("nenhum", "nenhuma", "não descartei", "nao descartei", "n/a", "-")
        saida = []
        for x in xs or []:
            t = str(x).strip()
            if not t or t.lower().lstrip("—- ").startswith(vazio):
                continue
            saida.append(t)
        return saida

    return {
        "kind": tipo,
        "kept": limpa(bruto.get("herdado")),
        "dropped": limpa(bruto.get("descartado")),
    }


def _valida_chart(bruto: object, res: QueryResult) -> tuple[dict | None, str]:
    """Confere a declaração do modelo contra o resultado que o banco devolveu.

    O modelo pode alucinar um nome de coluna, pedir pizza com 40 fatias ou
    apontar `y` para uma coluna de texto. Em qualquer desses casos é melhor não
    ter gráfico nenhum do que ter um gráfico errado — a mesma regra que vale
    para os números da resposta. Devolve (spec, motivo_do_descarte).
    """
    if not isinstance(bruto, dict):
        return None, ""
    forma = str(bruto.get("kind") or "nenhum")
    if forma == "nenhum":
        return None, (bruto.get("reason") or "").strip()
    if forma not in _FORMAS:
        return None, f"Forma desconhecida: {forma!r}."
    if not res.rows:
        return None, "A consulta não devolveu linhas."

    # A comparação é sem distinção de caixa: o alias do SELECT pode voltar do
    # DuckDB com outra capitalização.
    por_nome = {c.lower(): c for c in res.columns}

    def coluna(chave: str) -> str | None:
        nome = str(bruto.get(chave) or "").strip()
        return por_nome.get(nome.lower())

    x, y = coluna("x"), coluna("y")
    if x is None or y is None:
        faltando = [
            f"{k}={bruto.get(k)!r}" for k in ("x", "y") if por_nome.get(str(bruto.get(k) or "").lower()) is None
        ]
        return None, f"Coluna inexistente no resultado ({', '.join(faltando)}). Colunas: {', '.join(res.columns)}."

    iy = res.columns.index(y)
    if not all(isinstance(linha[iy], (int, float, Decimal)) and not isinstance(linha[iy], bool) for linha in res.rows):
        return None, f"A coluna {y!r} do eixo de valor não é numérica."

    if forma == "pizza" and len(res.rows) > 6:
        forma = "barra_horizontal"

    spec = {
        "kind": forma,
        "x": x,
        "y": y,
        "series": coluna("series"),
        "title": str(bruto.get("title") or "").strip(),
        "reason": str(bruto.get("reason") or "").strip(),
    }
    return spec, ""


def _fatiar(texto: str, por: int = 2) -> Iterator[str]:
    """Quebra um texto pronto em pedaços, para a recusa também chegar fluindo."""
    partes = re.findall(r"\s*\S+", texto)
    for i in range(0, len(partes), por):
        yield "".join(partes[i : i + por])


class ChatSession:
    """Envelope com estado sobre o agente, para conversa multi-turno.

    A avaliação usa `TextToSQLAgent.ask` direto (sem estado, cada caso isolado);
    a CLI usa esta classe para que "e em 2020?" funcione.
    """

    def __init__(self, agent: TextToSQLAgent | None = None):
        self.agent = agent or TextToSQLAgent()
        self.history: list[Turn] = []

    def ask(self, question: str) -> AgentResult:
        result = self.agent.ask(question, history=self.history)
        if result.clarify_geography or (result.sql and result.result is not None):
            self.history.append(Turn(question, result.sql, result.clarify_geography))
            self.history = self.history[-HISTORY_TURNS:]
        return result

    def reset(self) -> None:
        self.history.clear()
