# Terra e Luna nas 400 perguntas do SIHRD9 v3.2

**Manter o Luna como padrão.** Em três rodadas, o Terra passou em 1.175 de 1.200 turnos e o Luna em 1.173. O saldo de dois acertos (+0,17 ponto percentual) tem intervalo de 95% de −1,33 a +1,75 ponto. O Terra custou 7,10 vezes o valor do Luna. A vantagem observada no [piloto dirigido](TERRA_LUNA.md) ficou concentrada nas perguntas selecionadas para aquele teste.

[Configuração e hashes](results/terra_luna_400/config.json) · [Por pergunta](results/terra_luna_400/pares.csv) · [Turnos](results/terra_luna_400/turnos.csv) · [Rodadas](results/terra_luna_400/rodadas.csv) · [Intervalos](results/terra_luna_400/intervalos.csv)

## Resultado da nova coleta

Cada modelo recebeu as mesmas *n* = 400 perguntas únicas em *K* = 3 rodadas. A tabela V do [artigo](../paper/main.pdf) usa os percentuais de cada rodada. Em [rodadas.csv](results/terra_luna_400/rodadas.csv), filtre por `group=total` e `round` de 1 a 3. Separe os modelos por `side` e divida `correct` ou `result_ok` por 400. O desvio-padrão amostral (DP) dessas três taxas usa divisor *K* − 1 na variância. O agregado `round=0` inclui as mesmas execuções e fica fora do cálculo. O DP descreve a variação entre rodadas. O intervalo pareado acima mede a incerteza da diferença entre modelos.

| Métrica | GPT-6 Luna (A) | GPT-6.1 Terra (B) |
|---|---:|---:|
| Acerto completo | 1.173/1.200 (97,75%) | 1.175/1.200 (97,92%) |
| Acerto completo, média ± DP (%) | 97,75 ± 0,66 | 97,92 ± 0,29 |
| Rodadas 1, 2 e 3, de 400 | 389, 390, 394 | 391, 391, 393 |
| Perguntas aprovadas nas três rodadas | 382/400 | 385/400 |
| Ação correta | 1.200 | 1.200 |
| SQL executado | 1.200 | 1.198 |
| Resultado SQL aceito | 1.177 (98,08%) | 1.181 (98,42%) |
| Resultado SQL aceito, média ± DP (%) | 98,08 ± 0,80 | 98,42 ± 0,29 |
| Modo exato / com colunas adicionais | 887 / 290 | 849 / 332 |
| Divergência de resultado / falha de execução | 23 / 0 | 17 / 2 |
| Resultado aceito sem ressalva obrigatória | 4 | 6 |
| Recusas / esclarecimentos indevidos / exceções finais | 0 / 0 / 0 | 0 / 0 / 0 |
| Reparos SQL / sínteses pelo modelo | 10 / 633 | 44 / 618 |
| Latência média / mediana / p95 (s) | 6,68 / 5,87 / 14,23 | 10,01 / 5,36 / 13,63 |
| Chamadas concluídas / sem custo conhecido | 1.843 / 0 | 1.862 / 0 |
| Tokens de entrada / lidos do cache | 16.344.646 / 15.593.207 | 16.775.731 / 16.032.375 |
| Tokens de saída / raciocínio incluído | 810.909 / 236.784 | 590.931 / 96.795 |
| Custo estimado da coleta | US$ 0,3234 | US$ 2,2979 |
| Custo Flex por mil turnos | US$ 0,2695 | US$ 1,9149 |

Nos 1.200 pares, ambos passaram em 1.151 turnos, só o Terra em 24, só o Luna em 22 e nenhum em três. Por pergunta, o Terra teve mais acertos em 15 IDs, o Luna em 13 e houve empate em 372. Na comparação do resultado SQL, os dois passaram em 1.160 pares, só o Terra em 21, só o Luna em 17 e ambos falharam em dois. O intervalo de 95% da diferença de resultado SQL foi de −1,00 a +1,75 ponto percentual.

O [avaliador](scoring.py) exige a ação correta, o resultado aceito, texto e as ressalvas previstas. Ele permite realinhamento de colunas, precisão e equivalências declaradas por caso. O modo exato exige também a mesma largura da tabela. As verificações automáticas não garantem a correção de cada frase. Todas as perguntas pedem SQL, portanto a coleta não mede a capacidade de recusar perguntas impossíveis ou esclarecer ambiguidades.

### Acertos por recorte

| Recorte | Turnos por modelo | Luna | Terra | Saldo do Terra |
|---|---:|---:|---:|---:|
| Fácil | 300 | 300 | 300 | 0 |
| Médio | 300 | 295 | 294 | −1 |
| Difícil | 300 | 293 | 292 | −1 |
| Muito difícil | 300 | 285 | 289 | +4 |
| 40 perguntas do piloto, em novas sessões | 120 | 103 | 113 | +10 |
| Outras 360 perguntas | 1.080 | 1.070 | 1.062 | −8 |
| Sem o exemplo literal do prompt | 1.197 | 1.170 | 1.172 | +2 |

As últimas três linhas são análises separadas. O piloto Standard selecionou 17 perguntas com erros anteriores do Luna e 23 controles e registrou 108 e 116 acertos, respectivamente para Luna e Terra. Todas as 400 perguntas foram executadas novamente em Flex. Nas 360 restantes, a diferença de −0,74 ponto teve intervalo de 95% de −1,94 a +0,37 ponto. São questões de desenvolvimento já observadas. O [protocolo 6.2](ETAPA_6_2.md) continua com a v3.1 e seu controle cego separado.

### O que mudou por pergunta

- O Terra acertou as três rodadas em quatro IDs nos quais o Luna falhou nas três. Em `s54_x15`, o Terra usou como denominador as saídas para outra UF e informou 40,68% para Acre–Rondônia. O Luna dividiu pelo total de altas de residentes e informou 0,81%. Em `s54_x04` e `s54_x49`, o Luna teve problemas com a população de municípios e a posição dos diagnósticos que saíram do grupo dos 20 primeiros. Em `gt_gt232`, acertou o SQL e omitiu a ressalva sobre a cobertura parcial de 2025.
- O Luna acertou as três rodadas em dois IDs nos quais o Terra falhou nas três. Em `gt_gt203`, o Terra apresentou inverno e demais meses em colunas, com 18 linhas em vez de 36. Ao reorganizar as colunas para conferência, todos os valores coincidiram nas três rodadas. Em `proc_partos_cesarea_vs_normal`, o Terra retornou 19.493.936 partos normais em duas rodadas contra 19.449.830 no gabarito. Na outra, as contagens bateram e o rótulo de cesárea divergiu.
- Em `unans_leitos`, o Terra retornou 5.571 linhas nas três rodadas, contra 5.570 na série de 2021. O Luna falhou em duas. Em `gt_gt215`, o Terra acrescentou uma comparação com 2018 em duas rodadas e reduziu o resultado de 362 para 151 municípios. Em `s54_x12` e `unans_populacao`, o Terra esgotou os reparos na segunda rodada. As falhas permaneceram no denominador.

A inspeção dos casos ajuda a distinguir erros de interpretação e restrições do comparador. Não alteramos a pontuação após a análise.

## Preço e tempo

O piloto usou Standard. Para a avaliação completa usamos [Flex](https://developers.openai.com/api/docs/guides/flex-processing), que permite encadear geração, execução no DuckDB, reparos e síntese com as [tarifas do Batch](https://developers.openai.com/api/docs/pricing). O [Batch assíncrono](https://developers.openai.com/api/docs/guides/batch) tem janela de 24 horas por lote. O fluxo Flex mantém a alternância por pergunta e permite medir o tempo de cada turno.

| US$ por milhão de tokens, contexto curto | Entrada | Cache lido | Gravação 30 min | Gravação 12 h | Saída |
|---|---:|---:|---:|---:|---:|
| Luna Flex | 0,05 | 0,005 | 0,0625 | 0,125 | 0,25 |
| Terra Flex | 0,50 | 0,025 | 0,625 | 1,25 | 2,50 |

Os 2.400 turnos custaram cerca de **US$ 2,62** pela telemetria da API, excluindo infraestrutura. Reaplicar as tarifas Standard aos mesmos tokens e ao mesmo cache daria US$ 5,24. Essa simulação não prevê a utilização de cache em uma nova coleta. O intervalo de 95% para o custo adicional do Terra por mil turnos foi de US$ 1,58 a US$ 1,72.

A mediana do Terra foi 0,51 s menor (intervalo de −0,77 a −0,22 s). O intervalo da diferença de p95 foi de −2,45 a +0,97 s. Dezesseis chamadas do Terra receberam `flex_unavailable`, oito em cada uma das duas últimas rodadas. Cada uma aguardou 300 s e foi concluída em Flex. Essas tentativas indisponíveis não geram cobrança. A espera soma 4.800 s entre trabalhadores paralelos, ou 4 s por turno do Terra em média. Descontando só a espera programada, a média do Terra seria 6,01 s. A tabela preserva a espera integral. A latência depende da capacidade Flex, da rede e da carga local e não representa o chat Standard.

## Reprodução

Em 20/12/2026, validamos as 400 referências da [v3.2](sihrd9_v32.yaml) no SIHRD9 local de 211.824.495 internações, em leitura, com `eval.run_eval --validar`. Conferimos os hashes antes e depois da validação e usamos o [snapshot congelado](gold_v32.json) na coleta. `demo_mulheres_2019` também aparece no prompt. O agente e o avaliador são de `31e91ca`. O manifesto registra o hash do novo [executor](terra_luna_400.py), ainda local durante a coleta.

Oito trabalhadores executaram sessões novas com contexto completo, geografia padrão, esforço explícito `low` apenas na geração inicial, até dois reparos e 8.192 tokens de saída por chamada. O modelo variou em todas as chamadas do turno. Cada modelo iniciou 200 pares por rodada. A ordem inicial usou a semente 6200, foi invertida em R2 e restaurada em R3. Embaralhamos os IDs com sementes 6201 a 6203. Os intervalos percentis de 95% usam 10.000 reamostragens pareadas por ID, estratificadas por dificuldade, semente 6204, preservando os seis turnos de cada ID. As diferenças são Terra menos Luna. A rodada zero nos CSVs agrega todas as rodadas.

```bash
# Conferência local das referências
.venv/bin/python -m eval.terra_luna_400

# Nova coleta paga em pasta inédita, com validação antes da inferência
out="eval/results/terra_luna_400/rodada_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.terra_luna_400 --executar "$out"

# Reavaliação local sem chamar modelos
.venv/bin/python -m eval.resumo_terra_luna_400 "$out" "$out/resumo"
```

Os arquivos publicados contêm apenas configuração, métricas e identificadores de casos. As respostas e consultas geradas permanecem locais.
