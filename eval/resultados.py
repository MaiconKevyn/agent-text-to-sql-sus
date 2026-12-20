"""Uma pasta por medição, com relatório local, resumo e índice por versão."""

from __future__ import annotations

import json
import re
from pathlib import Path

RESULTADOS = Path(__file__).resolve().parent / "results"
_NOME = re.compile(r"^eval_(\d+)$")


def execucoes() -> list[Path]:
    """As pastas de execução existentes, da mais antiga para a mais nova."""
    if not RESULTADOS.is_dir():
        return []
    achadas = [
        (int(m.group(1)), p) for p in RESULTADOS.iterdir() if (m := _NOME.match(p.name))
    ]
    return [p for _, p in sorted(achadas)]


def proximo_numero() -> int:
    """O número desta execução: o maior já usado, mais um.

    Contar as pastas existentes daria o número errado depois de apagar uma do
    meio — duas execuções acabariam com o mesmo número, e a que chegasse depois
    sobrescreveria a anterior. O maior + 1 nunca colide.
    """
    usados = [int(m.group(1)) for p in execucoes() if (m := _NOME.match(p.name))]
    return max(usados, default=0) + 1


def ultimo_relatorio() -> Path | None:
    """O `relatorio.json` da execução mais recente, ou `None` se não houver.

    É o que `rescore.py` e `disambiguate.py` usam quando ninguém passa caminho.
    Antes eles apontavam para um `eval_report.json` fixo; com uma pasta por
    execução, "o último" deixa de ser um lugar e passa a ser uma pergunta.
    """
    for pasta in reversed(execucoes()):
        alvo = pasta / "relatorio.json"
        if alvo.is_file():
            return alvo
    return None


def abrir_execucao() -> tuple[Path, int]:
    """Cria a pasta desta execução e devolve (caminho, número)."""
    n = proximo_numero()
    pasta = RESULTADOS / f"eval_{n:03d}"
    pasta.mkdir(parents=True, exist_ok=False)
    return pasta, n


# --------------------------------------------------------------------------- #
# O resumo legível
# --------------------------------------------------------------------------- #
def escrever_resumo(pasta: Path, dados: dict, comando: str, nota: str = "") -> Path:
    """O `resumo.md`: o que se quer saber sem abrir 400 KB de JSON.

    Traz o comando que produziu a execução, e é isso que torna um número
    comparável com outro: `--limit 20` e a rodada completa produzem acurácias
    que não se comparam, e sem o comando registrado ninguém lembra qual foi qual
    três semanas depois.
    """
    r = dados["results"]
    falhas = [x for x in r if not x["correct"]]
    sql = [x for x in r if x["expected_action"] == "sql"]
    refusals = [x for x in r if x["expected_action"] == "recusar"]
    geo = [x for x in r if x["expected_action"] == "esclarecer"]
    seen = [x for x in r if x["in_prompt"]]

    def pct(a, b):
        return f"{a}/{b} ({100 * a / b:.1f}%)" if b else "—"

    def row(label, group, key="correct"):
        return f"| {label} | {pct(sum(bool(x[key]) for x in group), len(group))} |"

    population = f"{dados['base'][0]:,}".replace(",", ".")
    linhas = [
        f"# Execução {dados['run']} · {dados['benchmark']}",
        "",
        f"- {dados['timestamp']} · SQL `{dados['model']}` · resposta `{dados['answer_model']}`",
        f"- {population} internações · DuckDB {dados['duckdb']} · {dados['workers']} solicitações em paralelo no máximo",
        f"- `{comando}`",
    ]
    if dados.get("source_run"):
        linhas.append(
            f"- Os tempos e as respostas pertencem à execução {dados['source_run']}. A revisão não chamou o modelo."
        )
    if nota and "--nota" not in comando:
        linhas.append(f"- {nota}")
    if dados["skipped"]:
        linhas.append(f"- Rodada parcial com {dados['skipped']} casos de fora.")
    if seen:
        linhas.append(
            "- Também presentes nos exemplos do prompt — "
            + ", ".join(f"`{x['id']}`" for x in seen)
        )
    resultado = [
        row("Critérios automáticos completos", r),
        row("Ação esperada", r, "action_ok"),
    ]
    if seen:
        resultado.append(
            row(
                "Critérios completos sem exemplos literais",
                [x for x in r if not x["in_prompt"]],
            )
        )
    if sql:
        resultado.extend(
            [
                row("SQL executado", sql, "sql_executed"),
                row("Resultados iguais nas colunas exigidas", sql, "result_ok"),
                f"| Mesmas linhas e mesma largura | {pct(sum(x.get('match_mode') == 'exato' for x in sql), len(sql))} |",
                row("Resultado e requisitos de texto", sql),
            ]
        )
    if refusals:
        resultado.extend(
            [
                row("Ação de recusa", refusals, "action_ok"),
                row("Recusa com termos exigidos", refusals),
            ]
        )
    if geo:
        resultado.append(row("Esclarecimento com as duas perspectivas", geo))
    resultado.append(f"| Exceções | {sum(x['action'] == 'erro' for x in r)} |")
    if dados.get("p95_s") is not None:
        resultado.append(
            f"| Mediana e p95 por chamada | {dados['median_s']:.2f} s e {dados['p95_s']:.2f} s |"
        )
    resultado.append(
        f"| Duração do lote após pré-validação | {dados['elapsed_s']:.2f} s |"
    )

    linhas += [
        "",
        "## Resultado",
        "",
        "| | |",
        "|---|---|",
        *resultado,
        "",
        "Os tempos incluem espera por recursos compartilhados e excluem os gabaritos. "
        "O critério de resultado aceita colunas extras e preserva todas as linhas. "
        "A checagem textual verifica presença de resposta e termos exigidos em casos específicos. "
        "Equivalência lógica do SQL e qualidade integral do texto exigem revisão separada.",
        "",
        "## Por categoria",
        "",
        "| categoria | acertos |",
        "|---|---|",
    ]
    for cat, (ok, total) in sorted(
        dados["by_category"].items(), key=lambda kv: kv[1][0] / kv[1][1]
    ):
        linhas.append(f"| {cat} | {pct(ok, total)} |")

    if dados.get("sql_by_difficulty"):
        linhas += [
            "",
            "## Consultas por dificuldade",
            "",
            "| Nível | Resultado SQL | Resultado e texto |",
            "|---|---:|---:|",
        ]
        for level, counts in dados["sql_by_difficulty"].items():
            n = counts["n"]
            linhas.append(
                f"| {level} | {pct(counts['result_ok'], n)} | {pct(counts['correct'], n)} |"
            )
    if falhas:
        linhas += ["", f"## Falhas · {len(falhas)}", ""]
        for x in falhas:
            linhas.append(f"- `{x['id']}` **[{x['status']}]** — {x['question']}")

    linhas += [
        "",
        "---",
        "",
        "O detalhe caso a caso — SQL previsto, linhas devolvidas, erros — está em",
        "`relatorio.json`, ao lado deste arquivo.",
        "",
    ]
    destino = pasta / "resumo.md"
    destino.write_text("\n".join(linhas), encoding="utf-8")
    return destino


# --------------------------------------------------------------------------- #
# O índice
# --------------------------------------------------------------------------- #
CABECALHO = """# Execuções da avaliação

Compare apenas medições do mesmo conjunto, versão, base e recorte.
A série histórica anterior à SIHRD9 usa outro esquema, outro critério e outras referências.
A coluna de execução considera apenas casos com SQL. A coluna geral inclui as exigências de texto.
O controle tem conjunto e denominador próprios.

| # | quando | conjunto | modelo | casos | geral | execução | recusa | nota |
|---|---|---|---|---|---|---|---|---|
"""


def reescrever_indice() -> Path:
    """Refaz o índice inteiro a partir das pastas.

    Reconstruir em vez de acrescentar uma linha: assim apagar uma pasta de
    execução some do índice sozinho, e um índice que mente sobre o que existe é
    pior que índice nenhum.
    """
    linhas = []
    destino = RESULTADOS / "indice.md"
    antigas = {}
    if destino.exists():
        for linha in destino.read_text(encoding="utf-8").splitlines():
            if m := re.match(r"^\| (?:\[(\d+)\].*?|([0-9]+)) \|", linha):
                if linha.count("|") == 9:
                    linha = linha.replace(" | `", " | legado | `", 1)
                antigas[int(m.group(1) or m.group(2))] = linha
    for pasta in reversed(execucoes()):
        try:
            d = json.loads((pasta / "relatorio.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            num = int(pasta.name.removeprefix("eval_"))
            linhas.append(
                antigas.get(
                    num, f"| {num} | — | — | — | — | — | — | — | relatório ausente |"
                )
            )
            continue
        n = pasta.name.removeprefix("eval_").lstrip("0") or "0"
        quando = d.get("timestamp", "")[:16].replace("T", " ")
        p = lambda v: f"{100 * v:.1f}%" if isinstance(v, (int, float)) else "—"  # noqa: E731
        # Um "—" na coluna de recusa é ambíguo: pode ser que a amostra não tinha
        # irrespondíveis, ou que alguém os excluiu de propósito. A segunda muda
        # como se lê a linha inteira, então ela se nomeia — e é o ÚNICO lugar
        # que a nomeia, para não haver dois sinais dizendo a mesma coisa.
        modo = d.get("recusa", "inclui")
        recusa = "excluída" if modo == "exclui" else p(d.get("refusal_accuracy"))
        parcial = d.get("skipped") or (
            not d.get("benchmark") and d.get("n_cases") != 272
        )
        tamanho = str(d.get("n_cases", "?")) + (" (parcial)" if parcial else "")
        nota = (d.get("note") or "").replace("|", "/").replace("\n", " ")
        linhas.append(
            f"| [{n}]({pasta.name}/resumo.md) | {quando} | {d.get('benchmark', 'legado')} | `{d.get('model', '?')}` | {tamanho} | "
            f"{p(d.get('accuracy'))} | {p(d.get('execution_accuracy'))} | "
            f"{recusa} | {nota} |"
        )

    RESULTADOS.mkdir(parents=True, exist_ok=True)
    destino = RESULTADOS / "indice.md"
    destino.write_text(CABECALHO + "\n".join(linhas) + "\n", encoding="utf-8")
    return destino
