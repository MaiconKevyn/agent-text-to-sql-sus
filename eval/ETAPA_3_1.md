# Etapa 3.1 · Roteamento dos painéis

**Decisions é o padrão para pedidos em linguagem natural nos painéis**, com retorno ao roteador anterior. No controle, o tempo mediano para decidir a ação caiu 1,04 s e o custo estimado caiu 64%. Os dois fluxos acertaram todas as rotas. Decisions sozinho errou três pedidos distintos nas três rodadas.

## Escopo

O [roteador](../src/paineis/rotear.py) recebe o texto digitado na caixa do painel e devolve uma ação e um motivo curto. A versão A é o gerador estruturado de `f166a49`, com a mesma instrução, esquema e lógica de classificação. B usa a [Decisions API](https://developers.openai.com/api/docs/guides/decisions) com uma escolha entre `widget`, `filtro` e `analise`. Quando aceita a escolha, B usa uma frase fixa por categoria no campo `reason`. Perde-se a justificativa personalizada.

Se a confiança ficar abaixo de 0,65, houver recusa, resposta inválida ou falha da API, B envia o pedido original a A. A chamada de Decisions tem timeout de 2 s e não repete a tentativa. Se o próprio gerador falhar, vale o padrão anterior de retornar `widget`. A confiança é um sinal para decidir quando recorrer a A. Não mede a correção de SQL ou o sucesso de um painel.

Sem configuração ou com `DASHBOARD_DECISIONS=1`, o roteador usa B. Para usar A diretamente, defina `DASHBOARD_DECISIONS=0` no `.env` e reinicie a API. A mudança está restrita aos [pedidos em linguagem natural por POST e streaming](../src/paineis/routes.py). O botão explícito de análise, o menu manual, a geração de SQL e o chat continuam no fluxo anterior.

## Controle reservado

[90 pedidos e gabaritos](painel_31.csv) · [Configuração e hashes](results/etapa_31/config.json) · [Rodadas](results/etapa_31/rodadas.csv) · [Turnos individuais](results/etapa_31/turnos.csv) · [Intervalos](results/etapa_31/intervalos.csv)

Cada seta compara A → B. Os custos incluem as chamadas adicionais de B. O tempo vai da entrada no roteador à devolução da ação e do motivo. A criação, execução e renderização do painel ficam fora dessa medição.

| Rodada | Acertos | Mediana | p95 | USD estimado | Retornos a A |
|---|---:|---:|---:|---:|---:|
| 1 | 60 → 60 | 1,336 → 0,269 s | 1,903 → 1,791 s | 0,00524 → 0,00186 | 9 |
| 2 | 60 → 60 | 1,280 → 0,267 s | 1,566 → 1,729 s | 0,00512 → 0,00185 | 9 |
| 3 | 60 → 60 | 1,322 → 0,274 s | 2,291 → 1,732 s | 0,00516 → 0,00187 | 9 |
| **Total** | **180 → 180** | **1,314 → 0,269 s** | **1,845 → 1,772 s** | **0,01552 → 0,00559** | **27** |

- Mediana −79,5%. B foi mais rápido em 159 dos 180 pares. O tempo médio passou de 1,383 para 0,496 s. Em AB, a mediana passou de 1,318 para 0,265 s. Em BA, de 1,307 para 0,273 s.
- O p95 caiu 4,0% no agregado e subiu na segunda rodada. O intervalo de 95% da diferença ficou entre −1,084 e +0,120 s. Não há ganho demonstrado nesse percentil. Nos 27 casos com retorno a A, a mediana passou de 1,431 para 1,707 s.
- Foram 180 → 207 chamadas, 91.728 → 44.847 tokens de entrada e 12.689 → 2.207 de saída. Não houve leitura ou escrita de cache reportada. Projeção por mil roteamentos de US$ 0,0862 → US$ 0,0310. Tarifa padrão de [GPT-6 Luna](https://developers.openai.com/api/docs/pricing) aplicada ao uso reportado, com saída gratuita em Decisions. O valor é uma estimativa, não uma fatura.
- Os intervalos reamostram 2.000 vezes os 60 IDs, mantendo os dois lados e as três repetições juntos. A redução da mediana ficou entre 1,009 e 1,069 s e a economia estimada entre US$ 0,0478 e US$ 0,0620 por mil roteamentos. O acerto máximo em ambas as versões não comprova equivalência em pedidos futuros.

### Por que manter o retorno ao roteador anterior

| Pedido | Esperado | Escolha bruta nas três rodadas | Confiança |
|---|---|---|---:|
| T14 · usar apenas o hospital escolhido pelo CNES na série e no ranking | filtro | widget | 0,27 |
| T32 · desconsiderar fins de semana em todos os indicadores | filtro | widget | 0,33 |
| T54 · explorar a alta de pacientes crônicos com várias métricas | análise | widget | 0,42 |

B resolveu diretamente 153/180 pedidos. Nos outros 27, A corrigiu os nove erros acima e confirmou 18 escolhas válidas. Houve seis retornos entre os 60 widgets, nove nos filtros e doze nas análises.

## Calibração e desenho do teste

Escrevi 30 pedidos sintéticos por categoria, incluindo pares com temas parecidos e intenções diferentes. Conferi a ausência de repetição literal normalizada contra 367 enunciados do piloto de painel e chat, exemplos, conjuntos anteriores e auditoria. Algumas perguntas pedem dados indisponíveis. O gabarito avalia a intenção, independentemente da disponibilidade dos dados.

Reservei dez pedidos de cada classe para calibração e vinte para controle. Nos 30 de calibração, uma [instrução mais longa](results/etapa_31/calibracao.jsonl) que orientava a preferir widget na dúvida acertou 28. A [instrução curta do piloto](results/etapa_31/calibracao_piloto.jsonl) acertou 29. Escolhi a curta e fixei o limiar de 0,65 antes de consultar o controle. Com esse corte, 26 escolhas válidas seriam aceitas diretamente e quatro iriam a A, incluindo o erro C20. A calibração é pequena e não estabelece um limiar ótimo.

Nas três avaliações usei os 90 pedidos com quatro pares em paralelo. Dentro do par, as chamadas foram sequenciais e independentes, inclusive quando B precisou consultar o gerador. Foram 45 AB e 45 BA por rodada, invertendo a ordem por pedido na rodada seguinte. As 60 chamadas exploratórias de calibração e os testes de conexão ficaram fora da comparação.

| Conjunto | Acertos A → B | Mediana | p95 | USD estimado |
|---|---:|---:|---:|---:|
| Calibração repetida | 87 → 90 de 90 | 1,274 → 0,272 s | 1,879 → 1,663 s | 0,00777 → 0,00256 |
| Controle reservado | 180 → 180 de 180 | 1,314 → 0,269 s | 1,845 → 1,772 s | 0,01552 → 0,00559 |
| Todos | 267 → 270 de 270 | 1,306 → 0,270 s | 1,867 → 1,751 s | 0,02329 → 0,00815 |

A diferença de três acertos vem de C17 e C18, usados na calibração. O controle é a referência para decidir adoção. A distribuição uniforme das classes pode divergir do uso real.

## Verificação e reprodução

O teste local cobre falhas e chamadas por POST e SSE. Reproduzi as 540 classificações salvas nos dois caminhos HTTP com os geradores de widgets, filtros e análises simulados. As 1.080 verificações preservaram ação e motivo e despacharam um único gerador por pedido. Isso verifica o contrato da interface, sem executar consultas ou alterar painéis reais.

```bash
# Sem chamadas pagas
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py'
.venv/bin/python -m eval.painel_31

# Novas chamadas pagas, em pasta separada
.venv/bin/python -m eval.painel_31 --executar --output eval/results/repeticao_31
```

O [avaliador](painel_31.py) usa as [respostas e telemetria](results/etapa_31/pares.jsonl) para recalcular os CSVs sem acesso à API. Não envia ao modelo o ID, grupo ou ação esperada.
