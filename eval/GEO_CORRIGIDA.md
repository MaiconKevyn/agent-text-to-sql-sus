# Geografia no SIH/SUS · Da pergunta ambígua ao resultado

**As regras corrigidas e o Decisions tiveram zero antecipações indevidas em 993 turnos de controle e desenvolvimento por variante.** Nos 218 diálogos observados em comum, a confirmação pelo Decisions aumentou a mediana de espera em 0,57 s. O intervalo de acerto é compatível tanto com perda quanto com ganho. Não há justificativa aqui para adicionar essa chamada ao chat. O modo local merece validação com pedidos inéditos. O padrão continua sendo o planejador.

**Depois da escolha, 538 de 662 respostas passaram no teste automático (81,3%).** Houve 661 consultas com o campo geográfico pedido e uma recusa. Em 123 consultas o resultado divergiu da referência. Essas divergências incluem alternativas válidas que o avaliador rejeitou. Considerando também quatro caminhos que ficaram sem esclarecimento, a taxa é 538/666 (80,8%).

## O diálogo após o esclarecimento

[Configuração e hashes](results/geo_corrigida/continuacao_config.json) · [Por diálogo](results/geo_corrigida/continuacao.csv) · [Por conjunto, rodada e escolha](results/geo_corrigida/continuacao_resumo.csv) · [Intervalos pareados](results/geo_corrigida/continuacao_intervalos.csv) · [Divergências](results/geo_corrigida/divergencias.csv)

| Diálogo | A · Planejador | B · Local | C · Local + Decisions |
|---|---:|---:|---:|
| Pediu esclarecimento | 111/111 | 109/111 | 111/111 |
| Usou o campo escolhido | 222/222 | 217/218 | 222/222 |
| Acertos após residência | 91/111 | 91/109 | 95/111 |
| Acertos após hospital | 86/111 | 88/109 | 87/111 |
| Acertos em Geo-90 após a escolha | 152/180 | 149/178 | 154/180 |
| Acertos nos controles após a escolha | 25/42 | 30/40 | 28/42 |
| Acertos após qualquer escolha | 177/222 | 179/218 | 182/222 |
| Acertos por rodada, incluindo omissões | 60/74, 59/74, 58/74 | 60/74, 60/74, 59/74 | 63/74, 61/74, 58/74 |
| Acertos incluindo omissões | 177/222 | 179/222 | 182/222 |
| Mediana apenas do segundo turno (s) | 6,640 | 6,773 | 6,657 |
| Média do diálogo (s) | 9,580 | 7,352 | 7,752 |
| Mediana do diálogo (s) | 9,341 | 7,041 | 7,611 |
| p95 do diálogo (s) | 13,869 | 12,070 | 12,068 |
| US$ por mil diálogos observados | 0,847 | 0,650 | 0,666 |
| Tokens de entrada / saída do segundo turno | 3.068.118 / 176.178 | 3.044.850 / 177.314 | 3.069.024 / 176.156 |

Em 331 pedidos de esclarecimento, o agente acertou as duas escolhas em 254 (76,7%), uma em 30 e nenhuma em 47. Foram 277/331 por residência (83,7%) e 261/331 por hospital (78,9%). Na parte geográfica, foram 455/538 e nos controles, 83/124. O único caso de recusa foi sobre recém-nascidos no Acre, em B, na terceira rodada por hospital. Não houve repetição da pergunta, exceção ou custo ausente. O valor de referência apareceu em 173/178 textos escalares. Entre os 174 resultados escalares aceitos, uma resposta apresentou a média de idade como 27,9 em vez de 27,86.

Os seis cenários com escolha já fornecida no histórico fixo passaram nos 54 turnos iniciais. A extensão cobre mais intenções e parte de esclarecimentos efetivamente produzidos. Em Salvador, após a escolha, as 18 respostas preservaram J189 e 2021 e retornaram 414 por residência ou 438 por hospital.

### Efeito da política de esclarecimento

| Diferença | Acertos ganhos / perdidos em 222 | Diferença em pontos percentuais (IC 95%) | Pares com duas respostas | Diferença das medianas em s (IC 95%) |
|---|---:|---:|---:|---:|
| B menos A | 12 / 10 | +0,90 (−3,60 a +4,95) | 218 | −2,30 (−2,84 a −1,93) |
| C menos A | 11 / 6 | +2,25 (−0,90 a +5,86) | 222 | −1,73 (−2,31 a −1,24) |
| C menos B | 11 / 8 | +1,35 (−1,80 a +5,41) | 218 | +0,57 (+0,13 a +1,06) |

As medianas na tabela de diferenças usam apenas os pares disponíveis. Em 218 trajetórias comuns, B acertou 179 e C acertou 180. Das outras quatro, C acertou duas. O modelo de decisão só participa da primeira resposta. Nenhuma escolha do usuário foi enviada a ele. As diferenças de acerto após a mesma escolha incluem variação do gerador. A mediana de tempo entre os diálogos que passaram foi 9,06 s em A, 6,88 s em B e 7,47 s em C. Essa última comparação é descritiva, pois cada variante acertou um subconjunto diferente.

O custo estimado dos segundos turnos foi US$ 0,4041, totalizando **US$ 2,0438** com os turnos iniciais. Entre os diálogos observados, o custo estimado por mil acertos, incluindo o gasto nas respostas que falharam, foi US$ 1,062, US$ 0,792 e US$ 0,812 em A, B e C.

### Por que a resposta ainda pode falhar

O [diagnóstico posterior](geo_divergencias.py) mantém o critério congelado. A revisão de 124 respostas reprovadas encontrou 49 casos sensíveis ao formato ou à convenção. Eles não devem ser automaticamente reclassificados como acertos.

| Motivo observado | Respostas | Conferência |
|---|---:|---|
| Diferença no lugar de duas médias | 18 | Em Curitiba e Maringá, todos os 18 textos informaram a diferença pedida, R$ 404,47 por residência ou R$ 148,99 por hospital. |
| Empates | 11 | Mesmos municípios e contagens de óbitos, outra ordem entre iguais. |
| Duas capitais | 11 | Ambas as contagens corretas com a vencedora no texto. A referência previa só a vencedora. |
| Arredondamento | 7 | Mesma lista de municípios e médias a até meio centavo da referência. |
| Região nula | 2 | Resultados coincidentes depois de remover linhas com valor ausente. |
| Demais | 75 | Uma recusa, um resultado ausente ou vazio e 73 outras divergências. |

Três exemplos mostram o que verificar na próxima versão do agente.

- **Escopo dos filtros.** Em `geo42_09`, A, rodada 3, hospital, a consulta de dengue em Sergipe retornou 999.312 internações. Sem parênteses, as condições de ano e UF se aplicavam apenas a A91. Reexecutar localmente o mesmo SQL com parênteses em torno de A90 ou A91 retornou 157, igual ao gabarito. Os outros 17 diálogos passaram. Essa intervenção local não mudou a pontuação.
- **População.** Em `geo42_10`, 14/18 falharam. Entre as consultas, houve uso de idade zero em anos no lugar de 0 a 27 dias na admissão. A recusa alegou faltar a idade em dias, embora seja possível calculá-la pelas datas.
- **Unidade geográfica.** Em `geo42_23` e `geo42_26`, nenhum dos 18 resultados por pergunta passou. Houve consultas que separaram códigos administrativos do DF e outras que agruparam regiões de saúde homônimas sem a UF. Em `c32_capitais`, algumas consultas incluíram outra Belém além da capital paraense.

**Implicação para o CBMS 2027.** A confirmação de território não resolveu esses erros. O próximo teste deve manter fixa a geração e verificar se cada alternativa de um filtro lógico respeita o período e a população solicitados. Comparar primeiro com uma regra sobre a árvore do SQL. Reservar o modelo para ambiguidades de significado que a regra não resolva. Em casos inéditos, contar correções e regressões no resultado depois do reparo. Separar previamente as projeções aceitas para comparações e empates.

## Primeira resposta após corrigir o filtro

[Configuração](results/geo_corrigida/config.json) · [Turnos](results/geo_corrigida/turnos.csv) · [Rodadas](results/geo_corrigida/rodadas.csv) · [Intervalos em relação a A](results/geo_corrigida/intervalos.csv) · [Intervalos de C menos B](results/geo_corrigida/intervalos_cb.csv)

| Resultado | A · Planejador | B · Local | C · Local + Decisions |
|---|---:|---:|---:|
| Geo-90, acertos por rodada | 88, 89, 88 | 88, 88, 88 | 88, 89, 88 |
| Geo-90, acerto completo | 265/270 | 264/270 | 265/270 |
| Geo-90, resultado SQL | 145/150 | 146/150 | 145/150 |
| Geo-90, recusas corretas | 30/30 | 29/30 | 30/30 |
| Geo-90, esclarecimentos esperados | 90/90 | 89/90 | 90/90 |
| Geo-90, esclarecimentos indevidos | 4/180 | 5/180 | 5/180 |
| Geo-90, histórico fixo | 40/42 | 41/42 | 40/42 |
| Desenvolvimento, acerto completo | 796/816 | 801/816 | 801/816 |
| Controles, acerto completo | 198/198 | 197/198 | 198/198 |
| Antecipações indevidas nos 993 turnos anteriores sem ambiguidade | 0 | 0 | 0 |

**O filtro corrigido não interrompeu antecipadamente nenhuma pergunta explícita.** Na medição histórica, B interrompeu 15/993 e C interrompeu 6/993. Os cinco IDs do reteste dirigido também passaram em todos os 45 turnos desta execução completa. Ainda houve pedidos indevidos feitos pelo planejador. Em Natal (`geo42_44`), todos os nove turnos pediram a perspectiva, embora a referência interprete “ocorreram em Natal” como atendimento. Em Rondônia (`geo42_85`), quatro turnos voltaram a perguntar e um divergiu do resultado com histórico. B ainda perguntou uma vez sobre uma projeção indisponível para 2029 (`geo42_69`).

**O que C mudou em relação a B.** O filtro selecionou 99 pedidos, todos realmente ambíguos. O Decisions escolheu esclarecer nos 99. A confiança liberou 90 perguntas antecipadas e devolveu nove ao planejador (`geo42_14`, `geo42_15`, `geo42_22`), que também perguntou nas nove. Não houve interrupção indevida evitada pelo modelo. Os dois esclarecimentos perdidos em B ocorreram em perguntas fora do filtro nos dois modos (`geo42_17` e `c24_local_obitos`). Nessas perguntas, cada variante executou o mesmo fluxo de planejamento independentemente. A diferença observada não pode ser atribuída à confirmação.

| Geo-90 | A | B | C |
|---|---:|---:|---:|
| Tempo médio (s) | 3,810 | 2,658 | 2,888 |
| Mediana (s) | 3,065 | 2,959 | 3,079 |
| p95 (s) | 6,340 | 5,956 | 5,974 |
| Mediana nos 90 turnos ambíguos (s) | 2,642 | 0,007 | 0,340 |
| Custo estimado por mil turnos (US$) | 0,286 | 0,207 | 0,219 |

Nos 90 turnos ambíguos, o intervalo da diferença de mediana foi de −2,754 a −2,502 s para B menos A e de −2,451 a −2,140 s para C menos A. Nos 270 turnos de Geo-90, os intervalos de mediana e acurácia incluíram zero. A economia observada nesse conjunto depende de um terço das perguntas serem ambíguas.

| Todos os 428 cenários × três rodadas | A | B | C |
|---|---:|---:|---:|
| Ação correta / 1.284 | 1.278 | 1.277 | 1.279 |
| Resultado SQL aceito / 1.095 | 1.072 | 1.076 | 1.075 |
| Recusas corretas / 78 | 76 | 77 | 78 |
| Esclarecimentos necessários / 111 | 111 | 109 | 111 |
| Acertos completos / 1.284 | 1.259 | 1.262 | 1.264 |
| Média / mediana / p95 (s) | 5,908 / 4,197 / 13,673 | 5,574 / 4,180 / 12,974 | 5,668 / 4,183 / 12,886 |
| Tokens de entrada / saída | 17.132.278 / 682.231 | 15.836.883 / 667.054 | 16.010.711 / 659.310 |
| Custo estimado por mil turnos (US$) | 0,437 | 0,421 | 0,419 |

Os 3.852 turnos iniciais tiveram telemetria completa, sem exceções, com custo estimado de US$ 1,6396. As variantes não acionaram atalhos no desenvolvimento. As diferenças nesse conjunto não medem o efeito do Decisions. O empate em `gt_gt028` afetou os nove resultados e sua exclusão não muda a ordem das variantes.

## O que foi medido

Em 20/12/2026, repetimos os 428 cenários sintéticos da [etapa 4.2](ETAPA_4_2.md) na versão `9658cb0`, com GPT-6 Luna Standard, esforço inicial baixo, SIHRD9 com 211.824.495 internações e oito workers. As três variantes usam o mesmo agente, proteção de leitura e limite de reparos. A ordem varia dentro da pergunta e cada variante ocupa cada posição uma vez nas três rodadas.

- **A** deixa o planejador decidir quando pedir o local.
- **B** antecipa a pergunta quando o filtro local corrigido indica ambiguidade.
- **C** aplica o mesmo filtro e só antecipa quando o Decisions escolhe esclarecer com confiança de pelo menos 0,65. Nos demais casos o planejador decide.

O conjunto geográfico tem 90 cenários, com 30 esclarecimentos esperados, 50 pedidos SQL e dez recusas. O desenvolvimento histórico contém 272 perguntas. Os 66 controles incluem outros sete esclarecimentos. Os 14 históricos fixos de Geo-90 continuam no primeiro teste. A extensão usa separadamente os 37 pedidos que deveriam provocar um esclarecimento. Cada turno inicial gerado pode dar origem a dois diálogos alternativos, que não representam observações independentes.

### Referências e regras de pontuação

Antes da primeira coleta, as 365 consultas de referência reproduziram os resultados congelados. Mantivemos a referência de `gt_gt028` apesar do empate documentado no corte da classificação. A coleta usa o [executor original](geografia_42.py) e o [comparador do projeto](scoring.py). O filtro, o agente e o código do avaliador evoluíram desde a medição original. A comparação entre os três braços contemporâneos é pareada. A comparação com a etapa histórica é descritiva.

Antes das chamadas de continuação, comparamos dois cálculos para cada uma das 74 combinações de pergunta e perspectiva. A segunda forma usa ano em vez de intervalo de datas, busca correlacionada do estabelecimento, contagem pela chave da AIH e expressões alternativas de soma, média, taxa e mediana. As duas formas compartilham os critérios de inclusão. A concordância verifica a implementação dessas convenções, sem arbitragem externa. A referência de Salvador com J189 em 2021 reproduziu 414 internações por residência e 438 por hospital.

Cada segundo turno recebeu apenas a escolha curta, “Pela residência do paciente.” ou “Pelo município do hospital.”, com o pedido original e a marca de esclarecimento do chat. O histórico é reconstruído como em `ChatSession`, sem SQL ou resultado de referência. Uma escolha nunca vê a outra. Os modos não antecipam esclarecimento com histórico. Variações posteriores à mesma pergunta inicial podem vir de gerações independentes. Uma omissão inicial não recebe histórico artificial.

A [pontuação da continuação](geo_pontuacao.py) exige ação SQL, resultado compatível, presença exclusiva da coluna territorial pedida na árvore do SQL (`MUNIC_RES` ou `MUNIC_MOV`) e resposta não vazia. O marcador de coluna confirma o campo referenciado, sem provar que todos os predicados estão corretos. A mediana no Pará foi dois dias nos dois recortes, razão pela qual conferir apenas o número seria insuficiente. A presença do número no texto dos pedidos escalares é um diagnóstico separado. Não avaliamos integralmente a redação, a renderização de gráficos ou todos os valores citados em prosa.

As [definições congeladas](geo_referencias.py) usam data de alta salvo pedido de entrada, DF consolidado em Brasília, idosos a partir de 60 anos, recém-nascidos com 0 a 27 dias na admissão, dengue A90/A91 e diabetes E10–E14 como diagnósticos principais. As regiões de saúde são identificadas pelo nome e UF, excluindo região ausente. Valores decimais são comparados com duas casas. Contagens exigem igualdade. São aceitas colunas extras, chaves geográficas equivalentes e, nos dois rankings sem limite explícito, um prefixo não vazio na ordem correta. Rankings com limite exigem o tamanho previsto. Divergências podem refletir uma projeção diferente ou uma convenção plausível.

### Custos e incerteza

A duração do diálogo soma os dois tempos do agente sem a espera pela pessoa. Cada trajetória inclui o custo do primeiro turno na sua comparação. No desembolso estimado da coleta, o primeiro turno é contado uma única vez. As estimativas dependem do cache registrado. A carga de outras tarefas locais variou, inclusive uma validação do banco em paralelo durante parte da primeira rodada. Mantivemos as observações lentas.

Os intervalos percentis de 95% usam 2.000 reamostragens de perguntas com reposição, preservando variantes, rodadas e as duas perspectivas. A comparação de sucesso inclui os ramos não iniciados após um esclarecimento perdido. A comparação de tempo e custo do diálogo usa as trajetórias disponíveis nos dois braços. A amostra foi usada no desenvolvimento. As conclusões se restringem a esses cenários.

## Reprodução

Crie outra pasta para preservar os resultados. Os dois comandos com `--executar` fazem chamadas pagas. Os demais validam as referências ou analisam os resultados localmente. Se o teste histórico divergir, investigue inclusive o empate em `gt_gt028` antes de iniciar a coleta.

```bash
out="eval/results/geo_$(date +%Y%m%d_%H%M%S)"
mkdir -p "$out"
cp eval/results/etapa_42/gold.json "$out/"
.venv/bin/python -m eval.validar_geo "$out"
.venv/bin/python -m eval.geografia_42 --executar --output "$out"
.venv/bin/python -m eval.geo_continuacao "$out"
.venv/bin/python -m eval.geo_continuacao "$out" --executar
.venv/bin/python -m eval.summarize_42 "$out"
.venv/bin/python -m eval.resumo_geo_continuacao "$out"
.venv/bin/python -m eval.geo_divergencias "$out"
```

Os sumarizadores e o diagnóstico dependem dos registros privados de cada rodada. As tabelas públicas contêm métricas e identificadores sintéticos. A referência agregada das continuações pode ser reconstruída com a base local. Os hashes registram a versão avaliada.
