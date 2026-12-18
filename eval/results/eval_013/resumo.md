# Execução 13 · sihrd9-controle-v1

- 2026-12-18T17:08:29-03:00 · SQL `gpt-6-luna` · resposta `gpt-6-luna`
- 211.824.495 internações · DuckDB 1.5.5 · 4 solicitações em paralelo no máximo
- `python -m eval.run_eval --controle --workers 4 --nota 'Etapa 2.2 controle'`

## Resultado

| | |
|---|---|
| Critérios automáticos completos | 12/12 (100.0%) |
| Ação esperada | 12/12 (100.0%) |
| SQL executado | 6/6 (100.0%) |
| Resultados iguais nas colunas exigidas | 6/6 (100.0%) |
| Mesmas linhas e mesma largura | 6/6 (100.0%) |
| Resultado e requisitos de texto | 6/6 (100.0%) |
| Ação de recusa | 4/4 (100.0%) |
| Recusa com termos exigidos | 4/4 (100.0%) |
| Esclarecimento com as duas perspectivas | 2/2 (100.0%) |
| Exceções | 0 |
| Mediana e p95 por chamada | 6.13 s e 8.09 s |
| Duração do lote após pré-validação | 20.79 s |

Os tempos incluem espera por recursos compartilhados e excluem os gabaritos. O critério de resultado aceita colunas extras e preserva todas as linhas. A checagem textual verifica presença de resposta e termos exigidos em casos específicos. Equivalência lógica do SQL e qualidade integral do texto exigem revisão separada.

## Por categoria

| categoria | acertos |
|---|---|
| filtro | 2/2 (100.0%) |
| geografia | 2/2 (100.0%) |
| irrespondivel | 4/4 (100.0%) |
| join_dimensao | 2/2 (100.0%) |
| taxa | 1/1 (100.0%) |
| temporal | 1/1 (100.0%) |

---

O detalhe caso a caso — SQL previsto, linhas devolvidas, erros — está em
`relatorio.json`, ao lado deste arquivo.
