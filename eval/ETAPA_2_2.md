# Etapa 2.2 · Contexto, respostas diretas e custo do chat

**Recomendação — manter a 2.1 como referência.** A 2.2 acertou cinco turnos a mais em 816, com custo estimado praticamente igual. A mediana aumentou 3,50 s e o p95 aumentou 4,89 s. A regressão de velocidade apareceu nas três rodadas e nas duas ordens de execução. A meta de reduzir 10% da mediana preservando o p95 não foi atingida. O experimento permanece local em `feature/decision_engine`, sem decision models.

[Rodadas](results/etapa_22/rodadas.csv) · [Comparação por pergunta](results/etapa_22/casos.csv) · [Turnos](results/etapa_22/turnos.csv) · [Etapas](results/etapa_22/etapas.csv) · [Consumo por rodada](results/etapa_22/consumo.csv) · [Intervalos](results/etapa_22/intervalos.csv) · [Configuração](results/etapa_22/config.json)

## Três rodadas pareadas

Cada seta mostra A (2.1) → B (2.2), com 272 perguntas por versão em cada rodada. Os percentis consolidados foram calculados sobre os 816 turnos de cada versão.

| Rodada | Acertos | Mediana | p95 | USD estimados |
|---|---:|---:|---:|---:|
| 1 | 264 → 266 | 8,43 → 14,31 s | 21,54 → 27,15 s | 0,17493 → 0,18238 |
| 2 | 266 → 268 | 8,13 → 10,89 s | 20,74 → 23,78 s | 0,17479 → 0,17248 |
| 3 | 265 → 266 | 8,88 → 9,46 s | 20,59 → 25,01 s | 0,17635 → 0,17016 |
| **Consolidado** | **795 → 800** | **8,46 → 11,96 s** | **20,90 → 25,79 s** | **0,52607 → 0,52502** |

| Indicador | A · 2.1 | B · 2.2 | Δ B − A |
|---|---:|---:|---:|
| Acerto automático | 795/816 (97,43%) | 800/816 (98,04%) | +0,61 p.p. |
| Resultados SQL equivalentes | 777/798 (97,37%) | 782/798 (97,99%) | +0,63 p.p. |
| SQL executado | 798/798 | 798/798 | igual |
| Ação correta | 816/816 | 816/816 | igual |
| Recusas aceitas | 18/18 | 18/18 | igual |
| Acertos sem o exemplo presente no prompt | 792/813 | 797/813 | +5 |
| Perguntas corretas nas três rodadas | 261/272 | 264/272 | +3 |
| Chamadas de modelo | 1.288 | 1.276 | −0,93% |
| Entrada | 11.387.536 | 8.805.611 | −22,67% |
| Saída, incluindo raciocínio | 732.875 | 790.527 | +7,87% |
| Entrada + saída | 12.120.411 | 9.596.138 | −20,83% |
| Custo estimado por mil turnos | US$ 0,6447 | US$ 0,6434 | −0,20% |
| Custo estimado por mil acertos | US$ 0,6617 | US$ 0,6563 | −0,82% |

**Incerteza.** Em 2.000 reamostragens de perguntas completas, o intervalo de 95% da diferença de acurácia foi de −0,37 a +1,84 p.p. e o do custo por mil turnos foi de −US$ 0,0179 a +US$ 0,0165. Não há evidência suficiente para afirmar ganho de acurácia ou economia. Já os intervalos de mediana (+2,94 a +3,89 s) e p95 (+3,61 a +6,22 s) indicam piora neste ambiente. A 2.2 foi mais rápida em 160 pares e mais barata em 549. Em AB a mediana passou de 8,23 s para 11,76 s. Em BA passou de 8,69 s para 12,16 s.

A [medição histórica da etapa 2.1](ETAPA_2_1.md) teve 791 acertos, mediana de 8,06 s e custo estimado de US$ 0,54344. A referência desta tabela é a **reexecução contemporânea** da mesma versão. A variação entre os dois lotes reforça a importância do pareamento.

## Mudanças e efeitos

- **Contexto.** [Dicionário SIHRD9](../knowledge/sihrd9.yaml) e [renderização](../src/schema_context.py) com menos exemplos numéricos redundantes, regras mais curtas, uma lista única de tabelas proibidas e junções compactadas. Foram preservadas as 22 tabelas, as 28 regras e as cinco perguntas de exemplo. A entrada da geração diminuiu 22,49%.
- **Plano.** [Contrato de saída](../src/llm.py) com `chart: null` quando dispensável e sem justificativa obrigatória do gráfico. Mantidas as sete opções de visualização, os filtros de continuidade e a definição da métrica. O [agente](../src/agent.py) pede SQL direto, menos colunas auxiliares e apenas ressalvas pertinentes.
- **Respostas locais.** O mesmo formatador serve o chat e o streaming. Ele aceita uma medida isolada ou até cinco linhas com categoria textual distinta e uma medida numérica. Preserva as ressalvas e arredonda a apresentação com ROUND_HALF_UP. Gráficos, resultados truncados, ambíguos, com reparo ou colunas numéricas adicionais seguem para síntese. Houve 329 respostas SQL diretas em A e 342 em B, das quais 18 listas. O saldo foi de 13 sínteses a menos.
- **Filtros.** Integrado o ajuste de preenchimento de CID de morte testado na 2.1. Foram diferenciados custo positivo de UTI e passagem por UTI, código original e UF consolidada, valor monetário e quantidade, mês do calendário e série mensal. As instruções orientam a geração, sem identificar perguntas do benchmark em produção.

### Onde se perdeu tempo e por que o custo quase não mudou

| Etapa | Turnos A → B | Mediana A → B | Custo A → B em USD |
|---|---:|---:|---:|
| Vínculo | 816 → 816 | 0,008 → 0,007 s | — |
| Geração | 816 → 816 | 6,40 → 9,34 s | 0,37346 → 0,33116 |
| Validação | 798 → 798 | 0,003 → 0,003 s | — |
| Execução | 798 → 798 | 0,108 → 0,112 s | — |
| Reparo | 3 → 4 | 11,08 → 5,93 s | 0,00267 → 0,00414 |
| Síntese | 469 → 456 | 2,69 → 4,18 s | 0,14994 → 0,18973 |

A geração economizou US$ 0,04231. A síntese consumiu US$ 0,03979 adicionais e o reparo consumiu mais US$ 0,00147. Na síntese, a saída subiu de 200.505 para 312.275 tokens (+55,74%) apesar de haver menos chamadas. No fluxo inteiro, os tokens de raciocínio reportados subiram de 305.792 para 438.154 (+43,29%). Os demais tokens de saída caíram 17,49%.

O cache também influencia. Em A a geração registrou zero gravações e quase toda a entrada já estava em cache. Em B foram 82.535 tokens gravados na primeira rodada e zero nas seguintes. A geração de B continuou mais lenta nas rodadas seguintes. A telemetria mede a duração da chamada completa, sem separar fila do provedor, processamento e transporte. Os números não estabelecem a causa exata da latência.

### Teste isolado da síntese

Repeti a redação sobre [24 resultados fixos](results/etapa_22/sintese_isolada.csv). Escolhi com `random.Random(22).sample`, em ordem de índice antes do sorteio, entre os acertos comuns da primeira rodada que usaram síntese nos dois lados. Para cada pergunta usei o mesmo SQL e as mesmas linhas de B, duração informada igual a zero e lista de suposições vazia, pois o relatório não preserva o plano completo. Alternei as instruções de resposta A/B e B/A com quatro pares simultâneos.

| Indicador nos 24 casos | Instrução 2.1 | Instrução 2.2 |
|---|---:|---:|
| Tokens de entrada | 19.268 | 14.252 |
| Tokens de saída | 9.299 | 14.127 |
| Destes, raciocínio | 2.692 | 6.890 |
| Mediana da síntese | 2,48 s | 4,37 s |
| Custo estimado | US$ 0,00671 | US$ 0,00858 |

A instrução mais curta custou 27,8% a mais nesta amostra. O teste sustenta priorizar a restauração da instrução de síntese da 2.1 numa próxima comparação. Não mede a qualidade dos textos nem explica por si só a regressão da geração de SQL.

**Decisão sugerida.** Preservar as correções de CID de morte e agrupamento de métodos, além dos testes de formatação. Manter o conjunto da 2.2 como experimento, sem promovê-lo. Comparar separadamente o formatador local e as alterações do plano com a redação anterior antes de adotar mudanças no chat. A versão medida ficou intacta.

## Revisão dos resultados

Houve 790 pares corretos nos dois lados, 10 recuperações, cinco perdas e 11 divergências comuns. Nas consultas equivalentes, 461 em A e 474 em B tiveram o mesmo número de colunas da referência. Outras 316 e 308 passaram com colunas adicionais. A [régua auxiliar da 2.1](revisao_21.yaml), aplicada sem alterar a nota oficial, resulta em 800/816 para A e 806/816 para B.

- **Recuperações consistentes.** `gt_gt153` passou de 0/3 para 3/3 ao contar as 2.843.719 internações com o campo de CID de morte preenchido, sem impor óbito confirmado. `gt_gt114` também passou de 0/3 para 3/3 ao agregar os métodos sem descrição. Diagnósticos secundários e distribuição por tipo de UTI permaneceram corretos nas três rodadas.
- **Perdas específicas.** Na primeira rodada, `unans_leitos` devolveu 100 de 5.570 municípios e a pergunta de partos trouxe os totais corretos com rótulos no plural. Na terceira, `multi_mortalidade_faixa_sexo` repetiu o código em vez da descrição, `gt_gt124` usou um acumulado em lugar do total anual e `gt_gt231` mudou os rótulos de desfecho. A lista municipal também foi truncada nos dois lados na segunda rodada.
- **Falhas persistentes.** `gt_gt028`, `gt_gt213` e `gt_gt220` falharam em todas as rodadas dos dois lados. São problemas de ordenação por taxa arredondada, rótulos e disposição de linhas e colunas. B agrupou por mês do calendário, mas em uma rodada colocou as duas categorias em colunas em vez de linhas. Não flexibilizei a regra de aceitação.

## Validação complementar

- **46/46 testes locais** e verificações de dependências, Ruff (F, E9) e diferenças do Git passaram. O TestClient do Starlette ainda registra um aviso de depreciação.
- [Controle 13](results/eval_013/resumo.md) com 12/12, incluindo seis resultados SQL, quatro recusas e dois esclarecimentos. A conferência offline confirmou a nota.
- **3/3 continuações e 7/7 gráficos por HTTP.** Os eixos referenciaram as colunas retornadas. O modelo deixou de produzir a justificativa textual de escolha do gráfico, que fica vazia no contrato entregue à interface.
- [Streaming da 2.2](results/etapa_22/stream.jsonl) com 24/24 ações e conclusões, 19/19 resultados, gráficos de linha e barras, 4,30% no caso de precisão e aviso da cobertura de 2025. Mediana de 6,35 s até o primeiro texto, em série e sem transporte HTTP. Esta verificação não é pareada. No caso 17, o texto reproduziu barras com caracteres mesmo com o gráfico já presente na interface. A duplicação não é capturada pelos testes numéricos.

## Protocolo e limites

O [executor](paired.py) usa a cópia local da 2.1 conferida arquivo a arquivo com o [manifesto anterior](results/etapa_21/config.json). A opção `--baseline-config` separa a escolha da versão A da origem dos gabaritos. O [resumo](summarize_pairs.py) valida IDs, ordem, enunciados, duração, custos, hashes e reavalia as linhas das duas versões contra a execução 9. Conferi também a soma de chamadas, tokens e custos em três níveis, por turno, por etapa e por rodada. Todas as 2.564 chamadas reportaram uso.

Foram 136 pares AB e 136 BA em cada rodada, alternando a ordem por pergunta entre rodadas. Oito pares simultâneos, uma conexão DuckDB 1.5.5 somente leitura, 211.824.495 internações, `gpt-6-luna` para as duas tarefas e perguntas sem histórico. O relógio mede o turno inteiro de `ask`, incluindo filas locais. O p95 usa interpolação inclusiva. O intervalo de confiança preserva as três repetições e os dois lados de cada pergunta. Os lotes compartilham carga e cache, sem controle de partida a frio. Os resultados valem para esta carga e este conjunto de desenvolvimento. O teste automático avalia ação, equivalência dos resultados, presença de texto e ressalvas previstas. Não é uma revisão humana integral dos textos.

**Execução preliminar excluída.** Ao revisar os textos, encontrei um ano tratado como uma medida e um denominador tratado como uma categoria. Os números tinham passado na comparação de linhas. Restringi as categorias a texto, acrescentei os dois casos aos testes e reiniciei a avaliação completa. Os 292 pares preliminares concluídos ficaram fora das três rodadas. O custo estimado deles foi de US$ 0,38007. Esse aquecimento pode ter favorecido o cache de A. As três rodadas válidas custaram juntas cerca de US$ 1,05108, sem incluir piloto, chamadas interrompidas e testes auxiliares.

O custo mantém as [tarifas da etapa 2.1](../src/telemetry.py) para comparação. São US$ 0,10 por milhão de tokens de entrada comum, 0,01 de leitura, 0,125 de gravação curta e 0,50 de saída. Não houve gravação de 12 h. Entrada já inclui cache e saída já inclui raciocínio. A estimativa não é a fatura e não inclui a máquina local nem tentativas do provedor sem uso reportado.

## Reprodução

O snapshot inclui somente fontes, dicionário e arquivos de avaliação registrados no manifesto. O snapshot, as respostas brutas e os relatórios numerados completos permanecem locais e fora do Git. Use uma pasta de saída vazia para uma medição nova.

```bash
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py'
.venv/bin/python -m eval.summarize_pairs eval/results/etapa_22

# Novas chamadas pagas
.venv/bin/python -m eval.paired \
  --baseline eval/results/etapa_22/snapshot_21 \
  --baseline-config eval/results/etapa_21/config.json \
  --output eval/results/repeticao_22
.venv/bin/python -m eval.summarize_pairs eval/results/repeticao_22
.venv/bin/python -m eval.run_eval --controle --workers 4
.venv/bin/python -m eval.audit_stream eval/results/repeticao_22/stream.jsonl
.venv/bin/python eval/testa_continuidade.py --completo
# Com a API local iniciada
.venv/bin/python eval/testa_graficos.py
```
