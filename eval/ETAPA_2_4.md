# Etapa 2.4 · Filtros e controle independente

**Recomendo manter a 2.3 como referência.** A 2.4 corrigiu a interrupção do comparador e detectou a omissão de um indicador em SQL histórico. No teste pareado, a mediana subiu 22,1% e o p95 subiu 42,2%. O ganho de acurácia foi pequeno e incerto.

## O que foi testado

- O [comparador](scoring.py) trata listas e estruturas aninhadas, preservando tipos, ordem interna e repetições. O teste inclui colunas extras. A nota original se manteve no relatório 9 e nos 4.896 turnos salvos das três comparações anteriores. As duas respostas perdidas na interrupção da 2.3 não foram recuperadas.
- O [agente](../src/agent.py) identifica pedidos explícitos de óbitos e de passagem por UTI. A [validação](../src/db.py) usa o parser do DuckDB para procurar referências a `MORTE` e `MARCA_UTI` antes da execução. Se faltar uma delas, usa o reparo já existente. O nome em um comentário, literal ou alias de saída é insuficiente. A presença da coluna por si só não garante o filtro, denominador ou agrupamento correto.
- Ajustei as instruções de geração para distinguir valores informados de positivos, contagens anuais de acumulados e volumes de médias anuais. A redação deve conferir as suposições com o SQL. Não há uma segunda chamada de verificação, dependência adicional ou decision model.

No teste retrospectivo, a verificação detectou uma omissão em 4.896 turnos e não bloqueou nenhum acerto. A consulta contava todas as internações e dizia que contou óbitos (−5,11% em vez de +46,24%). Nas novas rodadas, **ambas as versões acertaram as três tentativas** dessa pergunta, com o indicador no SQL e 46,24% no texto. Nenhum dos quatro reparos da 2.4 no conjunto principal foi disparado pela nova verificação. O [teste local](testa_execucao.py) força a falha e confere que só o SQL reparado chega à execução.

## 272 perguntas de desenvolvimento

A é a 2.3 reexecutada, conferida pelo [manifesto anterior](results/etapa_23/config.json). B é a [2.4](results/etapa_24/config.json). Cada seta compara A → B. Os custos usam apenas os pares com consumo informado dos dois lados. Os demais indicadores mantêm todas as tentativas.

| Rodada | Acertos | Mediana | p95 | Estimativa em USD | Pares com custo |
|---|---:|---:|---:|---:|---:|
| 1 | 267 → 269 | 6,99 → 11,42 s | 16,89 → 36,55 s | 0,17065 → 0,19962 | 271 |
| 2 | 264 → 266 | 6,63 → 7,09 s | 19,14 → 20,16 s | 0,17740 → 0,17551 | 272 |
| 3 | 267 → 266 | 6,88 → 7,55 s | 15,93 → 19,42 s | 0,17299 → 0,17542 | 271 |
| **Total** | **798 → 801 de 816** | **6,88 → 8,40 s** | **17,31 → 24,61 s** | **0,52104 → 0,55056** | **814** |

[Rodadas](results/etapa_24/rodadas.csv) · [Perguntas](results/etapa_24/casos.csv) · [Turnos](results/etapa_24/turnos.csv) · [Intervalos](results/etapa_24/intervalos.csv)

- **Acerto automático** de 97,79% para 98,16%, diferença de +0,37 p.p. (intervalo de 95% de −0,74 a +1,59 p.p.). Houve 791 acertos em comum, dez recuperações, sete perdas e oito falhas em comum. As três repetições passaram em 260 → 264 perguntas.
- **Resultado SQL equivalente** em 780 → 783 dos 798 pedidos de consulta. As 18 recusas passaram nas duas versões. A revisão auxiliar da [2.1](revisao_21.yaml) leva a 802 → 807 acertos, sem mudar a nota oficial.
- **Tempo até resposta completa** com aumento de 1,52 s na mediana (intervalo de +1,20 a +2,17 s) e 7,30 s no p95 (+5,51 a +13,23 s). A 2.4 foi mais rápida em 322 dos 816 pares. A mediana aumentou tanto em AB quanto em BA.
- **Custo pareado** de US$ 0,6401 para US$ 0,6764 por mil perguntas (+5,67%). O [intervalo da diferença](results/etapa_24/intervalos_completos.csv) vai de +US$ 0,0200 a +US$ 0,0542 por mil. Nos 814 pares, houve 1.274 → 1.278 chamadas, 10.976.043 → 11.060.520 tokens de entrada e 729.620 → 732.268 de saída.

### Incidentes e interpretação

Nas rodadas 1 e 3, a síntese de A para `proc_partos_cesarea_vs_normal` recebeu `RateLimitError` após o banco retornar. A telemetria registra a execução, mas o avaliador ficou sem as linhas e sem o consumo da síntese. São dois erros de ponta a ponta. Os campos de custo incompleto ficam em branco. A soma conhecida de A foi US$ 0,52243 e o total de B foi US$ 0,55180.

Nos [814 pares completos](results/etapa_24/sensibilidade.csv) houve **798 → 799 acertos**. Repeti os [dois pares afetados](results/etapa_24/retentativas.csv) à parte e na ordem original. Todos passaram. Substituindo apenas esses pares, o saldo seria 800 → 801 de 816, com custo de US$ 0,52217 → 0,55178. Na segunda rodada, uma consulta de A atingiu o limite do DuckDB, houve reparo e outros turnos esperaram na fila. Os tempos originais permanecem incluídos.

Na [medição por etapa](results/etapa_24/etapas.csv), a mediana de validação foi de 2,99 → 3,18 ms. A geração passou de 4,78 → 5,18 s e a síntese de 2,80 → 4,14 s quando usada. Na primeira rodada, a leitura do cache na geração cobriu 99,98% da entrada de A e 93,24% de B. Nas duas seguintes juntas, as medianas de geração foram 4,83 → 4,50 s e as do turno completo, 6,86 → 7,34 s. O [consumo](results/etapa_24/consumo.csv) variou com a rodada. Este teste do conjunto de mudanças não isola o efeito das instruções do efeito do provedor.

### Divergências que importam

- Em `gt_gt124`, B apresentou 1.440.272 internações em 2009, o acumulado de dois anos. O total anual era 728.436. A média móvel estava correta. Em `gt_gt152`, B acertou as três tentativas da mediana com valores informados.
- Em `gt_gt111`, B respondeu corretamente “1.052 hospitais”, mas devolveu 1.052 linhas de contagens por hospital. A pergunta exigia uma linha. Em `gt_gt213` houve divergência entre “Eletivo” e “eletiva”.
- Em `gt_gt028`, o gabarito oficial ordena após arredondar, empatando dois municípios em 7,99%. A revisão ordena pela taxa integral. Mantive os dois critérios separados.

## Controle novo, separado da nota principal

As [24 perguntas](controle_24.yaml) foram escritas com o agente já congelado. Conferi os enunciados normalizados contra as 272 perguntas, as 12 do controle anterior, os cinco exemplos e as 24 entradas da auditoria. Não houve repetição literal. Há conceitos em comum e combinações novas, como moradores do DF atendidos em Goiás e internações com cobrança positiva de UTI sem marca de uso.

Validei os [18 gabaritos SQL](results/controle_24/gold.json) com uma segunda formulação de cada consulta antes de chamar o agente. Uma soma de ponto flutuante mudava a média de serviços profissionais na 12ª casa decimal. Fixei o resultado final em centavos como pedido, conferi as 18 equivalências de novo e congelei os [hashes](results/controle_24/config.json). As outras seis perguntas exigem quatro recusas e dois esclarecimentos de geografia.

| Rodada | Acertos A → B | Mediana | p95 | Estimativa em USD |
|---|---:|---:|---:|---:|
| 1 | 24 → 24 | 5,87 → 3,80 s | 9,05 → 9,33 s | 0,01099 → 0,01036 |
| 2 | 24 → 24 | 3,64 → 4,18 s | 7,48 → 7,80 s | 0,00921 → 0,00940 |
| 3 | 24 → 24 | 5,21 → 4,20 s | 8,32 → 8,83 s | 0,00902 → 0,00951 |
| **Total** | **72 → 72 de 72** | **5,10 → 4,12 s** | **8,48 → 9,26 s** | **0,02921 → 0,02927** |

[Rodadas](results/controle_24/rodadas.csv) · [Perguntas](results/controle_24/casos.csv) · [Turnos](results/controle_24/turnos.csv) · [Etapas](results/controle_24/etapas.csv) · [Intervalos](results/controle_24/intervalos.csv)

Ambos acertaram os 54 resultados SQL, as 12 recusas e os seis esclarecimentos. Conferi a presença dos números esperados nos 108 textos com consulta, considerando separadores e zeros decimais opcionais. Revisei os sinais de +5,60% para óbitos cirúrgicos e −22,80% para o volume de I21. No caso com resultado zero, os seis SQLs exigiram o CID preenchido e o indicador de óbito falso. Essa conferência complementar não altera a nota, nem garante que toda frase ou associação esteja correta.

A mediana caiu 0,98 s (intervalo de −1,46 a −0,37 s). Os intervalos de p95 e custo incluem zero. São 24 perguntas distintas, com acerto máximo nas duas versões. Este controle não permite concluir que a qualidade melhorou ou que os agentes se equivalem em perguntas futuras. Em novas etapas, trate-o como regressão já observada.

## Como comparar e repetir

Usei `gpt-6-luna` para SQL e resposta, DuckDB 1.5.5 e a mesma conexão de leitura sobre 211.824.495 internações. Foram oito pares simultâneos, com execução sequencial dentro do par, metade AB e metade BA, invertendo a ordem por rodada. O agente recebeu a pergunta sem o gabarito e sem histórico. O conjunto principal inclui um exemplo literal do prompt. Os gabaritos e a ordem da execução 9 foram preservados.

A nota combina ação, resultado exigido, presença de resposta e ressalvas previstas. O tempo de `ask` inclui fila, banco, reparos e redação. As [tarifas fixas](../src/telemetry.py) permitem comparar consumo reportado, sem estimar uso ausente, máquina local ou fatura. Os intervalos usam 2.000 reamostragens por pergunta, mantendo cada par e suas repetições juntos. Não capturam toda a variação entre sessões. A [2.3 histórica](ETAPA_2_3.md) teve 798/816 e mediana de 7,24 s. O comparativo deste relatório usa a reexecução contemporânea.

O código medido foi salvo no commit `453ac65`. A separação posterior das rotas HTTP mudou os hashes dos arquivos. Use esse commit para reprocessar a medição histórica com os arquivos locais. Os CSVs permitem consultar as medições. Para recalculá-las, use as respostas brutas e a cópia da 2.3 preservadas localmente. O executor retoma checkpoints. Uma pasta nova gera chamadas pagas.

```bash
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py'
.venv/bin/python -m eval.summarize_pairs eval/results/etapa_24
.venv/bin/python -m eval.summarize_pairs eval/results/controle_24

# Repetição com chamadas pagas
.venv/bin/python -m eval.paired \
  --baseline eval/results/etapa_24/snapshot_23 \
  --baseline-config eval/results/etapa_23/config.json \
  --output eval/results/repeticao_24
.venv/bin/python -m eval.paired \
  --baseline eval/results/etapa_24/snapshot_23 \
  --baseline-config eval/results/etapa_23/config.json \
  --controle eval/controle_24.yaml --output eval/results/repeticao_controle_24
```

## Verificações complementares da 2.4

- 50 testes locais, Ruff (F e E9), `pip check` e `git diff --check` passaram. O TestClient do Starlette emitiu um aviso de depreciação.
- [Controle anterior](results/eval_015/resumo.md) com 12/12 e zero alterações na reavaliação offline. Continuidade com 3/3 e gráficos pela API local com 7/7.
- [Streaming](results/etapa_24/stream.jsonl) com 24/24 ações e conclusões e 19/19 resultados. Mediana de 3,27 s até o primeiro texto, em série e sem HTTP. A resposta de precisão trouxe 4,30% e a de 2025 indicou cobertura incompleta.
- Conferi os hashes das duas versões, as ordens AB/BA, as notas e o consumo por turno, etapa e rodada. As verificações complementares e as repetições dos incidentes ficaram fora do custo pareado.

**Próximo teste recomendado.** Manter a correção do comparador para as duas versões. Isolar a verificação de indicadores com as instruções originais da 2.3. Assim é possível medir o custo da proteção sem misturar mudanças na geração e na síntese. Deixei a 2.4 medida na branch, sem implantação.
