# Etapa 2.3 · Consolidação seletiva do chatbot

**O agente ficou mais rápido. A acurácia agregada e o custo ficaram próximos da 2.1.** A mediana caiu 12,60% e o p95 caiu 12,98%. O saldo foi de um acerto a mais em 816 turnos. Nas perguntas fora da triagem houve cinco acertos a menos, incluindo uma resposta com o sentido da variação invertido. Manter a 2.1 como referência de qualidade e a 2.3 como candidata de desempenho até resolver essas perdas.

[Resultados por rodada](results/etapa_23/rodadas.csv) · [272 perguntas](results/etapa_23/casos.csv) · [1.632 turnos](results/etapa_23/turnos.csv) · [Métricas por etapa](results/etapa_23/etapas.csv) · [Consumo por rodada](results/etapa_23/consumo.csv) · [Intervalos](results/etapa_23/intervalos.csv) · [Manifesto](results/etapa_23/config.json)

## Comparação completa com a 2.1 reexecutada

As setas mostram a mudança da 2.1 (A) para a 2.3 (B). Cada rodada contém as mesmas 272 perguntas nas duas versões.

| Rodada | Acertos | Mediana | p95 | Custo estimado em USD |
|---|---:|---:|---:|---:|
| 1 | 265 → 268 | 8,64 → 7,39 s | 21,59 → 19,43 s | 0,18399 → 0,18117 |
| 2 | 267 → 265 | 8,17 → 7,03 s | 19,60 → 17,43 s | 0,17422 → 0,17510 |
| 3 | 265 → 265 | 8,30 → 7,24 s | 21,40 → 16,95 s | 0,17627 → 0,17394 |
| **Total** | **797 → 798** | **8,29 → 7,24 s** | **21,09 → 18,35 s** | **0,53448 → 0,53021** |

| Métrica | 2.1 | 2.3 |
|---|---:|---:|
| Acerto automático | 797/816 (97,67%) | 798/816 (97,79%) |
| Resultados SQL equivalentes | 779/798 (97,62%) | 780/798 (97,74%) |
| Resultados equivalentes com colunas extras | 313 | 315 |
| Ação correta | 816/816 | 816/816 |
| SQL executado | 798/798 | 798/798 |
| Recusas aceitas | 18/18 | 18/18 |
| Acertos fora do exemplo literal | 794/813 | 795/813 |
| Perguntas com três acertos | 262/272 | 260/272 |
| Perguntas com três falhas | 4/272 | 2/272 |
| Chamadas ao modelo | 1.283 | 1.274 |
| Tokens de entrada | 11.359.599 | 10.978.215 |
| Leitura de cache, incluída na entrada | 10.848.776 | 10.463.451 |
| Tokens de saída | 736.093 | 734.328 |
| Estimativa por 1.000 perguntas | US$ 0,6550 | US$ 0,6498 |
| Estimativa por 1.000 acertos | US$ 0,6706 | US$ 0,6644 |

**Interpretação.** O intervalo de 95% da diferença de acurácia foi de −1,35 a +1,72 p.p. O ganho observado de 0,12 p.p. não demonstra superioridade ou equivalência. O custo caiu 0,80%, com intervalo de −US$ 0,0142 a +US$ 0,0049 por mil turnos. Não há evidência suficiente para prometer economia. A tarifa é mantida fixa para comparar o consumo.

A diferença de mediana foi de −1,04 s (intervalo de −1,60 a −0,64 s), e a do p95 foi de −2,74 s (−3,68 a −1,60 s). Os dois percentis caíram nas três rodadas. Em AB, a mediana passou de 8,22 para 7,24 s. Em BA, de 8,59 para 7,25 s. A 2.3 foi mais rápida em 574 pares e mais barata em 464. A meta de reduzir a mediana em 10% foi atingida na estimativa central. O intervalo não garante esse tamanho de ganho em outra execução.

A referência histórica da [etapa 2.1](ETAPA_2_1.md) tinha 791 acertos e mediana de 8,06 s. Nesta comparação, a mesma versão acertou 797 com mediana de 8,29 s. A diferença entre sessões é um motivo para priorizar a medição contemporânea.

### Onde houve ganho

| Etapa | Turnos A → B | Mediana A → B | Custo estimado A → B em USD |
|---|---:|---:|---:|
| Vínculo | 816 → 816 | 0,008 → 0,008 s | — |
| Geração SQL | 816 → 816 | 5,68 → 4,55 s | 0,38302 → 0,37977 |
| Validação | 798 → 798 | 0,003 → 0,002 s | — |
| Banco | 798 → 798 | 0,111 → 0,112 s | — |
| Reparo | 1 → 0 | 6,93 s → sem reparos | 0,00075 → 0 |
| Síntese | 466 → 458 | 3,39 → 3,59 s | 0,15071 → 0,15044 |

A mediana da geração caiu 20,0%. Essa etapa explica a maior parte da queda de tempo acumulado. A síntese ficou um pouco mais lenta quando ocorreu. O caminho local respondeu a 340 consultas em B, incluindo 11 listas, contra 332 em A. A economia líquida foi de oito sínteses e um reparo. A entrada caiu 3,36% e a saída caiu 0,24%. A maior parte do contexto já era lida do cache nas duas versões.

### Qualidade por grupo

[Resultados por grupo, ordem e retomada](results/etapa_23/grupos.csv)

| Grupo | Acertos A → B | Mediana A → B | Custo A → B em USD |
|---|---:|---:|---:|
| 32 perguntas da triagem, agora com três repetições | 79/96 → 85/96 | 10,02 → 7,77 s | 0,07168 → 0,07136 |
| 240 perguntas restantes | 718/720 → 713/720 | 7,78 → 7,06 s | 0,46281 → 0,45886 |

São 785 pares corretos nos dois lados, 13 recuperações, 12 perdas e seis divergências em comum. O saldo agregado de +1 combina +6 e −5 nesses dois grupos. As 240 perguntas já tinham sido usadas em etapas anteriores. Não constituem um conjunto de teste inédito.

- **Recuperações.** B passou de zero para três acertos em `gt_gt153` (preenchimento de CID de morte) e `gt_gt114` (agrupamento de métodos). A revisão auxiliar da 2.1, separada da nota principal, dá 800 acertos em A e 803 em B.
- **Erro de filtro.** Na primeira rodada de `multi_variacao_2019_2021`, B contou internações em vez de óbitos. O texto mencionou o filtro MORTE, ausente no SQL. A resposta foi −5,11% quando o correto era +46,24%. As outras duas tentativas passaram. Esse caso exige conferir o filtro executado antes de confiar no texto.
- **Outras diferenças substantivas.** Uma consulta de `gt_gt124` entregou total acumulado em lugar do total anual. Em `gt_gt152`, um filtro de valor positivo excluiu valores informados iguais a zero. Em `gt_gt218`, B anualizou os dois períodos quando a referência compara os totais.
- **Formato.** Nas duas perdas de `gt_gt182`, os 18 pares anuais de contagens coincidiram após reorganizar as 36 linhas da resposta. Outras diferenças incluem rótulos de desfecho, caráter e diagnóstico. A pontuação oficial mantém todas essas perdas.

### Integridade das três rodadas

O comparador encontrou uma célula com lista e lançou `TypeError: unhashable type: 'list'`. Ficaram 814 pares gravados e dois sem arquivo na terceira rodada. O executor retomou só `proc_partos_cesarea_vs_normal` e `gt_gt193`, com os mesmos hashes e ordem. As respostas originais desses dois pares não estavam disponíveis para conferência. A retomada teve menos concorrência e os dois passaram em ambos os lados. Mantive o comparador congelado. A limitação com listas em células segue pendente.

Sem os dois pares retomados, A e B tiveram 795 e 796 acertos em 814, medianas de 8,28 e 7,24 s, p95 de 21,10 e 18,36 s e custos estimados de US$ 0,53260 e US$ 0,52834. A conclusão não depende da retomada. Todas as 2.557 chamadas dos pares salvos tiveram consumo reportado. Conferi os hashes de ambas as versões, a pontuação offline e a soma dos custos, tokens e chamadas entre as saídas por turno, etapa e rodada.

## Testes complementares

- 47 testes locais aprovados, incluindo listas curtas, dados ambíguos, casas decimais e gráfico com soma monetária em Decimal. Ruff (F e E9), `pip check` e `git diff --check` passaram. O TestClient do Starlette emite um aviso de depreciação.
- [Controle 14](results/eval_014/resumo.md) com 12/12, incluindo seis resultados SQL, quatro recusas e dois esclarecimentos geográficos. A reavaliação offline confirmou a pontuação.
- Continuidade com 3/3 e gráficos pela API local com 7/7.
- [Streaming](results/etapa_23/stream.jsonl) com 24/24 ações e conclusões, 19/19 resultados, gráficos de linha e barras, 4,30% no caso de precisão e aviso sobre cobertura incompleta de 2025. A mediana até o primeiro texto foi de 3,50 s em série e sem HTTP. Este controle não foi pareado.
## Como escolhi a combinação

A [triagem](isolated_23.py) comparou sete variáveis, uma por vez, em 32 perguntas fixadas antes das chamadas. A amostra incluiu divergências anteriores, recusas, consultas escalares, listas e rankings. Excluí o exemplo literal do prompt. Para cada variável houve 16 pares AB e 16 BA, sem reutilizar a resposta da referência. A tabela resume 224 pares exploratórios, separados dos 816 de confirmação.

[Resultados das variáveis](results/etapa_23/variaveis.csv) · [448 turnos](results/etapa_23/triagem.csv) · [Identificação dos componentes comparados](results/etapa_23/fatores.json)

| Única mudança testada | Acertos A → B | Mediana A → B | p95 A → B | Custo A → B, USD | Decisão |
|---|---:|---:|---:|---:|---|
| Regras de negócio | 27 → 29 | 10,15 → 7,47 s | 26,48 → 18,01 s | 0,02646 → 0,02762 | Levar à confirmação |
| Instrução curta da síntese | 27 → 28 | 11,37 → 10,73 s | 22,79 → 24,97 s | 0,02380 → 0,02566 | Voltar à 2.1 |
| Renderização compacta do contexto | 27 → 27 | 9,43 → 7,55 s | 23,69 → 18,59 s | 0,02632 → 0,02794 | Levar à confirmação |
| Instrução geral de SQL encurtada | 25 → 25 | 9,81 → 7,95 s | 136,57 → 133,84 s | 0,02644 → 0,02721 | Voltar à 2.1 |
| Gráfico opcional com `null` | 26 → 25 | 11,10 → 7,97 s | 25,58 → 21,23 s | 0,02417 → 0,02371¹ | Voltar à 2.1 |
| Descrição da medida para listas | 26 → 26 | 11,86 → 9,16 s | 22,51 → 17,68 s | 0,02454 → 0,02653 | Levar à confirmação |
| Formatador local de listas² | 28 → 27 | 10,32 → 10,29 s | 21,86 → 25,12 s | 0,02507 → 0,02375 | Levar à confirmação |

¹ Uma síntese em B falhou com `RateLimitError`. A nota e os tempos incluem a falha de 160 s. O total de B está ausente no CSV. O custo na tabela usa só os 31 pares com uso completo nos dois lados, que tiveram 25 acertos em cada versão. O teste do contrato também ajustou a instrução correspondente de `nenhum` para `null`.

² Nas seis primeiras linhas, A é a 2.1 verificada. Para separar a declaração da medida do código que a usa, a última comparação mantém a mesma descrição ampliada em A e B. A única troca é o formatador. Em B, três listas dispensaram síntese e as três tiveram resultados corretos. As perdas apareceram em outras perguntas. As inferências SQL são independentes mesmo com configuração idêntica. A diferença de acertos entre duas chamadas não pode ser atribuída automaticamente ao código que só roda depois do SQL.

**Leitura da triagem.** A escolha foi conservadora para mudanças no plano. A síntese encurtada elevou a mediana da própria etapa de 2,83 para 3,92 s e o custo da etapa de US$ 0,00724 para US$ 0,00890. A [comparação anterior com linhas fixas](ETAPA_2_2.md) também favoreceu a instrução original. O contrato com gráfico nulo perdeu a justificativa e não apresentou ganho de qualidade. Mantive a instrução original de SQL. No teste dessa instrução uma execução de A atingiu o limite de 120 s do banco e sete turnos esperaram na fila. Os dois p95 desse recorte incluem o incidente.

A renderização compacta preservou o total de acertos e reduziu os dois percentis observados, com custo maior no recorte. Houve 21.226 tokens de gravação de cache na geração de B e zero em A. A amostra não isola os efeitos do cache. A nova declaração da medida só se justifica junto do formatador, por isso o saldo de ambos precisa ser confirmado no conjunto completo.

## O que ficou na 2.3

- [Regras do SIHRD9](../knowledge/sihrd9.yaml) da 2.1 com correções específicas para CID de morte preenchido, custo positivo de UTI, código municipal original, métodos sem descrição, valor monetário e distribuição mensal. Mantidos os 28 grupos de regras e cinco exemplos. Nenhum ID do benchmark participa da resposta.
- [Contexto](../src/schema_context.py) com a lista de tabelas proibidas sem repetir a mesma explicação, espaços de alinhamento removidos das junções e menos metadados redundantes. Todas as 22 tabelas continuam disponíveis.
- [Agente](../src/agent.py) e [contrato](../src/llm.py) com as instruções de geração e síntese e o objeto de gráfico da 2.1. A descrição da medida admite listas curtas. A formatação local exige até cinco categorias textuais distintas, uma medida numérica, resultado completo e ausência de gráfico ou reparo. O arredondamento final preserva a precisão pedida. Gráficos aceitam somas monetárias em Decimal.
- A separação dos experimentos ficou nos scripts de avaliação. O chat não tem seletor de variantes, novas chamadas de decisão ou dependências adicionais.

## Protocolo de confirmação

A é a [2.1](ETAPA_2_1.md) reexecutada, com arquivos conferidos pelo [manifesto da versão](results/etapa_21/config.json). As duas versões usaram `gpt-6-luna`, DuckDB 1.5.5, a mesma conexão somente leitura e a mesma base de 211.824.495 internações. Foram oito pares simultâneos, cada um sequencial, com 136 em cada ordem por rodada. A ordem da pergunta inverte na rodada seguinte. Os gabaritos da execução 9, os enunciados e o comparador SIHRD9 v2.2 permaneceram congelados.

Os tempos de `ask` vão até a resposta completa, incluindo fila local, reparos e síntese. Mediana e p95 consolidados usam os 816 turnos de cada versão. Os intervalos de 95% reamostram 2.000 vezes os 272 IDs, mantendo cada par e as três repetições juntos. Eles descrevem sensibilidade à composição das perguntas. A carga do provedor e o cache são compartilhados. A amostra é de desenvolvimento e uma das 272 perguntas consta literalmente no prompt. A nota automática verifica ação, resultado nas colunas exigidas, presença de texto e ressalvas previstas. Não é uma revisão integral dos textos.

Os custos seguem as [mesmas tarifas e regras da 2.1](../src/telemetry.py), com leitura e gravação de cache descontadas da entrada comum e raciocínio incluído na saída. São estimativas de API. Os valores principais excluem máquina local, retentativas sem uso reportado, triagem, controles e 11 pares preliminares separados para preservar o suporte a Decimal antes de reiniciar a medição.

## Reprodução

As respostas brutas e as cópias de fontes das etapas 2.1 e 2.2 ficam locais. Os CSVs preservam os resultados sem exigir acesso ao provedor. Para repetir a triagem, use uma cópia de trabalho com os snapshots verificados e sem checkpoints na pasta `isolados`. O executor retoma arquivos já salvos.

```bash
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py'
.venv/bin/python -m eval.summarize_pairs eval/results/etapa_23

# Chamadas pagas
.venv/bin/python -m eval.isolated_23
.venv/bin/python -m eval.paired \
  --baseline eval/results/etapa_22/snapshot_21 \
  --baseline-config eval/results/etapa_21/config.json \
  --output eval/results/repeticao_23
.venv/bin/python -m eval.summarize_pairs eval/results/repeticao_23
.venv/bin/python -m eval.run_eval --controle --workers 4
.venv/bin/python -m eval.audit_stream eval/results/repeticao_23/stream.jsonl
.venv/bin/python eval/testa_continuidade.py --completo
# Com a API local no ar
.venv/bin/python eval/testa_graficos.py
```
