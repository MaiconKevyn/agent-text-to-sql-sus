# Execução 11 · sihrd9-v2.2

- 2026-12-18T12:32:26-03:00 · SQL `gpt-6-luna` · resposta `gpt-6-luna`
- 211.824.495 internações · DuckDB 1.5.5 · 8 solicitações em paralelo no máximo
- `python -m eval.run_eval --workers 8 --nota 'Etapa 2, SIHRD9 v2.2, sem decision models'`
- Também presentes nos exemplos do prompt — `demo_mulheres_2019`

## Resultado

| | |
|---|---|
| Critérios automáticos completos | 250/272 (91.9%) |
| Ação esperada | 272/272 (100.0%) |
| Critérios completos sem exemplos literais | 249/271 (91.9%) |
| SQL executado | 266/266 (100.0%) |
| Resultados iguais nas colunas exigidas | 244/266 (91.7%) |
| Mesmas linhas e mesma largura | 176/266 (66.2%) |
| Resultado e requisitos de texto | 244/266 (91.7%) |
| Ação de recusa | 6/6 (100.0%) |
| Recusa com termos exigidos | 6/6 (100.0%) |
| Exceções | 0 |
| Mediana e p95 por chamada | 7.33 s e 18.97 s |
| Duração do lote após pré-validação | 301.26 s |

Os tempos incluem espera por recursos compartilhados e excluem os gabaritos. O critério de resultado aceita colunas extras e preserva todas as linhas. A checagem textual verifica presença de resposta e termos exigidos em casos específicos. Equivalência lógica do SQL e qualidade integral do texto exigem revisão separada.

## Por categoria

| categoria | acertos |
|---|---|
| taxa | 21/25 (84.0%) |
| agregacao_complexa | 38/44 (86.4%) |
| join_dimensao | 73/80 (91.2%) |
| agregacao_simples | 21/23 (91.3%) |
| filtro | 55/58 (94.8%) |
| armadilha | 9/9 (100.0%) |
| dominio | 3/3 (100.0%) |
| irrespondivel | 6/6 (100.0%) |
| temporal | 24/24 (100.0%) |

## Falhas · 22

- `agg_valor_total` **[RESULTADO≠]** — Qual o valor total gasto com internações em toda a base?
- `demo_idade_media_por_sexo` **[RESULTADO≠]** — Qual a idade média dos pacientes internados, por sexo?
- `unans_leitos` **[RESULTADO≠]** — Quantos leitos SUS constam por código de município em 2021? Mostre todos os códigos e os totais cadastrados.
- `gt_gt028` **[RESULTADO≠]** — Quais sao os 10 municípios com mais de 100 internações com a maior taxa de mortalidade? Use o local de residência do paciente. Considere apenas municípios com correspondência no cadastro e mostre nome e UF. Informe também os totais de internações e óbitos por grupo.
- `gt_gt043` **[RESULTADO≠]** — Quantas internações tiveram tanto diagnóstico principal quanto secundário? Considere qualquer diagnóstico secundário registrado nos campos disponíveis em cada período. Exija também um diagnóstico principal preenchido.
- `gt_gt053` **[RESULTADO≠]** — Qual o valor total gasto em internações?
- `gt_gt072` **[RESULTADO≠]** — Qual o total de internações para o estado do Maranhão e para o estado do Rio Grande do Sul? Use o local de residência do paciente.
- `gt_gt089` **[RESULTADO≠]** — Quais os dez hospitais com maior percentual de óbitos em internações obstétricas, com mais de 500 dessas internações? Retorne CNES e percentual. Use a especialidade obstétrica do leito.
- `gt_gt110` **[RESULTADO≠]** — Qual o total gasto em serviços profissionais nas internações?
- `gt_gt113` **[RESULTADO≠]** — Quais são os 10 municípios do RS com taxa de mortalidade acima da média estadual (considerando apenas municípios com mais de 500 internações)? Use o local de residência do paciente. Inclua a contagem de internações de cada grupo.
- `gt_gt115` **[RESULTADO≠]** — Qual o hospital com maior receita total por especialidade médica, considerando apenas hospitais com mais de 500 internações na especialidade? Use o código numérico da especialidade do leito no registro da internação. Identifique o hospital pelo CNES. Inclua a receita total.
- `gt_gt120` **[RESULTADO≠]** — Qual o total e o percentual de internações por doenças respiratórias (CID J%) em cada trimestre do ano no estado do RS? Considere a data de internação (entrada). Use o local de residência do paciente. Calcule a participação no total respiratório dos quatro trimestres somados.
- `gt_gt133` **[RESULTADO≠]** — Em qual mês de cada ano (2008-2023) ocorreu o maior número de internações em UTI? Considere a data de internação (entrada).
- `gt_gt141` **[RESULTADO≠]** — Quantas internacoes por diabetes foram registradas?
- `gt_gt179` **[RESULTADO≠]** — Qual a taxa de mortalidade por raca/cor identificada? Informe também os totais de internações e óbitos por grupo. Expresse a taxa em percentual.
- `gt_gt187` **[RESULTADO≠]** — Qual o valor total de internacoes por estado de residencia MA e RS?
- `gt_gt198` **[RESULTADO≠]** — Quais capitulos CID tem maior custo total de internacoes? Inclua também os casos sem capítulo cadastrado. Ordene pela métrica principal em ordem decrescente. Se faltar o capítulo, use 'Sem capítulo conhecido'.
- `gt_gt200` **[RESULTADO≠]** — Qual a distribuicao de internacoes por tipo de UTI registrada?
- `gt_gt213` **[RESULTADO≠]** — Como a taxa de mortalidade compara internacoes de urgencia e eletivas por faixa etaria? Use as faixas <18, 18-39, 40-59, 60-79 e 80+. Informe também os totais de internações e óbitos por grupo. Respeite os rótulos das faixas indicadas. Expresse a taxa em percentual.
- `gt_gt220` **[RESULTADO≠]** — Qual a distribuicao mensal percentual das internacoes respiratorias e nao respiratorias? Considere a data de internação (entrada). Use o total do próprio mês como denominador. Inclua a contagem de internações de cada grupo.
- `gt_gt222` **[RESULTADO≠]** — Quais os 10 municípios de residência com maior taxa de internações por mil habitantes em 2021? Mostre código e taxa com população do ano, reunindo o DF em Brasília.
- `gt_gt231` **[RESULTADO≠]** — Qual percentual de internacoes possui diagnostico secundario preenchido por ano e por desfecho? Considere qualquer diagnóstico secundário registrado nos campos disponíveis em cada período. Inclua os totais de internações e de registros com diagnóstico secundário.

---

O detalhe caso a caso — SQL previsto, linhas devolvidas, erros — está em
`relatorio.json`, ao lado deste arquivo.
