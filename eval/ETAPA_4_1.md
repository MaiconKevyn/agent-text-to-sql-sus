# Etapa 4.1 · Esforço de raciocínio na geração de SQL

**O esforço fixo `low` foi a opção mais rápida e barata nas três rodadas.** Contra `medium` explícito, reduziu a mediana em 17,92%, o p95 em 26,16% e o custo estimado por pergunta em 16,05%. Acertou seis turnos a mais. A diferença de acurácia é inconclusiva.

[Configuração e hashes](results/etapa_41/config.json) · [Rodadas](results/etapa_41/rodadas.csv) · [Turnos](results/etapa_41/turnos.csv) · [Intervalos](results/etapa_41/intervalos.csv) · [Guia de avaliação](README.md)

Os seletores e os scripts exclusivos desta comparação foram retirados após a [etapa 4.1.1](ETAPA_4_1_1.md). O agente passou a usar `low` diretamente na geração inicial.

## Configuração experimental

Até esta etapa, o agente passava `medium` ao cliente, mas o cliente omitia o campo para GPT-6 Luna. O modo experimental `default` preservava essa omissão. A comparação abaixo mede **níveis explícitos** e não determina o ganho em relação ao padrão implícito da API. O padrão implícito não foi uma quinta variante.

| Variante | Modo | Primeira geração SQL |
|---|---|---|
| A | medium | Sempre medium |
| B | low | Sempre low |
| C | local | Low para perguntas curtas e diretas selecionadas por regras de texto. Medium nos demais casos. |
| D | decisions | Low somente quando Decisions escolhe low com confiança ≥ 0,80. Medium em qualquer outro caso, inclusive falha. |

Os seletores C e D usavam medium em perguntas com histórico ou contexto de tema. O teste usou perguntas isoladas, sem repassar gabaritos ou rótulos de dificuldade ao agente. O contexto SQL completo, o reparo, a síntese e o roteamento de painéis foram preservados.

## Conjunto principal

Cada versão respondeu a 272 perguntas em cada rodada. Foram 798 oportunidades de consulta e 18 de recusa por versão. A nota automática mede ação, equivalência dos resultados e ressalvas exigidas. Não avalia toda a qualidade da redação.

| Variante | Acertos | Ação correta | SQL equivalente | Média | Mediana | p95 | US$/mil perguntas | US$/mil acertos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| A · medium | 797/816 (97,67%) | 816 | 779/798 | 7,77 s | 6,41 s | 17,35 s | 0,6244 | 0,6393 |
| B · low | 803/816 (98,41%) | 815 | 786/798 | 6,15 s | 5,26 s | 12,81 s | 0,5242 | 0,5327 |
| C · local | 799/816 (97,92%) | 815 | 781/798 | 7,86 s | 6,41 s | 17,73 s | 0,6130 | 0,6252 |
| D · Decisions | 799/816 (97,92%) | 815 | 781/798 | 8,39 s | 6,56 s | 19,23 s | 0,6463 | 0,6592 |

| Rodada | Acertos A / B / C / D | Medianas em s A / B / C / D | Custo em US$ A / B / C / D | Quartetos com custo |
|---|---|---|---|---:|
| 1 | 268 / 268 / 267 / 267 | 6,23 / 5,30 / 6,00 / 6,41 | 0,17111 / 0,14766 / 0,16513 / 0,17644 | 272 |
| 2 | 266 / 266 / 267 / 266 | 6,28 / 5,51 / 6,51 / 6,35 | 0,16868 / 0,14046 / 0,16792 / 0,17384 | 271 |
| 3 | 263 / 269 / 265 / 266 | 6,82 / 5,09 / 6,66 / 7,07 | 0,16844 / 0,13858 / 0,16590 / 0,17577 | 271 |

A mediana da geração SQL caiu de 4,61 s em A para 3,37 s em B. Os tokens médios de raciocínio dessa chamada caíram de 292,9 para 110,4 nos quartetos com custo completo.

C usou low em 165/816 turnos. Economizou 1,83% e a variação da mediana foi inconclusiva. Em D, o classificador sugeriu low 297 vezes, das quais 21 atingiram o limiar. As 816 classificações tiveram mediana de 0,26 s e custaram juntas US$ 0,01555. O custo total por pergunta aumentou 3,50% em relação a A. O p95 subiu 1,88 s.

## Incerteza e revisão de perdas

O intervalo de 95% de B menos A foi de −0,61 a +1,96 ponto percentual em acurácia, de −1,63 a −0,80 s na mediana, de −5,53 a −2,97 s no p95 e de −US$ 0,1136 a −US$ 0,0872 por mil perguntas. A vantagem de tempo e custo se manteve. Não foi demonstrada equivalência de qualidade.

B acertou 12 turnos em que A errou e perdeu seis que A acertou. O saldo positivo veio da terceira rodada. As seis perdas ocorreram em quatro perguntas.

- `gt_gt230` nas três rodadas. O SQL devolveu o desfecho como booleano. Ao mapear para os rótulos do gabarito, as 25 linhas, contagens e médias coincidiram em cada rodada. O SQL também omitiu filtros de validade do gabarito. A nota original foi preservada.
- `gt_gt196` na primeira rodada. A igualdade com O82 perdeu subcategorias. A consulta devolveu sete anos dos 18 esperados.
- `trap_tempo_2007` na segunda rodada. B explicou a falta de cobertura, mas consultou e retornou zero em vez de recusar.
- `gt_gt213` na segunda rodada. A comparação de mortalidade por faixa etária passou na revisão auxiliar de rótulos de internação eletiva.

Sem a pergunta `demo_mulheres_2019`, presente no prompt, os acertos A/B/C/D foram 794/800/796/796 em 813. Pela [revisão auxiliar](revisao_21.yaml), foram 800/807/803/803 em 816. Nenhum desses recortes substitui a nota oficial.

## Controles

As 66 perguntas dos quatro controles anteriores foram repetidas três vezes. São casos de regressão já conhecidos, com 147 consultas, 30 recusas e 21 esclarecimentos por variante.

| Variante | Acertos | Mediana | p95 | US$/mil perguntas |
|---|---:|---:|---:|---:|
| A | 198/198 | 4,27 s | 9,11 s | 0,3751 |
| B | 198/198 | 3,40 s | 6,76 s | 0,3371 |
| C | 197/198 | 3,88 s | 8,96 s | 0,3810 |
| D | 198/198 | 4,30 s | 9,62 s | 0,3958 |

Todas as ações e resultados SQL dos controles foram corretos. C perdeu uma ressalva em `ctrl_recusa_posterior`. A resposta recusou corretamente, mas não continha os termos exigidos. C usou low seis vezes e D nenhuma.

## Protocolo

O executor usou GPT-6 Luna, DuckDB 1.5.5, 211.824.495 internações e oito workers. Os 266 gabaritos principais foram executados antes das chamadas e a pontuação usou o [snapshot histórico](gold_snapshot.json). Os [49 gabaritos SQL dos controles](results/etapa_41/controle.json) foram congelados antes de rodar. Cada quarteto fez chamadas independentes. A ordem dos modos variou por pergunta e rodada, com as perguntas embaralhadas. Os tempos são de ponta a ponta no agente, sem interface.

O sumarizador verificou hashes, ordem, esforço enviado ao SDK, pontuação e telemetria. Os intervalos usam 2.000 reamostragens de IDs mantendo juntas as repetições disponíveis. A síntese de `proc_partos_cesarea_vs_normal` falhou por limite da API em D na rodada 2 e C na rodada 3. Ambas contam no tempo e na nota. Custos usam somente os 814 quartetos completos do conjunto principal e os 198 dos controles. São estimativas pela tabela de preços do projeto. Restringindo também a mediana aos 814 quartetos completos, A/B/C/D mediram 6,39/5,26/6,41/6,56 s.
