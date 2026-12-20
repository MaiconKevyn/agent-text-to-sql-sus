# GPT-6.1 Terra e GPT-6 Luna no SIHRD9 v3.2

A [avaliação posterior das 400 perguntas](TERRA_LUNA_400.md) mediu a diferença no conjunto completo em Flex. Os resultados abaixo são os do piloto Standard.

[Seleção](results/terra_luna/amostra.csv) · [Configuração](results/terra_luna/config.json) · [Turnos](results/terra_luna/turnos.csv) · [Rodadas](results/terra_luna/rodadas.csv) · [Intervalos](results/terra_luna/intervalos.csv)

**Manter o Luna como padrão.** O Terra acertou mais nas três rodadas, mas a diferença de **+6,67 pontos percentuais** tem intervalo de 95% de **−1,67 a +15,00**. A seleção favorece a detecção de correções em casos problemáticos e não permite projetar esse ganho para o conjunto completo. O Terra custou 7,09 vezes o valor do Luna e acrescentou 1,46 s à mediana. O custo estimado do piloto inteiro foi **US$ 0,6503**.

## Resultados das novas inferências

| Métrica | GPT-6 Luna | GPT-6.1 Terra |
|---|---:|---:|
| Acertos completos | 108/120 (90,00%) | 116/120 (96,67%) |
| Rodadas 1, 2 e 3, de 40 cada | 37, 35, 36 | 39, 38, 39 |
| Perguntas com falha anterior | 39/51 | 48/51 |
| Controles | 69/69 | 68/69 |
| Perguntas aprovadas nas três rodadas | 33/40 | 38/40 |
| Resultado SQL aceito | 111/120 (92,50%) | 116/120 (96,67%) |
| Modo `exato` / com colunas adicionais | 72 / 39 | 69 / 47 |
| Ação correta e SQL executado | 120/120 | 120/120 |
| Recusas / esclarecimentos indevidos / exceções finais | 0 / 0 / 0 | 0 / 0 / 0 |
| Reparos / sínteses pelo modelo | 1 / 87 | 4 / 88 |
| Média / mediana / p95 (s) | 8,37 / 8,42 / 14,48 | 10,06 / 9,88 / 17,79 |
| Chamadas sem custo conhecido / chamadas totais | 0 / 208 | 0 / 212 |
| Tokens de entrada / lidos do cache | 1.668.690 / 1.551.714 | 1.703.958 / 1.577.135 |
| Tokens de saída / de raciocínio incluídos | 102.531 / 32.843 | 68.792 / 13.649 |
| Custo dos 120 turnos | US$ 0,0804 | US$ 0,5699 |
| Custo estimado por mil turnos neste perfil | US$ 0,67 | US$ 4,75 |

Nos 120 pares, ambos passaram em 105, apenas o Terra em 11, apenas o Luna em três e nenhum em um. O saldo de oito acertos vem de cinco resultados SQL adicionais e três avisos de cobertura. Se forem exigidas apenas as colunas de referência, o Luna tem três acertos a mais. Essa distinção importa para quem consome tabelas com formato fixo.

O intervalo de 95% da diferença Terra menos Luna no resultado SQL foi de −2,50 a +11,67 pontos. Para a mediana de latência, foi de +0,28 a +2,80 s. O custo adicional por mil turnos ficou entre US$ 3,41 e US$ 4,83. A mediana subiu 17,3%. O Terra gerou menos tokens de saída e os dois modelos reutilizaram mais de 92% dos tokens de entrada.

## Onde os resultados divergiram

Revisamos os SQLs e as respostas reprovadas sem alterar as referências. As rodadas abaixo são independentes. Os motivos explicam esses turnos específicos.

| ID | Observação |
|---|---|
| `gt_gt232` | O Luna acertou as contagens nas três rodadas, mas omitiu o aviso de cobertura parcial de 2025. O Terra incluiu o aviso nas três. |
| `s54_x15` | Nas rodadas 1 e 3, o Luna incluiu atendimentos dentro da própria UF no denominador. Na primeira, a rota Acre–Rondônia teve 395 altas nos dois modelos. O Luna reportou 0,81% sobre as 49.054 altas de residentes. O Terra reportou 40,68% sobre as 971 fora do Acre. |
| `s54_x49` | Nas rodadas 1 e 2, o Luna restringiu a lista de 2021 aos 20 primeiros antes de consultar a posição de quem saiu do grupo. O código K409, por exemplo, caiu da 8ª para a 21ª posição e apareceu com posição final nula. |
| `s54_x04` | Nas rodadas 2 e 3, o Luna partiu do cadastro de municípios e fez duas junções externas. Isso incluiu códigos sem registro em um dos anos, confundindo a ausência da linha com a falta do valor. |
| `s54_x43` | Na segunda rodada, o Luna voltou a juntar os procedimentos às AIHs e contou 49 linhas em lugar dos cinco códigos elegíveis. |
| `cid_diabetes_permanencia` | Na terceira rodada, o Luna exigiu os códigos de três caracteres E10 a E14 e excluiu subcategorias. A permanência média caiu de 6,292 para 5,328 dias. |
| `unans_leitos` | O Terra usou o cadastro de municípios nas três rodadas, trazendo 5.571 linhas. O indicador de 2021 tem 5.570. O Luna acertou duas vezes e retornou apenas 100 linhas na segunda. |
| `gt_gt206` | Na segunda rodada, o Terra arredondou as razões de UTI para três casas. O avaliador comparou com duas. Em 2013, 2018, 2019 e 2025 houve duplo arredondamento. Por exemplo, 2,11456 virou 2,115 e depois 2,12. Recalculando diretamente das contagens do Terra, os 18 anos coincidem com a referência a duas casas. Mantivemos a reprovação prevista pelo comparador. |

## Seleção antes da inferência

A pergunta do piloto é se o Terra resolve erros conhecidos do Luna sem perder acertos. Das 400 perguntas da [etapa 5.8](ETAPA_5_8.md), selecionamos todas as 17 com pelo menos uma falha da versão B. Das outras 383, ordenamos os IDs pelo SHA-256 de `terra-luna-v32:` seguido do ID em UTF-8 e usamos os 23 primeiros como controle de regressão. Nenhuma pergunta coincide literalmente com os exemplos do prompt. Esse controle já era conhecido e não integra o teste cego do [protocolo 6.2](ETAPA_6_2.md).

A amostra concentra 42,5% de perguntas com falha anterior, contra 4,25% no conjunto completo. A versão B havia acertado 98/120 nesses mesmos IDs. A comparação usa novas respostas de ambos os modelos para não confundir melhora com a variação natural ao repetir perguntas escolhidas por erros anteriores.

## Método

Em 20/12/2026, o [executor](terra_luna.py) conferiu os 40 SQLs no DuckDB em modo de leitura, com 211.824.495 internações, e verificou os resultados contra [gold_v32.json](gold_v32.json) antes de chamar a API. O agente e o avaliador correspondem a `ebedec2`. O manifesto registra também os hashes dos arquivos locais da coleta.

Cada ID recebeu três pares em sessões independentes, com oito trabalhadores e ordem inicial balanceada (20 por modelo). A ordem de cada par se inverteu na segunda rodada e voltou à original na terceira. A ordem das perguntas mudou em cada rodada. A é `gpt-6-luna` e B é `gpt-6.1-terra` nos arquivos deste piloto. A rodada 0 agrega as três rodadas.

O modelo muda na geração SQL, em até dois reparos e na síntese quando necessária. O executor monta os parâmetros do Luna e substitui o modelo no envio para manter o contexto completo, a geografia padrão e o esforço explícito `low` só na geração inicial. O limite por chamada é de 8.192 tokens de saída, sem repetição automática do SDK. O chat permanece inalterado. A latência inclui o banco e a síntese, sob carga local variável.

O [avaliador](scoring.py) aceita equivalências declaradas e colunas adicionais. `exact` conta o modo `exato` do comparador, que exige a mesma largura e permite realinhamento de colunas. O acerto completo exige também ação correta, texto e ressalvas obrigatórias. A métrica não verifica toda a interpretação escrita. Todas as perguntas pedem SQL, portanto só é possível detectar recusas ou esclarecimentos indevidos. Os intervalos de 95% usam 2.000 reamostragens por ID com reposição (semente 210), preservando o par e as três repetições. Descrevem a variação nesta seleção dirigida.

## Preços e reprodução

Na [tabela Standard da OpenAI](https://developers.openai.com/api/docs/pricing), por milhão de tokens em contexto curto, os preços em dólares foram os seguintes.

| Modelo | Entrada comum | Leitura de cache | Gravação 30 min | Gravação 12 h | Saída |
|---|---:|---:|---:|---:|---:|
| Luna | 0,10 | 0,01 | 0,125 | 0,25 | 0,50 |
| Terra | 1,00 | 0,05 | 1,25 | 2,50 | 5,00 |

O custo é uma estimativa pelas chamadas observadas. As parcelas de entrada são mutuamente exclusivas. A saída inclui raciocínio. O valor exclui infraestrutura local e pode variar com o cache. O executor reserva parte do orçamento de US$ 3 antes de cada chamada e interrompe a coleta se faltar margem ou telemetria.

```bash
# Apenas validação local
.venv/bin/python -m eval.terra_luna

# Nova inferência paga. Use um diretório novo e mantenha o arquivo bruto local.
out="eval/results/terra_luna/rodada_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.terra_luna --executar "$out"

# Conferência e resumo locais
.venv/bin/python -m eval.resumo_terra_luna "$out" "$out/resumo"
```
