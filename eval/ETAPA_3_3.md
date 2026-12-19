# Etapa 3.3 · Síntese local de contagens

**Manter a otimização restrita às contagens simples.** No conjunto principal, a mediana caiu 6,34% e o custo estimado caiu 3,40%. O fluxo otimizado acertou uma pergunta a menos em 816 turnos. A diferença de acurácia é inconclusiva. A média de tempo subiu 0,37% quando incluímos as duas falhas por limite da API.

[Configuração](results/etapa_33/config.json) · [Rodadas](results/etapa_33/rodadas.csv) · [Por pergunta](results/etapa_33/casos.csv) · [Turnos](results/etapa_33/turnos.csv) · [Etapas](results/etapa_33/etapas.csv) · [Sínteses](results/etapa_33/sintese.csv) · [Pares com custo](results/etapa_33/custo_pareado.csv)

## Mudança no agente

O [agente](../src/agent.py) já formatava escalares e listas curtas com metadados explícitos. Depois desse caminho, um resultado com uma única contagem inteira não negativa e categorias conhecidas pode ser resumido localmente. O código usa os valores do banco e preserva as suposições do plano. Os nomes de coluna identificam as contagens de internações, óbitos e registros de procedimentos. Aliases desconhecidos seguem para o modelo.

- O atalho exige pergunta isolada, até 30 linhas completas, categorias distintas, sem nulos e sem reparos. Gráficos simples de uma série continuam na interface. O chat síncrono e o streaming usam a mesma resposta.
- Séries anuais com mais de cinco pontos mostram primeiro ano, último ano e pico. A cobertura parcial de 2025 recebe aviso. Listas de até dez categorias mostram os pares categoria e contagem. As maiores mostram três destaques, com a tabela disponível na interface. O agente evita o atalho para pedidos reconhecidos de análise, para listas longas com pedidos explícitos de todos os grupos e para múltiplas medidas.
- O seletor usa aliases e termos da pergunta. Ele não verifica toda a semântica da consulta. O resumo local é mais curto e pode omitir eventos intermediários da série, como uma queda seguida de recuperação. A tabela e o gráfico mantêm os dados. Nenhuma chamada adicional de classificação foi introduzida.

## Três rodadas no conjunto principal

A é o agente anterior com o dicionário completo. B tem o novo atalho. Executamos cada pergunta nas duas versões com chamadas independentes e ordem AB/BA alternada. Os custos usam apenas os pares com consumo conhecido em ambos os lados.

| Rodada | Acertos A → B | Mediana em s | p95 em s | Sínteses pelo modelo | USD estimados A → B |
|---|---|---|---|---|---|
| 1 | 266 → 264 | 6,34 → 6,47 | 17,61 → 17,53 | 157 → 129 | 0,17200 → 0,16726 |
| 2 | 267 → 265 | 6,51 → 6,07 | 18,33 → 17,10 | 152 → 130 | 0,17744 → 0,16938 |
| 3 | 264 → 267 | 7,73 → 6,77 | 19,16 → 18,62 | 153 → 129 | 0,17570 → 0,17062 |
| **Total** | **797 → 796** | **6,75 → 6,32** | **18,20 → 18,16** | **462 → 388** | **0,52513 → 0,50725** |

| Métrica | A | B |
|---|---:|---:|
| Acerto automático | 97,67% | 97,55% |
| Ação correta | 816/816 | 814/816 |
| Resultado SQL equivalente | 779/798 | 778/798 |
| Chamadas de modelo | 1.280 | 1.209 |
| Reparos | 2 | 5 |
| Média ponta a ponta | 8,06 s | 8,09 s |
| Custo por mil perguntas com consumo conhecido | US$ 0,6451 | US$ 0,6232 |
| Custo por mil acertos nesses pares | US$ 0,6605 | US$ 0,6373 |

B ganhou 10 pares e perdeu 11. Os [intervalos de 95%](results/etapa_33/intervalos.csv), calculados com 2.000 reamostragens por pergunta mantendo as três repetições, vão de −1,35 a +1,10 ponto percentual na acurácia, de −0,89 a −0,02 s na mediana e de −1,49 a +0,83 s no p95. O [intervalo do custo](results/etapa_33/intervalos_pareados.csv) foi de −US$ 0,0345 a −US$ 0,0102 por mil perguntas.

**Falhas de serviço.** Na primeira e segunda rodadas, B recebeu `RateLimitError` durante a síntese generativa de `proc_partos_cesarea_vs_normal`. Sem resposta, o avaliador não recupera o resultado SQL e penaliza o turno inteiro. Os dois erros permanecem no tempo e na nota oficial. Nos 814 pares com consumo conhecido, A acertou 795 e B acertou 796. A mediana foi de 6,72 para 6,31 s. Não atribuímos preço zero às chamadas sem medição.

## O que o atalho explica

Em 70 turnos de 26 perguntas distintas, A chamou o modelo e B usou o novo formatador. Nesse subconjunto, a mediana passou de 8,42 para 5,52 s e o custo de US$ 0,04543 para US$ 0,03047. É um recorte selecionado pela saída de B. A redução líquida de 74 sínteses inclui ainda seis trocas em favor do caminho direto anterior e duas na direção oposta. A geração do SQL pode variar entre chamadas, embora os prompts e parâmetros sejam iguais.

Conferimos as 418 associações entre rótulos e contagens destacadas nesses 70 resumos com as respectivas linhas do DuckDB, incluindo posições inicial, final e máxima das séries. A pontuação automática verifica a ação, a equivalência dos resultados, a presença de texto e as ressalvas previstas. Não cobre toda a qualidade da redação. O conjunto principal inclui um exemplo literal do prompt.

A única perda automática entre os 70 foi `cid_top10_diagnosticos` na rodada 2. O SQL trouxe o CID separado e também no início da descrição. As dez contagens e descrições coincidem após retirar o prefixo, mas o gabarito exige a descrição isolada. Mantivemos a perda.

## Controles

As três rodadas dos 54 casos anteriores e dos 12 novos somaram 198 turnos por variante, todos corretos nos critérios automáticos.

| Perguntas | Acertos por variante | Mediana em s A → B | Custo em US$ A → B | Novo atalho em B |
|---|---:|---|---|---:|
| [12 iniciais](results/controle_33_12/rodadas.csv) | 36/36 | 3,49 → 3,32 | 0,01115 → 0,01086 | 0 |
| [24 da 2.4](results/controle_33_24/rodadas.csv) | 72/72 | 4,56 → 4,52 | 0,02848 → 0,02848 | 1 |
| [18 da 3.2](results/controle_33_32/rodadas.csv) | 54/54 | 4,77 → 4,54 | 0,01979 → 0,01983 | 0 |
| [12 da 3.3](results/controle_33/rodadas.csv) | 36/36 | 6,25 → 4,92 | 0,01977 → 0,01560 | 21 |

O [controle da 3.3](controle_33.yaml) foi criado com as variantes congeladas. Conferimos a ausência de repetições literais normalizadas e validamos os [11 gabaritos SQL](results/controle_33/gold.json) por uma segunda consulta antes de chamar o modelo. O último caso pede esclarecimento geográfico. O lote concentra contagens e serve para verificar o comportamento do atalho. A economia de 21,11% nesse recorte não representa a carga geral.

No [detalhamento do controle](results/controle_33/sintese.csv), a síntese pelo modelo caiu de 33 para 12 chamadas. Interpretação, duas medidas, valores financeiros e a série que pede cada um dos 12 meses continuaram no modelo em todas as rodadas. As demais sete perguntas usaram o novo atalho nas três repetições. O [intervalo da mediana](results/controle_33/intervalos.csv) ainda inclui zero.

## Validação e reprodução

- 2.028 turnos e 2.963 chamadas registradas em cinco conjuntos. Consumo conhecido estimado de US$ 1,18935 pela [tarifa do projeto](../src/telemetry.py), com duas chamadas sem medição. Inclui os eventos conhecidos dos pares excluídos da comparação de custo.
- Foram verificados 523 pares de rótulo e contagem nos 92 resumos locais, comparando os valores formatados com as linhas de cada resposta. Depois da avaliação, o formatador passou a suprimir o prefixo duplicado quando a descrição já começa por esse código. Na reprodução local com os dados salvos, só mudaram os rótulos de `cid_top10_diagnosticos` na rodada 2 e `gt_gt068` na rodada 3. As métricas são da execução anterior a esse ajuste visual. Não repetimos as chamadas pagas para o ajuste.
- 70 testes locais passaram, incluindo os [testes da síntese](testa_resposta_contagens.py). Ruff E9/F, verificação de dependências e `git diff --check` passaram. O TestClient do Starlette continua emitindo o aviso de depreciação.
- O [executor existente](paired.py) usou oito trabalhadores, o SIHRD9 com 211.824.495 internações, DuckDB 1.5.5, GPT-6 Luna para gerar e responder e o dicionário completo nas duas variantes. A cópia A foi conferida pelo [manifesto da 3.2](results/etapa_32/config.json). Só `src/agent.py` mudou entre os agentes. Os JSONs das rodadas, relatórios 9 e 11 e cópias do código ficam locais e ignorados pelo Git.
- Os arquivos `rodadas.csv`, `turnos.csv`, `etapas.csv` e `intervalos.csv` são do [resumidor existente](summarize_pairs.py). O custo total fica vazio quando falta consumo. Em `sintese.csv`, as colunas identificam os eventos `sintese` em A e B, `sintese_local` em B, a quantidade de itens conferidos e a disponibilidade de custo em ambos os lados. Em `custo_pareado.csv`, a linha `local` seleciona os pares em que B usou o novo caminho. O arquivo `intervalos_pareados.csv` considera apenas os 814 pares com custo completo.

O código publicado preserva o contexto completo e inclui a correção de apresentação. Os hashes da execução são históricos. Para consultar os resultados em uma cópia nova do projeto, use os CSVs acima. O [resumidor](summarize_pairs.py) exige o código medido, os relatórios locais 9 e 11 e os JSONs das rodadas.

Para uma nova avaliação paga contra a cópia local da referência, use uma pasta nova. Para rodar um controle, inclua `--controle eval/controle_33.yaml` e troque a pasta de saída.

```bash
.venv/bin/python -m eval.paired \
  --baseline eval/results/etapa_33/snapshot_32 \
  --baseline-config eval/results/etapa_32/config.json \
  --output eval/results/repeticao_33
```
