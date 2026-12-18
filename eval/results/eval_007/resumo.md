# Execução 7 · sihrd9-v2

- 2026-12-18T12:06:45-03:00 · SQL `gpt-6-luna` · resposta `gpt-6-luna`
- 211.824.495 internações · DuckDB 1.5.5 · 8 solicitações em paralelo no máximo
- `python -m eval.run_eval --workers 8 --nota 'SIHRD9 v2 · baseline antes da refatoração'`
- Também presentes nos exemplos do prompt — `demo_mulheres_2019`

## Resultado

| | |
|---|---|
| Critérios automáticos completos | 249/272 (91.5%) |
| Ação esperada | 272/272 (100.0%) |
| Critérios completos sem exemplos literais | 248/271 (91.5%) |
| SQL executado | 266/266 (100.0%) |
| Resultados iguais nas colunas exigidas | 243/266 (91.4%) |
| Mesmas linhas e mesma largura | 175/266 (65.8%) |
| Resultado e requisitos de texto | 243/266 (91.4%) |
| Ação de recusa | 6/6 (100.0%) |
| Recusa com termos exigidos | 6/6 (100.0%) |
| Exceções | 0 |
| Mediana e p95 por chamada | 7.87 s e 19.98 s |
| Duração do lote após pré-validação | 314.71 s |

Os tempos incluem espera por recursos compartilhados e excluem os gabaritos. O critério de resultado aceita colunas extras e preserva todas as linhas. A checagem textual verifica presença de resposta e termos exigidos em casos específicos. Equivalência lógica do SQL e qualidade integral do texto exigem revisão separada.

## Por categoria

| categoria | acertos |
|---|---|
| taxa | 21/25 (84.0%) |
| agregacao_complexa | 38/44 (86.4%) |
| agregacao_simples | 21/23 (91.3%) |
| filtro | 53/58 (91.4%) |
| join_dimensao | 74/80 (92.5%) |
| armadilha | 9/9 (100.0%) |
| dominio | 3/3 (100.0%) |
| irrespondivel | 6/6 (100.0%) |
| temporal | 24/24 (100.0%) |

## Falhas · 23

- `agg_valor_total` **[RESULTADO≠]** — Qual o valor total gasto com internações em toda a base?
- `gt_gt039` **[RESULTADO≠]** — Quais são as três causas de morte mais frequentes entre mulheres? Use as altas de 2008 a 2014 com causa registrada e informe código, descrição e quantidade.
- `gt_gt043` **[RESULTADO≠]** — Quantas internações tiveram tanto diagnóstico principal quanto secundário? Considere qualquer diagnóstico secundário registrado nos campos disponíveis em cada período. Exija também um diagnóstico principal preenchido.
- `gt_gt044` **[RESULTADO≠]** — Qual o custo médio de UTI por faixa etária dos pacientes? Use as faixas Menor (até 17), Adulto (18 a 59) e Idoso (60+), apenas com custo positivo. Respeite os rótulos das faixas indicadas.
- `gt_gt053` **[RESULTADO≠]** — Qual o valor total gasto em internações?
- `gt_gt078` **[RESULTADO≠]** — Quais são os 10 principais motivos de internação para pacientes com menos de 18 anos, entre 18 e 64 anos, e acima de 64 anos? Use os rótulos Menor de 18, 18 a 64 e 65 ou mais.
- `gt_gt083` **[RESULTADO≠]** — Qual é a taxa de mortalidade por nível de instrução no estado do RS, considerando apenas grupos com mais de 1000 internações? Restrinja aos níveis de instrução de 1 a 4. Use o local de residência do paciente. Informe também os totais de internações e óbitos por grupo.
- `gt_gt090` **[RESULTADO≠]** — Quais são os 10 diagnósticos com maior média de dias de internação (com mais de 10000 casos)? Inclua a contagem de internações de cada grupo.
- `gt_gt099` **[RESULTADO≠]** — Qual a soma dos valores positivos de UTI?
- `gt_gt110` **[RESULTADO≠]** — Qual o total gasto em serviços profissionais nas internações?
- `gt_gt115` **[RESULTADO≠]** — Qual o hospital com maior receita total por especialidade médica, considerando apenas hospitais com mais de 500 internações na especialidade? Use o código numérico da especialidade do leito no registro da internação. Identifique o hospital pelo CNES. Inclua a receita total.
- `gt_gt124` **[RESULTADO≠]** — Qual a média móvel de 3 anos de internações no estado do RS por ano (2008-2023)? Use o local de residência do paciente. Nos dois primeiros anos, use os anos disponíveis. Inclua a contagem de internações de cada grupo. Mostre o ano e os respectivos valores.
- `gt_gt141` **[RESULTADO≠]** — Quantas internacoes por diabetes foram registradas?
- `gt_gt179` **[RESULTADO≠]** — Qual a taxa de mortalidade por raca/cor identificada? Informe também os totais de internações e óbitos por grupo. Expresse a taxa em percentual.
- `gt_gt187` **[RESULTADO≠]** — Qual o valor total de internacoes por estado de residencia MA e RS?
- `gt_gt191` **[RESULTADO≠]** — Quais nacionalidades aparecem com maior volume de internacoes? Liste os 10 primeiros.
- `gt_gt198` **[RESULTADO≠]** — Quais capitulos CID tem maior custo total de internacoes? Inclua também os casos sem capítulo cadastrado. Ordene pela métrica principal em ordem decrescente. Se faltar o capítulo, use 'Sem capítulo conhecido'.
- `gt_gt203` **[RESULTADO≠]** — Como a taxa de mortalidade por doencas respiratorias compara inverno e fora do inverno por ano? Considere a data de internação (entrada). Informe também os totais de internações e óbitos por grupo. Considere junho, julho e agosto como inverno. Expresse a taxa em percentual.
- `gt_gt208` **[RESULTADO≠]** — Quais diagnosticos apresentam maior diferenca de permanencia media entre criancas e adultos, considerando diagnosticos com pelo menos 1000 internacoes em cada grupo? Liste os 10 primeiros. Use 18 anos como início da idade adulta e ordene pela diferença absoluta. Informe contagens e médias dos dois grupos. Traga a descrição do diagnóstico.
- `gt_gt220` **[RESULTADO≠]** — Qual a distribuicao mensal percentual das internacoes respiratorias e nao respiratorias? Considere a data de internação (entrada). Use o total do próprio mês como denominador. Inclua a contagem de internações de cada grupo.
- `gt_gt222` **[RESULTADO≠]** — Quais os 10 municípios de residência com maior taxa de internações por mil habitantes em 2021? Mostre código e taxa com população do ano, reunindo o DF em Brasília.
- `gt_gt230` **[RESULTADO≠]** — Qual o custo medio por dia calendario de internacao por especialidade e desfecho de morte? Inclua o dia da alta e o de entrada, calcule primeiro o valor por dia em cada internação e exija mais de mil internações por grupo. Use o código numérico da especialidade do leito no registro da internação. Inclua a contagem de internações de cada grupo.
- `gt_gt231` **[RESULTADO≠]** — Qual percentual de internacoes possui diagnostico secundario preenchido por ano e por desfecho? Considere qualquer diagnóstico secundário registrado nos campos disponíveis em cada período. Inclua os totais de internações e de registros com diagnóstico secundário.

---

O detalhe caso a caso — SQL previsto, linhas devolvidas, erros — está em
`relatorio.json`, ao lado deste arquivo.
