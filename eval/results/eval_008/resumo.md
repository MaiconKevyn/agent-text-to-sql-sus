# Execução 8 · sihrd9-v2.1

- 2026-12-18T12:09:04-03:00 · SQL `gpt-6-luna` · resposta `gpt-6-luna`
- 211.824.495 internações · DuckDB 1.5.5 · 8 solicitações em paralelo no máximo
- `python -m eval.rescore eval/results/eval_007/relatorio.json --revisar`
- Os tempos e as respostas pertencem à execução 7. A revisão não chamou o modelo.
- Reavaliação offline da execução 7 · mesmas respostas
- Também presentes nos exemplos do prompt — `demo_mulheres_2019`

## Resultado

| | |
|---|---|
| Critérios automáticos completos | 258/272 (94.9%) |
| Ação esperada | 272/272 (100.0%) |
| Critérios completos sem exemplos literais | 257/271 (94.8%) |
| SQL executado | 266/266 (100.0%) |
| Resultados iguais nas colunas exigidas | 252/266 (94.7%) |
| Mesmas linhas e mesma largura | 177/266 (66.5%) |
| Resultado e requisitos de texto | 252/266 (94.7%) |
| Ação de recusa | 6/6 (100.0%) |
| Recusa com termos exigidos | 6/6 (100.0%) |
| Exceções | 0 |
| Mediana e p95 por chamada | 7.87 s e 19.98 s |
| Duração do lote após pré-validação | 314.71 s |

Os tempos incluem espera por recursos compartilhados e excluem os gabaritos. O critério de resultado aceita colunas extras e preserva todas as linhas. A checagem textual verifica presença de resposta e termos exigidos em casos específicos. Equivalência lógica do SQL e qualidade integral do texto exigem revisão separada.

## Por categoria

| categoria | acertos |
|---|---|
| taxa | 22/25 (88.0%) |
| agregacao_simples | 21/23 (91.3%) |
| filtro | 54/58 (93.1%) |
| agregacao_complexa | 42/44 (95.5%) |
| join_dimensao | 77/80 (96.2%) |
| armadilha | 9/9 (100.0%) |
| dominio | 3/3 (100.0%) |
| irrespondivel | 6/6 (100.0%) |
| temporal | 24/24 (100.0%) |

## Falhas · 14

- `agg_valor_total` **[RESULTADO≠]** — Qual o valor total gasto com internações em toda a base?
- `gt_gt039` **[RESULTADO≠]** — Quais são as três causas de morte mais frequentes entre mulheres? Use as altas de 2008 a 2014 com causa registrada e informe código, descrição e quantidade.
- `gt_gt044` **[RESULTADO≠]** — Qual o custo médio de UTI por faixa etária dos pacientes? Use as faixas Menor (até 17), Adulto (18 a 59) e Idoso (60+), apenas com custo positivo. Respeite os rótulos das faixas indicadas.
- `gt_gt053` **[RESULTADO≠]** — Qual o valor total gasto em internações?
- `gt_gt099` **[RESULTADO≠]** — Qual a soma dos valores positivos de UTI?
- `gt_gt110` **[RESULTADO≠]** — Qual o total gasto em serviços profissionais nas internações?
- `gt_gt115` **[RESULTADO≠]** — Qual o hospital com maior receita total por especialidade médica, considerando apenas hospitais com mais de 500 internações na especialidade? Use o código numérico da especialidade do leito no registro da internação. Identifique o hospital pelo CNES. Inclua a receita total.
- `gt_gt141` **[RESULTADO≠]** — Quantas internacoes por diabetes foram registradas?
- `gt_gt179` **[RESULTADO≠]** — Qual a taxa de mortalidade por raca/cor identificada? Informe também os totais de internações e óbitos por grupo. Expresse a taxa em percentual.
- `gt_gt187` **[RESULTADO≠]** — Qual o valor total de internacoes por estado de residencia MA e RS?
- `gt_gt198` **[RESULTADO≠]** — Quais capitulos CID tem maior custo total de internacoes? Inclua também os casos sem capítulo cadastrado. Ordene pela métrica principal em ordem decrescente. Se faltar o capítulo, use 'Sem capítulo conhecido'.
- `gt_gt220` **[RESULTADO≠]** — Qual a distribuicao mensal percentual das internacoes respiratorias e nao respiratorias? Considere a data de internação (entrada). Use o total do próprio mês como denominador. Inclua a contagem de internações de cada grupo.
- `gt_gt222` **[RESULTADO≠]** — Quais os 10 municípios de residência com maior taxa de internações por mil habitantes em 2021? Mostre código e taxa com população do ano, reunindo o DF em Brasília.
- `gt_gt231` **[RESULTADO≠]** — Qual percentual de internacoes possui diagnostico secundario preenchido por ano e por desfecho? Considere qualquer diagnóstico secundário registrado nos campos disponíveis em cada período. Inclua os totais de internações e de registros com diagnóstico secundário.

---

O detalhe caso a caso — SQL previsto, linhas devolvidas, erros — está em
`relatorio.json`, ao lado deste arquivo.
