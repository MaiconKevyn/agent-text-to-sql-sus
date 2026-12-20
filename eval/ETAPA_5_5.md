# Etapa 5.5 · Baseline do SIHRD9 v3.1

Em 20/12/2026, o agente do commit [7aeca24](https://github.com/MaiconKevyn/agent-text-to-sql-sus/tree/7aeca24c6ee7e45741a75f45ffc72e6067db8b2a) acertou **1.160 de 1.200 turnos (96,67%)** em três execuções das [400 perguntas SQL](ETAPA_5_4.md). A mediana foi de **6,27 s**, o p95 de **14,99 s** e o custo estimado de **US$ 0,5562 por mil perguntas**. A prioridade sugerida é revisar a exigência de `MORTE` nos indicadores municipais. Ela apareceu em 15 dos 40 erros.

[Configuração e hashes](results/etapa_55/config.json) · [Rodadas por nível](results/etapa_55/rodadas.csv) · [Turnos](results/etapa_55/turnos.csv) · [Etapas](results/etapa_55/etapas.csv) · [Diagnóstico de todos os erros](results/etapa_55/erros.csv)

## Acurácia e latência

Cada nível reúne 100 perguntas repetidas três vezes. A nota completa exige ação correta, resultado SQL equivalente, texto não vazio e as ressalvas especificadas. O [avaliador](scoring.py) confere valores, associação, multiplicidade, precisão e ordem quando exigida. Ele aceita colunas adicionais. A coluna “Mesma largura” restringe os acertos SQL aos resultados sem colunas adicionais. A nota não avalia toda a redação nem prova equivalência do SQL em outras bases.

| Nível | Acertos completos | Resultado SQL | Mesma largura | SQL executado | Acurácia completa | Média (s) | Mediana (s) | p95 (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Fácil | 297/300 | 297/300 | 284/300 | 297/300 | 99,00% | 3,57 | 3,03 | 6,86 |
| Médio | 295/300 | 295/300 | 233/300 | 300/300 | 98,33% | 5,25 | 4,60 | 9,58 |
| Difícil | 291/300 | 294/300 | 173/300 | 297/300 | 97,00% | 8,10 | 7,43 | 14,48 |
| Muito difícil | 277/300 | 278/300 | 176/300 | 292/300 | 92,33% | 11,60 | 10,70 | 19,50 |
| **Total** | **1.160/1.200** | **1.164/1.200** | **866/1.200** | **1.186/1.200** | **96,67%** | **7,13** | **6,27** | **14,99** |

A ação foi SQL em todos os turnos, sem recusas, esclarecimentos indevidos ou exceções finais. O resultado SQL conferiu em 97,00% dos turnos, incluindo 298 com colunas adicionais. Quatro respostas perderam o acerto completo por omitir o aviso de cobertura parcial de 2025. Fora do exemplo literal do prompt (`demo_mulheres_2019`), houve 1.157/1.197 acertos completos (96,66%). Esta bateria só mede pedidos respondíveis.

| Rodada | Fácil /100 | Médio /100 | Difícil /100 | Muito difícil /100 | Completo /400 | SQL /400 | Média (s) | Mediana (s) | p95 (s) | US$ estimados |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 99 | 99 | 97 | 92 | 387 | 388 | 6,70 | 5,93 | 13,93 | 0,233956 |
| 2 | 99 | 99 | 98 | 94 | 390 | 391 | 7,56 | 6,64 | 15,53 | 0,214599 |
| 3 | 99 | 97 | 96 | 91 | 383 | 385 | 7,14 | 6,35 | 14,26 | 0,218892 |

**Média e dispersão.** Na tabela IV do [artigo](../paper/main.pdf), calculamos a média e o desvio-padrão amostral dos três percentuais de cada nível (100 perguntas por rodada) e do conjunto inteiro (*n* = 400, *K* = 3). No conjunto inteiro, a média foi de 96,67% para acerto completo (DP de 0,88 ponto percentual) e de 97,00% para resultado SQL aceito (DP de 0,75 ponto percentual). Usamos os totais por rodada da tabela acima, sem agregar desvios dos níveis.

**Reanálise das rodadas.** Nos [turnos registrados](results/etapa_55/turnos.csv), agrupamos a nota completa (`correct`) por `id` na ordem de `round`. Sete perguntas alternaram entre acerto e falha nas duas primeiras rodadas. Outras seis passaram nas duas e falharam na terceira. Assim, 13 das 400 perguntas tiveram notas diferentes ao longo das três rodadas. A contagem depende da ordem observada. Ela não estabelece que três rodadas bastem para detectar falhas raras.

**Estabilidade.** Das 400 perguntas, 379 acertaram três vezes, dez acertaram duas vezes, três acertaram uma vez e oito erraram as três. As oito últimas concentram 24 dos 40 erros. As 301 perguntas herdadas tiveram 890/903 acertos (98,56%). As 99 novas tiveram 270/297 (90,91%). A composição difere, com 54 muito difíceis entre as novas. Dentro desse nível, as herdadas tiveram 136/138 e as novas 141/162. A [etapa 6.2](ETAPA_6_2.md) reutiliza o conjunto para desenvolvimento e comparação de agentes. O controle cego terá perguntas distintas.

## Tokens e custo

As colunas de tokens mostram médias por turno, com todas as chamadas do agente. Entrada inclui leituras e gravações de cache. Saída inclui raciocínio. Total é entrada mais saída, com arredondamento independente.

| Nível | Entrada | Lidos do cache | Saída | Raciocínio | Total | US$ no lote | US$ por mil |
|---|---:|---:|---:|---:|---:|---:|---:|
| Fácil | 13.264 | 13.105 | 253 | 52 | 13.517 | 0,082815 | 0,2761 |
| Médio | 13.219 | 12.877 | 460 | 133 | 13.679 | 0,119021 | 0,3967 |
| Difícil | 14.109 | 13.322 | 786 | 234 | 14.895 | 0,184011 | 0,6134 |
| Muito difícil | 15.039 | 13.792 | 1.312 | 436 | 16.350 | 0,281598 | 0,9387 |
| **Total** | **13.908** | **13.274** | **703** | **214** | **14.610** | **0,667446** | **0,5562** |

A telemetria cobriu 1.860 chamadas e todos os 1.200 turnos, inclusive os erros. Foram 16.689.073 tokens de entrada, 843.257 de saída e **17.532.330 no total**. O custo por mil acertos completos foi US$ 0,5754. O nível muito difícil respondeu por 42,2% do custo e 57,5% dos erros. Sua mediana foi 3,53 vezes a do fácil, e o custo por pergunta foi 3,40 vezes maior.

A estimativa segue a [tabela do projeto](../src/telemetry.py) para GPT-6 Luna no nível padrão. Por milhão de tokens, foram usados US$ 0,10 de entrada comum, US$ 0,01 de leitura do cache, US$ 0,125 de gravação curta e US$ 0,50 de saída. Houve 15.928.989 tokens lidos do cache (95,45% da entrada), 420.786 gravados e nenhuma gravação de 12 horas. A proporção de cache pode mudar em produção. Os valores não incluem infraestrutura nem conferência da fatura.

## Onde o agente gastou tempo

| Etapa | Eventos | Segundos por turno, incluindo zeros | Mediana por evento (s) | p95 por evento (s) | US$ no lote |
|---|---:|---:|---:|---:|---:|
| Vínculo de valores | 1.200 | 0,328 | 0,01 | 1,81 | 0 |
| Geração SQL | 1.200 | 4,257 | 3,86 | 7,48 | 0,451523 |
| Validação | 1.236 | 0,343 | <0,01 | 2,04 | 0 |
| Execução | 1.187 | 0,476 | 0,16 | 2,05 | 0 |
| Reparo | 36 | 0,205 | 6,26 | 11,41 | 0,030618 |
| Síntese generativa | 624 | 1,522 | 2,67 | 5,88 | 0,185306 |

A geração inicial consumiu 59,7% do tempo acumulado e 67,7% do custo. As medições locais incluem espera pelo acesso à conexão compartilhada. Os 1.187 eventos de execução incluem tentativas. A métrica SQL executado conta turnos com resultado. A síntese local instrumentada e o restante da orquestração também entram no tempo de ponta a ponta.

A segunda rodada teve 11 turnos acima de 20 s, contra quatro na primeira e quatro na terceira. Nela, vínculo, validação e execução somaram 1,56 s por turno, contra 0,80 s na primeira. Em `gt_gt089`, o vínculo consumiu 19,74 s de 33,21 s. Esta medição não isola a causa da espera. Os 22 turnos com reparo tiveram média de 19,07 s e sete acertos, contra 6,91 s nos demais. As perguntas que exigiram reparo são uma seleção de casos problemáticos.

## Diagnóstico dos 40 erros

A classificação automática registra 14 falhas SQL, 22 resultados divergentes e quatro omissões de ressalva. A revisão abaixo agrupa os mesmos turnos pela causa observada. Todos mantêm a nota original.

| Diagnóstico | Turnos | Evidência |
|---|---:|---|
| Regra de óbito aplicada a indicadores municipais | 15 | Cinco perguntas falharam nas três rodadas. Em 14 o agente bloqueou a execução e em uma o reparo mudou o indicador. |
| População, junção ou limite de linhas | 6 | `unans_leitos` retornou 5.571 linhas uma vez e 100 duas vezes, contra 5.570. Em `s54_x04`, ausência de registro e valor nulo foram confundidos. Em `s54_x06`, a junção por UF e taxa transformou 139 municípios do Tocantins em 141 linhas. |
| Denominador, agregação ou ranking | 5 | Em `s54_x15`, 395/49.054 gerou 0,81% em duas rodadas. A referência considera só as 971 saídas interestaduais (40,68%). Também houve uma razão de somas em lugar da média de taxas, uma contagem de contagens e um ranking que apagou posições acima de 20. |
| Tipo, rótulo ou forma de apresentação | 5 | Duas divergências em códigos de UF como texto, uma em rótulo de inverno, uma em formato longo e uma em cardinalidade. |
| Cobertura parcial de 2025 | 4 | `gt_gt232` nas três rodadas e `gt_gt228` na terceira. Os números estavam corretos. |
| Ambiguidade da medida financeira | 3 | Em `s54_x54`, o agente interpretou “custos médios hospitalares” como serviços hospitalares (`VAL_SH`). A referência usa o valor total da internação (`VAL_TOT`). |
| Categorias de diabetes | 2 | Na terceira rodada, `gt_gt141` incluiu códigos além de E10–E14 e `cid_diabetes_permanencia` perdeu as subcategorias. |

### O que priorizar

1. **Distinguir indicadores municipais de óbitos hospitalares.** Em `s54_f16`, `s54_d06`, `s54_x02`, `s54_x05` e `s54_x11`, [a regra do agente](../src/agent.py#L186) exige `MORTE` por causa da palavra “óbitos”. [A validação](../src/db.py#L274) rejeita os campos de trânsito ou óbitos infantis. Os 15 turnos concentraram 29 dos 36 reparos, com média de 20,13 s por turno. Na segunda rodada de `s54_x02`, após a rejeição, o SQL executado contou óbitos em internações com diagnóstico V01–V89 e devolveu zero em todas as UFs. O gabarito usa o indicador municipal e retorna três municípios no Acre. Testar a correção junto com controles que continuem exigindo `MORTE` para óbitos hospitalares.
2. **Separar problemas de medição antes de ajustar prompts.** Na próxima revisão da referência, explicitar o valor total em `s54_x54` e revisar a equivalência de rótulos, tipos e formatos caso a caso. Preservar a distinção entre códigos com zeros à esquerda e valores numéricos. Verificar também o plural “parciais” em `gt_gt182`, que o comparador não reconheceu como ressalva.
3. **Investigar a cobertura de 2025 e os erros numéricos.** Testar a ressalva tanto na síntese local quanto na generativa. Para os cálculos, começar por população elegível, chaves de junção e denominadores. Incluir verificações de regressão para o limite de linhas e as categorias CID.

**Contraprovas após a medição.** No DuckDB em leitura, os 14 SQLs finais bloqueados devolveram exatamente o gabarito ao serem executados sem a exigência adicional de `MORTE`. Em `s54_x54`, trocar apenas a coluna de valor nas três previsões reproduziu a referência. Na análise offline, as duas saídas de `s54_x35` conferiram ao converter somente o código de UF para inteiro. Em `gt_gt203`, os 36 registros conferiram ao uniformizar os rótulos das estações. Em `gt_gt182`, reorganizar as 36 linhas em 18 anos recuperou todos os valores. Em `gt_gt212`, a primeira das 36 linhas e a resposta escrita identificaram corretamente MA em 2021 com 33,94%, mas o contrato exigia somente o máximo. Essas verificações são diagnósticas. Nenhum resultado foi substituído ou reclassificado.

## Protocolo de reprodução

- A pré-validação com `.venv/bin/python -m eval.run_eval --validar` reexecutou as 400 consultas em 211.824.495 internações e conferiu o [snapshot congelado](gold_v31.json). A reserva e os testes de comportamento ficaram de fora.
- Usamos [evaluate](run_eval.py#L92) e `TextToSQLAgent.ask` sem histórico, contexto completo, geografia padrão, esforço `low` na geração inicial e até dois reparos. Houve zero chamadas a Decisions. Três lotes sucessivos usaram oito workers e a mesma conexão DuckDB em leitura. Em cada lote, uma cópia da lista original foi embaralhada com `random.Random(semente).shuffle` e sementes 5501, 5502 e 5503. Elas controlam apenas a ordem de envio. Os tempos de lote foram 344,74 s, 381,87 s e 369,78 s.
- Cada ID aparece uma vez por rodada. O tempo por turno começa na chamada ao agente, inclui geração, reparos, banco e síntese e exclui espera na fila do executor, pré-validação e pontuação. Mediana e p95 inclusivo são calculados sobre os turnos individuais. As repetições do mesmo ID não são observações independentes.
- Os 1.200 turnos foram pontuados novamente offline com a [mesma régua](scoring.py). Os custos foram recalculados a partir dos eventos. Nos CSVs, `round=0` agrega as três rodadas e `difficulty=total` agrega os quatro níveis. Em `erros.csv`, a coluna `rounds` lista as rodadas afetadas. Respostas, SQLs gerados e resultados brutos ficam locais.
