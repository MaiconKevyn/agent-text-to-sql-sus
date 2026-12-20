# Etapa 5.6 · Validação de MORTE no SIHRD9 v3.1

A correção recuperou **15 de 15 respostas** nos cinco indicadores municipais identificados na [etapa 5.5](ETAPA_5_5.md). Nas três rodadas pareadas, a acurácia completa subiu de **96,42% para 97,42%** e o custo estimado por mil perguntas caiu **3,85%**. A evidência de melhora em acurácia e velocidade se concentra nas cinco perguntas conhecidas. Os intervalos gerais dessas duas métricas incluem zero.

[Configuração e hashes](results/etapa_56/config.json) · [Rodadas e grupos](results/etapa_56/rodadas.csv) · [Turnos](results/etapa_56/turnos.csv) · [Intervalos](results/etapa_56/intervalos.csv)

## O que mudou

`MORTE` registra o desfecho de uma internação. O cadastro municipal já contém indicadores de óbitos infantis e de trânsito. O [validador](../src/agent.py) deixou de exigir a coluna hospitalar nessas expressões quando a pergunta não menciona internações, hospitais, AIH ou UTI. Permanecem as verificações de óbitos genéricos e dos contextos hospitalares explícitos. Os [testes](testa_execucao.py) cobrem os dois caminhos. A regra é lexical e por si só não garante a escolha do indicador municipal correto.

## Comparação geral

A versão A repete o agente de `7aeca24` nas condições atuais. B contém apenas a mudança de validação. Cada linha representa 1.200 turnos. A primeira linha preserva a medição original e fica fora do pareamento.

| Versão | Acerto completo | Resultado SQL equivalente | Média (s) | Mediana (s) | p95 (s) | US$ por mil |
|---|---:|---:|---:|---:|---:|---:|
| 5.5 histórica | 1.160 (96,67%) | 1.164 (97,00%) | 7,13 | 6,27 | 14,99 | 0,5562 |
| A · 5.5 reexecutada | 1.157 (96,42%) | 1.163 (96,92%) | 8,24 | 6,94 | 18,73 | 0,5431 |
| B · 5.6 | 1.169 (97,42%) | 1.174 (97,83%) | 7,98 | 6,81 | 17,55 | 0,5222 |

Frente à medição histórica, B acertou mais nove turnos (+0,75 p.p.), custou 6,11% menos e teve mediana 8,61% maior. A carga local variou, com outras consultas ao banco durante a primeira rodada. A comparação simultânea por pergunta reduz esse efeito. Todas as latências incluem o tempo do agente até a resposta, inclusive falhas e reparos.

| Métrica | B − A | IC de 95% para a diferença |
|---|---:|---:|
| Acurácia completa | +1,00 p.p. | −0,33 a +2,58 |
| Equivalência do resultado SQL | +0,92 p.p. | −0,33 a +2,34 |
| Média | −0,256 s (−3,11%) | −0,559 a +0,055 s |
| Mediana | −0,137 s (−1,98%) | −0,461 a +0,274 s |
| p95 | −1,181 s (−6,31%) | −3,541 a +0,697 s |
| US$ por mil turnos | −0,02089 (−3,85%) | −0,03916 a −0,00554 |

## Rodadas e níveis

Cada célula mostra A → B. As rodadas têm 400 pares cada. Os níveis agregam 100 perguntas em três rodadas, com 300 pares por nível.

| Recorte | Acertos completos | Resultado SQL | Mediana (s) | US$ por mil |
|---|---:|---:|---:|---:|
| Rodada 1 | 384 → 390 | 387 → 392 | 8,73 → 8,12 | 0,5382 → 0,5154 |
| Rodada 2 | 387 → 388 | 389 → 389 | 6,50 → 6,56 | 0,5472 → 0,5302 |
| Rodada 3 | 386 → 391 | 387 → 393 | 5,75 → 5,85 | 0,5440 → 0,5210 |
| Fácil | 297 → 300 | 297 → 300 | 3,15 → 3,12 | 0,2639 → 0,2565 |
| Médio | 296 → 296 | 297 → 296 | 5,16 → 5,22 | 0,3796 → 0,3803 |
| Difícil | 292 → 293 | 295 → 296 | 8,38 → 8,49 | 0,5972 → 0,5860 |
| Muito difícil | 272 → 280 | 274 → 282 | 11,30 → 11,41 | 0,9319 → 0,8662 |

A acertou a ação em 1.199 turnos, pediu um esclarecimento indevido e executou 1.186 consultas. B acertou a ação e executou SQL em todos os 1.200. Nenhuma versão recusou ou terminou com exceção. Dos resultados equivalentes, 862 em A e 885 em B tinham a mesma largura do gabarito. Os demais tinham colunas extras. Excluindo a pergunta literal do prompt (`demo_mulheres_2019`), os acertos completos passaram de 1.154 para 1.166 em 1.197.

| Versão | Chamadas | Reparos | Sínteses via modelo | Tokens de entrada | Tokens de saída | US$ estimados |
|---|---:|---:|---:|---:|---:|---:|
| A | 1.861 | 37 | 624 | 16.703.549 | 843.631 | 0,651745 |
| B | 1.846 | 6 | 640 | 16.295.395 | 804.910 | 0,626681 |

As duas versões juntas custaram cerca de US$ 1,2784. O cálculo usa a [telemetria](../src/telemetry.py) de todas as chamadas, com leitura e gravação de cache incluídas na entrada e raciocínio na saída. Não houve custos ausentes. A estimativa exclui infraestrutura local.

## Diagnóstico por pergunta

As duas versões acertaram 1.138 pares e erraram 12. Só B acertou 31 e só A acertou 19. O número de perguntas com três acertos passou de 375 para 378.

**Cinco perguntas afetadas.** A comparação das colunas exigidas nas 400 perguntas mostrou mudança apenas em `s54_f16`, `s54_d06`, `s54_x02`, `s54_x05` e `s54_x11`. A bloqueou 13 consultas que, reexecutadas separadamente, reproduziram o gabarito. Nos outros dois turnos (`s54_x02`, rodadas 1 e 3), o reparo trocou óbitos de trânsito municipais por mortes hospitalares filtradas por CID. B passou de 0 para 15 acertos, eliminou os 28 reparos, reduziu a mediana de 18,58 para 8,95 s e o custo de US$ 0,03018 para US$ 0,01055. Esses casos explicam 78,3% da economia total. Foram escolhidos após observar os erros da 5.5, portanto medem a correção em desenvolvimento.

**Demais 395 perguntas.** Foram 1.157 → 1.154 acertos em 1.185 pares (−0,25 p.p., IC 95% de −1,18 a +0,68). Só B acertou 16 e só A acertou 19. A regra exigiu as mesmas colunas nas duas versões. A geração independente variou e nenhum caso passou de três acertos para três erros. A revisão dos 19 pares em que apenas A acertou encontrou os seguintes problemas.

| Rodada | Casos e divergências observadas em B |
|---|---|
| 1 (6) | `gt_gt081` usou códigos de sexo. `gt_gt216` calculou razão de somas em lugar da média móvel de taxas. `gt_gt231` e `gt_gt232` falharam na ressalva de 2025. `s54_x04` incluiu um município extra e `s54_x49` perdeu posições acima de 20. |
| 2 (10) | `cid_diabetes_permanencia` omitiu subcategorias. `gt_gt122` comparou percentuais com 0,80. `gt_gt134` e `gt_gt182` dobraram as linhas. `gt_gt193` retornou nove grupos em vez de cinco. `gt_gt203` divergiu no rótulo do inverno. `gt_gt232` falhou na ressalva. `s54_d04` omitiu o filtro de pares distintos. `s54_x20` contou grupos anuais em lugar de internações. `s54_x43` trouxe um CNES em vez de cinco. |
| 3 (3) | `gt_gt231` falhou na ressalva. `s54_x06` ordenou diferenças arredondadas e inverteu PE e PI. `s54_x42` misturou os catálogos de CID e procedimentos. |

Dos 31 erros de B, 26 foram divergências no resultado e cinco falharam na verificação do aviso de cobertura parcial de 2025. Apenas `gt_gt232`, `s54_x54` e `unans_leitos` erraram nas três rodadas. Nenhum gabarito ou critério foi alterado.

## Protocolo

- Conferimos os 400 gabaritos congelados no DuckDB antes e depois da avaliação. A base tem 211.824.495 internações. Mantivemos o [avaliador](scoring.py) da etapa 5.5. O acerto completo exige ação, resultado equivalente, texto não vazio e ressalvas previstas. O teste não cobre toda a qualidade da redação.
- Rodamos 2.400 turnos reais e independentes via `eval.run_eval.evaluate`, sem histórico, com oito trabalhadores, contexto completo, `gpt-6-luna`, esforço inicial `low` e até dois reparos. Nenhum decision model participou. O código, a configuração, os prompts e o conjunto da 5.5 foram conferidos por hash, isolando a alteração em `src/agent.py`.
- Executamos as versões em sequência por pergunta. Nas rodadas 1 e 3, os índices pares do YAML a partir de zero usaram AB e os ímpares BA. A rodada 2 inverteu a ordem. Cada rodada teve 200 AB e 200 BA, embaralhados com `random.Random` e sementes 5501, 5502 e 5503, respectivamente.
- Calculamos intervalos percentis com 2.000 reamostragens com reposição por ID (semente 56), mantendo juntas as três rodadas e as duas versões de cada pergunta. Nos CSVs, a rodada zero agrega as três execuções. Conferimos os 1.200 pares, os custos por turno e os 72 resumos de grupos e rodadas.
