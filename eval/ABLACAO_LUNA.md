# Seleção de revisões no agente SIHRD9

**Nenhuma das 126 revisões do Luna mudou a aprovação da resposta ou a concordância do resultado SQL.** Decisions direcionou cinco divergências para revisão. A diferença de quatro acertos completos entre C e B já existia nas gerações iniciais. Mantemos o agente padrão.

[Protocolo congelado](ABLACAO_PROTOCOLO.md) · [Configuração](results/ablacao_luna/config.json) · [Acertos por rodada e nível](results/ablacao_luna/acertos.csv) · [Intervalos](results/ablacao_luna/intervalos.csv) · [Recursos](results/ablacao_luna/recursos.csv) · [Notas sem respostas brutas](results/ablacao_luna/turnos.csv)

## Coleta de 26/12/2026

Usamos o agente de `ce1e13e` e congelamos a coleta em `3d11764`. No DuckDB 1.5.5 conferimos 400 gabaritos contra a v3.2, em 211.824.495 AIHs. Foram 400 perguntas distintas com 100 por nível, três rodadas por variante e 3.600 execuções novas no total. Doze trabalhadores alternaram A, B e C por ID. Não há compartilhamento de gerações entre braços. Aplicamos a mesma rubrica aos candidatos iniciais e finais. O plano de análise está separado da hipótese confirmatória futura da [etapa 6.2](ETAPA_6_2.md).

| Variante | R1 | R2 | R3 | Acerto completo, média ± DP | Total | Resultado SQL, média ± DP | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · Agente atual | 389 | 394 | 394 | 98,08 ± 0,72% | 1.177 | 98,75 ± 0,43% | 1.185 |
| B · Triagem estrutural | 394 | 390 | 395 | 98,25 ± 0,66% | 1.179 | 98,75 ± 1,00% | 1.185 |
| C · Triagem com Decisions | 396 | 394 | 393 | 98,58 ± 0,38% | 1.183 | 98,83 ± 0,38% | 1.186 |

R1 a R3 contam acertos completos em 400. Os totais usam 1.200 turnos por variante. DP amostral dos três percentuais. Em A, B e C, respectivamente, 384, 384 e 391 perguntas passaram nas três rodadas. A ação esperada era consultar em todos os casos. A e C completaram 1.200 consultas. B completou 1.199 e teve uma falha na síntese após executar o SQL. Não houve recusas ou esclarecimentos indevidos. Houve 8, 6 e 3 acertos de SQL sem a ressalva de cobertura parcial de 2025.

| Contraste | Ganhos / perdas completos | Diferença, IC 95% (p.p.) | Ganhos / perdas SQL | Diferença, IC 95% (p.p.) |
|---|---:|---:|---:|---:|
| C − B | 12 / 8 | +0,33 [−0,33, +1,00] | 9 / 8 | +0,08 [−0,58, +0,67] |
| B − A | 15 / 13 | +0,17 [−0,67, +1,00] | 10 / 10 | 0,00 [−0,75, +0,75] |
| C − A | 13 / 7 | +0,50 [−0,33, +1,33] | 8 / 7 | +0,08 [−0,67, +0,83] |

Os pares usam o mesmo ID e rodada. Os intervalos de 10.000 reamostragens por ID dentro da dificuldade mantêm as nove execuções juntas e condicionam nas seleções observadas. A [sensibilidade sem o exemplo do prompt](results/ablacao_luna/sem_exemplo.csv) mantém o contraste C − B em +0,33 p.p. com 399 perguntas. Nenhum intervalo estabelece superioridade ou equivalência.

## Onde a intervenção funcionou e onde falhou

B selecionou três violações locais e 60 consultas de risco estrutural. As 63 respostas já passavam. C consultou Decisions 565 vezes, sem falha. Dos 59 alertas, 55 entraram na cota, junto com três violações locais e cinco riscos estruturais. Cinco dos 55 alertas selecionados coincidiam com divergências de SQL. As outras 50 respostas passavam. Das 17 falhas em C, 12 ficaram fora da revisão.

Na análise posterior, reaplicamos o seletor B aos SQLs iniciais de C. As listas de 63 turnos tiveram 19 em comum. As regras isoladas selecionaram zero falhas nesses mesmos candidatos. A coluna `local_on_c` registra a prioridade se selecionado. Não inferimos respostas para as 44 revisões alternativas. A comparação direta de notas entre B e C usa gerações independentes.

Das 126 revisões neutras, 121 mantiveram o SQL. Em B, a única alteração preservou o acerto de `s54_x35`. Em C, duas preservaram acertos, uma manteve uma divergência e uma falhou. As cinco divergências selecionadas em C foram investigadas individualmente.

- **Denominador de saídas do Acre** (s54_x15, R1 e R3). Decisions indicou denominador. O revisor manteve 395/49.054 (0,81%) em vez de 395/971 (40,68%). O pedido restringia o divisor às internações fora da UF de residência.
- **Saldo anual** (s54_x30, R2). A revisão separou entradas e altas, mas criou um identificador inválido. O agente conservou a resposta original incorreta.
- **Ordenação** (s54_x06 e gt_gt089, R3). As linhas coincidiram quando ignoramos a ordem, mantendo a precisão de duas casas. A ordenação por taxas já arredondadas inverteu posições. O Luna manteve a primeira consulta e reformulou a segunda sem resolver a divergência. Os alertas de denominador e população não identificavam diretamente a diferença de ordem. Preservamos a pontuação original.

Nos dois acertos editados por C, gt_gt202 e s54_x39, os resultados continuaram aceitos. Em s54_x39 a revisão passou a contar só as linhas do procedimento solicitado. Os valores da extração permaneceram idênticos. O avaliador não comprova equivalência semântica e não houve adjudicação humana de erros silenciosos.

## Recursos

| Variante | Média (s) | Mediana (s) | p95 (s) | Tokens de entrada / saída medidos | US$ conhecidos | US$ por mil turnos | US$ por acerto |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 6,68 | 5,92 | 14,45 | 16.395.711 / 797.535 | 0,62719 | 0,52266 | 0,000533 |
| B | 7,18 | 5,84 | 14,56 | 17.324.579 / 812.596 | 0,64850 | desconhecido | desconhecido |
| C | 7,09 | 5,99 | 16,33 | 18.220.097 / 823.712 | 0,76170 | 0,63475 | 0,000644 |

B teve uma falha por limite da API na síntese em proc_partos_cesarea_vs_normal (R2), após cinco novas tentativas e 496,8 s no turno. Sem uso informado nessa chamada, o custo de B está incompleto. C custou 21,4% mais por turno que A. Só a triagem via Decisions custou US$ 0,10861. Valores estimados pelas tarifas do projeto, incluindo cache e excluindo computação local. Os tempos somam o serviço por turno sem filas de lote. A seleção em lote depende das demais perguntas.

A [triagem anterior](TRIAGEM_NOVA.md) usou 180 perguntas, gerações compartilhadas, diálogos roteirizados e cota de 23,0%. Aqui a fração foi 5,25% em perguntas conhecidas e isoladas após mudanças locais. Não atribuímos a diferença entre os estudos a uma causa única.

## Reprodução

Na revisão congelada do agente, com o código de coleta e resumo desta entrega, use um diretório novo para cada repetição. O segundo comando faz chamadas pagas ao Luna e ao Decisions. Repeti-lo na mesma pasta retoma arquivos locais. O terceiro usa os registros privados selados e dispensa banco e inferência.

~~~bash
out="eval/results/ablacao_luna_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.ablacao_luna --out "$out"
.venv/bin/python -m eval.ablacao_luna --out "$out" --executar
.venv/bin/python -m eval.resumo_ablacao_luna --out "$out"
~~~

Na coleta original o comando de validação foi `.venv/bin/python -m eval.run_eval --validar`, seguido da conferência do snapshot e gravação do manifesto antes da primeira chamada. Os CSVs públicos permitem recomputar médias, desvios, pares e intervalos sem SQL gerado, respostas ou microdados.

Para conferir as quatro tabelas derivadas usando apenas os registros públicos, execute `.venv/bin/python -m eval.resumo_ablacao_luna --conferir`.
