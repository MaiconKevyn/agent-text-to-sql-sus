# Etapa 4.1.1 · Main versus low explícito

O esforço `low` reduziu a mediana em 21,98% e o custo estimado em 17,94% no conjunto principal. Acertou três turnos a menos. A diferença de acurácia é inconclusiva e ainda admite uma perda de até 1,47 ponto percentual no intervalo de 95%. Após a medição, adotamos `low` como padrão na geração inicial de SQL e removemos os seletores experimentais. A versão A representa a main anterior à consolidação.

[Rodadas](results/etapa_411/rodadas.csv) · [Turnos](results/etapa_411/turnos.csv) · [Intervalos](results/etapa_411/intervalos.csv) · [Configuração](results/etapa_411/config.json) · [Snapshot da main](results/etapa_411/main.json)

## Conjunto principal

| Rodada | Acertos main / low | Mediana em s main / low | US$ main / low | Pares com custo |
|---|---|---|---|---:|
| 1 | 267 / 265 | 6,37 / 5,28 | 0,17003 / 0,13750 | 271 |
| 2 | 265 / 264 | 6,66 / 4,98 | 0,16693 / 0,14082 | 272 |
| 3 | 266 / 266 | 5,74 / 4,69 | 0,17011 / 0,13781 | 272 |
| Total | 798 / 795 | 6,30 / 4,92 | 0,50707 / 0,41612 | 815 |

| Métrica | A · main | B · low |
|---|---:|---:|
| Acerto automático | 798/816 (97,79%) | 795/816 (97,43%) |
| Ação correta | 815/816 | 816/816 |
| Equivalência do resultado SQL | 780/798 | 777/798 |
| Tempo médio | 7,49 s | 6,05 s |
| p95 | 16,35 s | 13,49 s |
| Mediana da geração SQL | 3,85 s | 3,09 s |
| Tokens médios de raciocínio na geração SQL | 290,85 | 112,21 |
| US$ por mil perguntas | 0,6222 | 0,5106 |
| US$ por mil acertos | 0,6354 | 0,5241 |

Em 785 pares, ambos acertaram. Em oito, ambos erraram. A main acertou sozinha em 13 e low em dez. Excluindo o exemplo literal do prompt, foram 795 e 792 acertos em 813. Pela [revisão auxiliar](revisao_21.yaml), foram 802 e 799 em 816. A avaliação automática cobre ação, resultados e ressalvas exigidas. Não mede integralmente a qualidade da redação.

- Em `gt_gt141` na primeira rodada, low usou E1% em vez das categorias E10 a E14 e contou 2.490.029 internações em lugar de 2.474.872.
- Em `gt_gt196` na primeira rodada, low tratou a categoria O82 como código exato e retornou sete dos 18 anos esperados.
- Em `gt_gt134` nas rodadas 2 e 3, low apresentou 26 linhas em vez de 13 para a comparação lado a lado de MA e RS.
- Em `gt_gt230`, as três respostas de low coincidiram com os valores esperados após converter o booleano de óbito nos rótulos do gabarito. Mantivemos a nota oficial.

A síntese da main recebeu um RateLimitError em `proc_partos_cesarea_vs_normal` na primeira rodada. A falha permaneceu no tempo e na nota. A comparação financeira e os tokens médios usam apenas os 815 pares completos. Nesse recorte, as medianas foram 6,26 e 4,91 s, com 798 e 794 acertos.

## Controles

Nos 66 controles conhecidos repetidos três vezes, cada variante acertou 198/198, incluindo 147 consultas, 30 recusas e 21 esclarecimentos. A mediana passou de 3,62 para 3,41 s e o custo por mil de US$ 0,3777 para US$ 0,3235. O intervalo da mediana inclui zero.

## Protocolo

A usou o código da main em dadd863, carregado por [paired.baseline](paired.py), com esforço omitido. B usou o agente da [etapa 4.1](ETAPA_4_1.md) com `low` explícito só na geração inicial de SQL. Uma verificação prévia no SDK confirmou parâmetros iguais salvo o esforço. Nos 2.028 turnos a telemetria confirmou os níveis esperados e nenhuma classificação Decisions.

O executor da [etapa 4.1](ETAPA_4_1.md) foi usado com dois modos e ordem AB/BA alternada por pergunta e rodada. As chamadas foram independentes, com oito workers, GPT-6 Luna e a mesma base SIHRD9 de 211.824.495 internações. Antes da inferência, os 266 gabaritos SQL principais e os 49 dos controles foram executados e comparados com os resultados congelados da 4.1, sem divergências.

Os tempos são de ponta a ponta no agente. Os custos foram estimados pela telemetria do projeto. Os intervalos usam 2.000 reamostragens por pergunta, preservando os pares e suas repetições. No conjunto principal, os intervalos de 95% de low menos main foram de −1,47 a +0,61 p.p. no acerto, de −1,60 a −0,82 s na mediana, de −3,91 a −1,65 s no p95 e de −US$ 0,1253 a −US$ 0,0980 por mil perguntas.
