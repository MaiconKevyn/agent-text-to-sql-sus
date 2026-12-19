# Etapa 3.2 · Seleção do contexto de SQL

**Experimento encerrado.** A geração e o reparo usam sempre o dicionário completo. O código de seleção e a configuração experimental foram retirados. O dicionário completo teve a menor mediana e o menor p95 nas três rodadas principais. A seleção local diminuiu a entrada do gerador em 20,4%, mas a economia estimada na conta do fluxo inteiro foi de 0,45% e o intervalo inclui zero. Com Decisions, o custo por pergunta subiu 2,11%. Nenhuma das duas alternativas mostrou ganho de acurácia.

[Rodadas](results/etapa_32/rodadas.csv) · [Turnos](results/etapa_32/turnos.csv) · [Etapas](results/etapa_32/etapas.csv) · [Intervalos](results/etapa_32/intervalos.csv) · [Configuração](results/etapa_32/config.json)

## Conjunto principal

São 272 perguntas, repetidas três vezes em cada modo. A referência A foi executada junto com B e C. As setas seguem a ordem **completo → local → Decisions**. Os tempos são de ponta a ponta no agente. Cada custo é a soma estimada em USD para os trios com telemetria completa.

| Rodada | Acertos | Mediana (s) | p95 (s) | USD por variante |
|---|---|---|---|---|
| 1 | 269 → 268 → 267 | 6,83 → 8,02 → 7,08 | 18,47 → 20,92 → 20,08 | 0,18330 → 0,18632 → 0,18383 |
| 2 | 266 → 264 → 266 | 6,47 → 7,98 → 7,66 | 17,17 → 21,85 → 19,89 | 0,17458 → 0,17305 → 0,18212 |
| 3 | 267 → 266 → 267 | 6,73 → 7,67 → 7,47 | 16,63 → 21,18 → 17,96 | 0,17355 → 0,16967 → 0,17671 |

| Métrica | A · Completo | B · Local | C · Decisions |
|---|---:|---:|---:|
| Acerto automático | 802/816 (98,28%) | 798/816 (97,79%) | 800/816 (98,04%) |
| Ação correta | 816/816 | 814/816 | 815/816 |
| Resultado SQL equivalente | 784/798 | 780/798 | 782/798 |
| Acertos ganhos / perdidos frente a A | — | 6 / 10 | 4 / 6 |
| Reparos | 4 | 5 | 1 |
| Mediana | 6,63 s | 7,82 s | 7,44 s |
| p95 | 17,25 s | 21,49 s | 19,80 s |
| Custo dos 813 trios completos | US$ 0,53144 | US$ 0,52904 | US$ 0,54266 |
| US$ por mil acertos nesses trios | 0,6651 | 0,6638 | 0,6800 |

**Precisão das diferenças.** O intervalo de 95% da mudança de acurácia frente a A foi de −1,47 a +0,37 ponto percentual em B e de −1,10 a +0,49 em C. Na mediana, B acrescentou 1,19 s (intervalo de +0,77 a +1,55 s) e C acrescentou 0,81 s (+0,34 a +1,08 s). Por mil perguntas, a mudança de custo de B ficou entre −US$ 0,0187 e +US$ 0,0118, e a de C entre +US$ 0,0021 e +US$ 0,0241. Reamostramos 2.000 vezes os IDs inteiros, mantendo juntas as repetições e as variantes.

**Falhas de serviço.** Em `proc_partos_cesarea_vs_normal` houve um `RateLimitError` na síntese em cada rodada (B, C, B). As três falhas pesam no tempo e na acurácia. Como o agente não devolveu o resultado, contam também como ausência de evidência SQL. Excluímos os três trios inteiros só da comparação de custo. Restringindo todas as métricas aos 813 trios, A/B/C acertaram 799/797/798 vezes, com medianas de 6,62/7,77/7,41 s.

## Por que a redução do prompt não compensou

| Apenas geração inicial, 816 chamadas por modo | A | B | C |
|---|---:|---:|---:|
| Tokens de entrada | 10.590.342 | 8.426.478 | 10.196.460 |
| Entrada lida do cache | 99,42% | 98,80% | 99,63% |
| Tokens de saída | 525.820 | 563.858 | 539.232 |
| Mediana | 4,63 s | 5,50 s | 4,70 s |
| US$ | 0,37581 | 0,37774 | 0,37581 |

- **Local.** A seleção em si levou 0,027 ms de mediana e aplicou um perfil menor em 768/816 turnos. A saída do gerador cresceu 7,2%. A maior parte dos tokens de entrada economizados já custava a tarifa reduzida de leitura. A geração sozinha ficou ligeiramente mais cara.
- **Decisions.** A classificação acrescentou uma chamada por pergunta, com mediana de 0,264 s, 192.999 tokens de entrada e US$ 0,01930 no total. Em 612/816 turnos a confiança ficou abaixo de 0,65. Em outros 36 a escolha aceita foi o perfil completo. Só houve recorte em 168 (20,6%), sendo 87 de diagnósticos, 51 de geografia e 30 de procedimentos. O perfil geral nunca ultrapassou ou atingiu o limiar.
- **Alcance.** As variantes compartilham o cache do provedor e a carga do DuckDB. A e os retornos ao contexto completo de C reutilizam o mesmo prompt. Os números descrevem este lote intercalado, com cache aquecido. Uma carga esparsa pode mudar o custo.

## Como interpretar a qualidade

O [comparador](scoring.py) confere a ação, os resultados executados, a presença de texto e as ressalvas marcadas. Uma resposta aberta pode conter erros fora desses critérios. O conjunto principal inclui `demo_mulheres_2019`, também presente nos exemplos. Os controles ficam separados.

Na inspeção de divergências, `gt_gt196` mostrou um erro semântico em B na primeira rodada e A na segunda. A consulta usou igualdade com `O82` para uma categoria que inclui subcódigos e devolveu 7 anos em vez de 18. Já em `gt_gt212`, B na segunda rodada informou corretamente MA, 2021 e 33,94% no texto, mas trouxe 36 grupos quando a referência esperava apenas o primeiro. Mantivemos a pontuação congelada em ambos os casos.

## Controles

Em cada linha, cada variante acertou todos os turnos. As colunas com três números seguem A → B → C. Os 54 casos distintos somam 162 turnos por modo.

| Conjunto | Acertos por modo | Mediana (s) | p95 (s) | USD por variante |
|---|---:|---|---|---|
| [12 anteriores](results/controle_32_12/rodadas.csv) | 36/36 | 3,47 → 3,79 → 3,67 | 11,12 → 6,99 → 6,49 | 0,01119 → 0,01039 → 0,01200 |
| [24 da etapa 2.4](results/controle_32_24/rodadas.csv) | 72/72 | 4,02 → 4,66 → 4,33 | 7,29 → 9,17 → 7,30 | 0,02790 → 0,02800 → 0,02999 |
| [18 novos](results/controle_32/rodadas.csv) | 54/54 | 3,70 → 3,98 → 4,03 | 6,95 → 8,10 → 7,29 | 0,02008 → 0,01911 → 0,02126 |

O [controle novo](controle_32.yaml) foi criado depois de congelar o código. Conferimos que as perguntas normalizadas não repetiam literalmente os conjuntos anteriores, os exemplos, a auditoria e os pedidos da 3.1. Antes da primeira chamada desse lote, validamos os [14 resultados SQL](results/controle_32/gold.json) com uma segunda formulação de cada consulta. Os outros quatro casos pedem duas recusas e dois esclarecimentos de geografia. O acerto máximo nesse conjunto pequeno deixa pouca margem para detectar diferenças.

**Risco de omissão.** Em [`c32_misto_proc`](results/controle_32/turnos.csv), C escolheu procedimentos nas três repetições. O agente chegou às 12.908 AIHs corretas usando `hospital` e `municipios`, mesmo sem as definições dessas tabelas no perfil. B detectou a mistura e usou o contexto completo. Uma conferência textual dos nomes após FROM e JOIN nos SQLs de perfil reduzido sem reparo encontrou esse problema em três das 12 consultas de C no controle novo. No conjunto principal, não encontrou ocorrências nos 746 SQLs de B e 167 de C examinados. Essa checagem é exploratória e não cobre toda a sintaxe SQL.

## Método e preservação dos resultados

As duas variantes experimentais escolhiam entre os mesmos perfis de contexto. B usava termos da pergunta. C enviava a pergunta para Decisions e usava o contexto completo em falhas ou quando a confiança ficava abaixo de 0,65. Histórico, contexto de tema e reparos mantinham o contexto completo.

Oito trabalhadores executaram trios, com uma variante por vez em cada trio. Cada pergunta passou pelas três posições em três rodadas. Usamos a mesma base de 211.824.495 internações, o mesmo gerador e o mesmo comparador. Os tempos medem o agente do vínculo de valores à resposta final, incluindo eventuais reparos.

As tabelas de resultados e o manifesto registram a execução histórica. Os hashes identificam os arquivos daquela versão. O [controle novo](controle_32.yaml) foi reutilizado na [etapa 3.3](ETAPA_3_3.md).
