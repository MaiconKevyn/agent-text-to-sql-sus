# Etapa 6.8.1 — Jev e Decisions na verificação de SQL

**O Jev acertou 91/96 apresentações de pares (94,79%) e o Decisions 63/96 (65,63%).** Ambos sinalizaram todas as alterações. A diferença mais importante para o agente foi preservar as referências. O Decisions sinalizou oito consultas corretas nas três rodadas. O Jev aceitou todas. São 32 perguntas sintéticas repetidas, com rótulos provisórios. Este piloto justifica continuar a avaliação do Jev fora do chat.

[Casos](pares_641.yaml) · [Configuração e hashes](results/etapa_681/config.json) · [Medições por SQL](results/etapa_681/turnos.csv) · [Rodadas](results/etapa_681/metricas.csv) · [Intervalos](results/etapa_681/intervalos.csv)

## Como comparamos

Em 20/12/2026 reutilizamos os [32 pares de desenvolvimento da 6.4.1](ETAPA_6_4_1.md), quatro por classe. Conferimos o hash original, repetimos EXPLAIN e a execução somente leitura no SIHRD9. Nos 32 pares os resultados divergiram segundo o comparador. Não houve repetição literal de perguntas ou SQLs dos 16 exercícios humanos após normalização. Não usamos os 372 pares da v3.1 nem os controles inéditos. Pode haver intenções semelhantes.

Cada chamada recebeu o mesmo contexto da [avaliação do Decisions](decisions_luna.py), com o glossário da 6.4.1, 22 tabelas, 127 campos, uma pergunta e um SQL. Mesmas instruções e 11 alternativas em português, sem IDs, resultados, microdados, parceiro ou pareceres anteriores. Comparamos [Decisions](https://developers.openai.com/api/docs/guides/decisions) com gpt-6-luna e [System One](https://docs.typesafe.ai/api/system-one) com jev-1.16.0. Uma escolha explícita por consulta, sem limiar de confiança, geração ou reparo. O teste de conexão do Jev combinou Choice e Noul separadamente da medição.

Em cada rodada, sorteamos a ordem dentro de dois blocos de 32 SQLs. Cada pergunta apareceu uma vez por bloco, com 16 referências por bloco. Os dois provedores receberam cada candidato em sequência. Cada um começou 16 referências e 16 alterações por rodada. A ordem entre provedores se inverteu na rodada seguinte para o mesmo SQL. Um cliente HTTPX com conexões reutilizadas, uma chamada por vez, sem repetição técnica e com limite de dois segundos. Medimos o tempo no cliente até interpretar a escolha. Todas as 384 chamadas retornaram decisões válidas e uso de tokens. Nenhuma abstenção ou falha.

## Resultados

Uma referência exige a escolha correto. Na alteração, qualquer classe de erro conta como detecção binária. A métrica exata exige a classe proposta. Um par só pontua se ambos os lados estiverem exatos na mesma rodada. Incerteza ou falha não pontua.

| Rodada | Modelo | Pares /32 | SQL exato /64 | Falsos alertas /32 | Média (ms) | Mediana (ms) | p95 (ms) | US$ por mil |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | Decisions | 21 | 52 | 8 | 311,9 | 281,7 | 413,6 | 0,15234 |
| 1 | Jev | 31 | 63 | 0 | 195,9 | 194,6 | 229,4 | 0,07418 |
| 2 | Decisions | 21 | 52 | 8 | 284,5 | 276,6 | 371,6 | 0,07986 |
| 2 | Jev | 30 | 62 | 0 | 190,6 | 188,5 | 222,3 | 0,07418 |
| 3 | Decisions | 21 | 52 | 8 | 275,8 | 270,2 | 358,9 | 0,07986 |
| 3 | Jev | 30 | 62 | 0 | 191,4 | 182,8 | 225,1 | 0,07418 |

| Três rodadas | Decisions | Jev | Diferença Jev menos Decisions (IC 95%) |
|---|---:|---:|---:|
| Par exato | 63/96 | 91/96 | +29,17 p.p. [+13,54, +44,79] |
| SQL exato | 156/192 | 187/192 | +16,15 p.p. [+7,81, +25,52] |
| SQL binário | 168/192 | 192/192 | +12,50 p.p. |
| Classe exata no alterado | 84/96 | 91/96 | +7,29 p.p. |
| Latência média | 290,76 ms | 192,63 ms | −98,13 ms [−106,93, −90,03] |
| Mediana | 277,23 ms | 187,82 ms | −89,42 ms |
| p95 | 388,07 ms | 226,02 ms | −162,06 ms |
| US$ por mil decisões | 0,10402 | 0,07418 | −0,02984 [−0,03815, −0,02165] |

O intervalo percentil usa 10.000 reamostragens dos 32 IDs com reposição, semente 6204. Mantivemos lados, provedores e rodadas juntos. Esses intervalos descrevem a variação entre perguntas deste piloto. Não incluem mudanças futuras de rede, cache, modelo ou tarifa.

### Onde os modelos diferiram

Dos 96 pares apresentados, ambos acertaram 63, apenas Jev acertou 28, apenas Decisions acertou zero e ambos erraram cinco. As decisões foram idênticas entre rodadas em 64/64 candidatos no Decisions e 63/64 no Jev.

- **Referências.** O Decisions sinalizou N08, N13, N19, N21, N24, N25, N29 e N32 em todas as rodadas. Em N13 classificou os dois lados como tempo. A alteração troca a base da taxa de mortalidade de pessoas com 90 anos ou mais por todas as internações. O Jev aceitou a referência e identificou denominador.
- **Alterações.** O Decisions errou a classe de N04, N06, N12 e N13 nas três rodadas. O Jev divergiu em N04 nas três e em N12 nas duas últimas. N12 muda o limite de idade dentro da contagem de óbitos e mantém o divisor. A classe proposta é numerador. O Jev oscilou entre numerador e população.
- **Limite do rótulo.** Em N04, trocar ao menos uma diária por exatamente uma foi rotulado como população. Ambos escolheram numerador, assim como [os dois avaliadores da 6.4.1](results/etapa_641/candidatos.csv). A distinção entre inclusão e indicador medido merece revisão. Preservamos o gabarito congelado em todas as métricas.

### Custo e interpretação

O [preço padrão do Luna](https://developers.openai.com/api/docs/pricing) foi aplicado aos 262.236 tokens de entrada, dos quais 40.333 foram escritas curtas e 80.666 leituras de cache. Entrada comum, escrita e leitura custam US$ 0,10, 0,125 e 0,01 por milhão, respectivamente. Não houve tokens de saída. O [preço de lista do Jev](https://typesafe.ai/pricing) de US$ 0,042 por milhão incide sobre 339.111 tokens de entrada. Os 21.348 tokens de saída são gratuitos.

Estimamos US$ 0,019972 para Decisions e US$ 0,014243 para Jev, total de US$ 0,034215 nas rodadas. Dois testes de conexão fora do benchmark usaram mais 381 e 715 tokens de entrada, respectivamente (cerca de US$ 0,000068 no total). A promoção de 50% do Jev 1.16 até 31/12/2026 reduziria a parcela do Jev nas rodadas para US$ 0,007121. Não verificamos a fatura, descontos ou créditos. A vantagem de custo de lista de 28,69% no agregado cai para 7,12% nas rodadas 2 e 3, com leituras de cache no Decisions.

O tempo médio do verificador caiu 33,75%. Cada comparação usa SQL fixo e metade dos candidatos contém uma alteração intencional. Não estimamos prevalência de erros, precisão em produção, economia por resposta ou impacto de reparos. O [teste retrospectivo](REGRAS_LUNA.md) tem outro denominador. A seleção do [protocolo 6.2](ETAPA_6_2.md) continua pendente de revisão humana e comparação nos pares de desenvolvimento.

## Reprodução

O primeiro comando recalcula as tabelas sem inferência. O segundo valida os pares localmente. O bloco final exige as duas chaves do .env, cobra novas inferências e requer uma pasta nova.

```bash
.venv/bin/python -m eval.resumo_681 eval/results/etapa_681
.venv/bin/python -m eval.piloto_681

out="eval/results/piloto_681_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.piloto_681 --executar "$out" &&
  .venv/bin/python -m eval.resumo_681 "$out"
```
