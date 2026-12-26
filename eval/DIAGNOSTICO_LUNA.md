# O diagnóstico do Decisions ajuda o Luna a corrigir SQL?

**Não observamos ganho nesta coleta.** A revisão orientada (D) preservou os mesmos acertos e erros da revisão neutra com a mesma seleção (C). Em relação ao agente original (A), ambas perderam um acerto e não recuperaram nenhum. Mantivemos o fluxo padrão do chat.

[Protocolo](DIAGNOSTICO_PROTOCOLO.md) · [Manifesto](results/diagnostico_luna/config.json) · [Por turno](results/diagnostico_luna/turnos.csv) · [Rodadas e níveis](results/diagnostico_luna/acertos.csv) · [Intervalos](results/diagnostico_luna/intervalos.csv) · [Sensibilidade](results/diagnostico_luna/sem_exemplo.csv) · [Recursos](results/diagnostico_luna/recursos.csv)

## Desenho e resultados

Em 26/12/2026, confirmamos os 400 gabaritos da v3.2 no SIHRD9 de 211.824.495 AIHs. Congelamos o protocolo e o [avaliador](diagnostico_luna.py) em `cf34682`, com o agente de `9f5e9b2`. Fizemos três rodadas novas do Luna Standard com as 400 perguntas, em 12 trabalhadores, com sessões independentes. As quatro variantes partiram da mesma resposta inicial por pergunta e rodada. São **1.200 gerações iniciais e 4.800 observações de políticas**, 1.200 por variante. A [ablação anterior](ABLACAO_LUNA.md) gerava respostas independentes entre variantes e fica separada.

| Variante | R1 | R2 | R3 | Completo / 1.200 | Média ± DP | SQL / 1.200 | Média ± DP |
|---|---:|---:|---:|---:|---:|---:|---:|
| A · Original | 397 | 396 | 394 | 1.187 | 98,92 ± 0,38% | 1.191 | 99,25 ± 0,25% |
| B · Seleção estrutural | 397 | 396 | 394 | 1.187 | 98,92 ± 0,38% | 1.191 | 99,25 ± 0,25% |
| C · Seleção com Decisions, revisão neutra | 396 | 396 | 394 | 1.186 | 98,83 ± 0,29% | 1.190 | 99,17 ± 0,14% |
| D · Mesma seleção, revisão com diagnóstico | 396 | 396 | 394 | 1.186 | 98,83 ± 0,29% | 1.190 | 99,17 ± 0,14% |

R1 a R3 contam aprovações completas em 400. O DP é amostral entre os três percentuais. Todos os turnos tiveram a ação esperada e SQL executado. Nenhuma recusa, solicitação de esclarecimento ou falha técnica. A apresentou nove divergências de resultado e quatro omissões de ressalva sobre 2025, mantidas em todos os braços. C e D acrescentaram uma divergência.

- **D − A** mede a intervenção completa. Zero ganhos e uma perda em 1.200 turnos, −0,08 p.p. (IC 95% de −0,25 a 0,00) tanto em aprovação completa quanto em concordância SQL. A análise sem o exemplo do prompt manteve a única perda em 1.197 turnos.
- **D − C** isola a inclusão do parecer. Nenhuma mudança de nota. Como não houve pares discordantes, o intervalo bootstrap empírico é degenerado. Isso não demonstra equivalência. C e D produziram SQLs diferentes na única edição, com o mesmo erro de denominador.
- **C − B** teve uma perda e nenhum ganho. **B − A** não teve mudanças. Os intervalos usam 10.000 reamostragens por ID dentro da dificuldade, mantendo as doze observações juntas e condicionando nas seleções em lote.

## O que o Luna recebeu

B, C e D revisaram 22, 19 e 22 turnos por rodada. B selecionou três violações locais e 60 riscos estruturais, todos já aprovados. C e D selecionaram três violações locais, sete riscos sem alerta e 53 alertas em 553 chamadas ao Decisions. Das 553, 499 indicaram ausência de conflito e uma foi inconclusiva.

Em D, 39 alertas de população e 14 de denominador chegaram ao Luna como classe e descrição fixa do possível erro. Não houve alertas de escopo. A instrução preserva o SQL em caso de dúvida. O parecer não contém a confiança, um diagnóstico específico por cláusula ou o gabarito. Para os 53 pares, alternamos a ordem de chamada, com 27 revisões neutras primeiro e 26 orientadas primeiro. As dez revisões sem alerta foram compartilhadas entre C e D. O mesmo vale para revisões neutras comuns a B e C. Houve 161 revisões únicas, 159 sem alteração e duas edições executadas, uma em C e outra em D.

## A única pergunta com erros selecionados

Das 53 respostas com alerta, 51 passavam. As duas divergências eram da mesma pergunta, `s54_x15`. Ela pede a principal rota de atendimento fora da UF de residência e o percentual entre as saídas daquela origem. O Decisions indicou denominador nas três rodadas.

| Rodada | Inicial para Acre → Rondônia | Revisão neutra | Com parecer |
|---|---:|---:|---:|
| 1 | 40,68% | 0,81% | 0,81% |
| 2 | 0,81% | 0,81% | 0,81% |
| 3 | 0,81% | 0,81% | 0,81% |

Em R1, D retirou a restrição de atendimento fora do estado antes da soma. C contou todas as altas dos residentes. Em R2 e R3 ambas conservaram a consulta incorreta. Uma checagem independente no DuckDB confirmou 395 internações em Rondônia, 971 fora do Acre e 49.054 no total. A fração pedida é 395/971. O mesmo alerta apareceu com o denominador certo e o errado. Só uma pergunta forneceu oportunidades de correção. Não generalizamos o empate a outros erros, explicações mais específicas ou perguntas inéditas. As notas automáticas não atestam equivalência semântica nem validade clínica.

## Tempo e custo

| Variante | Média (s) | Mediana (s) | p95 (s) | Tokens entrada / saída | US$ por mil turnos | US$ por acerto |
|---|---:|---:|---:|---:|---:|---:|
| A | 6,49 | 5,56 | 13,25 | 16.440.967 / 800.140 | 0,5241 | 0,000530 |
| B | 6,64 | 5,66 | 13,97 | 17.251.880 / 814.952 | 0,5407 | 0,000547 |
| C | 6,75 | 5,67 | 14,57 | 18.166.778 / 815.863 | 0,6289 | 0,000636 |
| D | 6,75 | 5,66 | 14,57 | 18.168.393 / 815.947 | 0,6291 | 0,000637 |

Tempos de serviço somados por turno sem filas. Estimativas de API com cache e sem computação local. D custou 20,0% mais por turno que A. O acréscimo de D sobre C foi de US$ 0,00024 no conjunto. O custo estimado da coleta física foi de US$ 0,78625 em 2.546 chamadas medidas, sem lacunas de telemetria. Somar os custos das quatro variantes duplicaria etapas compartilhadas.

## Reprodução

Conferência local sem banco nem API a partir dos CSVs públicos.

~~~bash
.venv/bin/python -m eval.resumo_diagnostico_luna --conferir
~~~

Para repetir em uma pasta nova, execute na raiz. Apenas a linha com `--executar` chama modelos pagos. O manifesto é verificado ao retomar. Na coleta original, validamos com `eval.run_eval --validar` antes de usar `--validado` no mesmo banco. O primeiro comando abaixo valida e congela em conjunto.

~~~bash
out="eval/results/diagnostico_luna_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.diagnostico_luna --out "$out"
.venv/bin/python -m eval.diagnostico_luna --out "$out" --executar
.venv/bin/python -m eval.resumo_diagnostico_luna --out "$out"
~~~
