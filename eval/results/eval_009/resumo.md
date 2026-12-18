# Execução 9 · sihrd9-v2.2

- 2026-12-18T12:11:18-03:00 · SQL `gpt-6-luna` · resposta `gpt-6-luna`
- 211.824.495 internações · DuckDB 1.5.5 · 8 solicitações em paralelo no máximo
- `python -m eval.rescore eval/results/eval_007/relatorio.json --revisar`
- Os tempos e as respostas pertencem à execução 7. A revisão não chamou o modelo.
- Reavaliação offline da execução 7 · mesmas respostas
- Também presentes nos exemplos do prompt — `demo_mulheres_2019`

## Resultado

| | |
|---|---|
| Critérios automáticos completos | 260/272 (95.6%) |
| Ação esperada | 272/272 (100.0%) |
| Critérios completos sem exemplos literais | 259/271 (95.6%) |
| SQL executado | 266/266 (100.0%) |
| Resultados iguais nas colunas exigidas | 254/266 (95.5%) |
| Mesmas linhas e mesma largura | 178/266 (66.9%) |
| Resultado e requisitos de texto | 254/266 (95.5%) |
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
| filtro | 55/58 (94.8%) |
| join_dimensao | 77/80 (96.2%) |
| agregacao_complexa | 43/44 (97.7%) |
| armadilha | 9/9 (100.0%) |
| dominio | 3/3 (100.0%) |
| irrespondivel | 6/6 (100.0%) |
| temporal | 24/24 (100.0%) |

## Falhas · 12

- `agg_valor_total` **[RESULTADO≠]** — Qual o valor total gasto com internações em toda a base?
- `gt_gt039` **[RESULTADO≠]** — Quais são as três causas de morte mais frequentes entre mulheres? Use as altas de 2008 a 2014 com causa registrada e informe código, descrição e quantidade.
- `gt_gt053` **[RESULTADO≠]** — Qual o valor total gasto em internações?
- `gt_gt099` **[RESULTADO≠]** — Qual a soma dos valores positivos de UTI?
- `gt_gt110` **[RESULTADO≠]** — Qual o total gasto em serviços profissionais nas internações?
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
