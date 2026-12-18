# Onde a Decisions API ajuda o chatbot do SIH-RD

**Decisão recomendada.** Testar primeiro a classificação de pedidos de painel. No chat, medir geografia em paralelo ao gerador e manter a decisão atual até validar os casos difíceis. Preservar o contexto completo como padrão. Os experimentos estão isolados em [eval/piloto_decisions.py](../eval/piloto_decisions.py).

## O que medimos

Piloto exploratório com `gpt-6-luna`, perguntas sintéticas em português, uma execução por combinação. As durações são da requisição HTTP até receber a resposta inteira. Excluem interface, DuckDB, reparo e síntese. A ordem entre alternativas foi alternada. Os valores de custo são estimativas em dólares calculadas a partir de `usage`, não uma fatura.

| Tarefa e variante | Acertos | Mediana | P95¹ | US$ do lote |
|---|---:|---:|---:|---:|
| Painel, Chat Completions atual | 12/12 | 1.399 ms | 1.984 ms | 0,000937 |
| Painel, Decisions | 12/12 | 424 ms | 524 ms | 0,000201 |
| Chat, ação extraída do plano atual | 18/18 | 3.259 ms | 7.749 ms | 0,005935 |
| Chat, escolher diretamente entre consultar, esclarecer e limitar | 8/18 | 311 ms | 439 ms | 0,001331 |
| Geografia nas mesmas 18 perguntas, junto de cinco predicados | 18/18 | 310 ms | 519 ms | 0,001627 |
| Geografia isolada, 12 perguntas adicionais | 9/12 | 293 ms | 411 ms | 0,000264 |

¹ Percentil interpolado, descritivo. Com amostras pequenas uma única observação altera muito o P95.

Os dois primeiros testes avaliam apenas o rótulo. A rota atual do painel também redige um motivo. Para substituí-la seria preciso manter o contrato com uma frase local ou usar o roteador atual nos casos duvidosos. No chat, o plano atual também gera SQL quando cabível. Os 18 acertos medem somente a ação inicial. Não há evidência de aumento de acurácia geral.

A decisão ampla acertou as seis limitações, apenas duas das seis consultas e nenhum dos seis esclarecimentos. Por exemplo, tratou “Quantas internações de moradores do RS em 2023?” como dado indisponível. O gerador atual escolheu consultar. A instrução curta de Decisions e a extensa do gerador são diferentes. Comparamos duas estratégias de produto, sem isolar o efeito do endpoint.

Separando a geografia, o segundo lote revelou duas ambiguidades ignoradas (“Que estado teve o maior número…” e “Em qual município o SUS gastou mais…”) e uma comparação de residência e atendimento classificada só como residência. Mudaram tanto as perguntas quanto a composição do lote de decisões. Somando os dois testes de geografia, a classe indefinida recuperou 7 de 9 ambiguidades, sem falso positivo nas 21 restantes. Amostra pequena, sem histórico e com rótulos definidos pelo autor do piloto. O predicado sobre causa de morte ficou sem probabilidade em 15/18 casos no teste por componentes. Uma inspeção adicional confirmou uma resposta `refusal`. Ausência de sinal deve levar ao fluxo atual.

### A seleção de tabelas vale o custo?

Oito perguntas escalares com SQL conferido e executado em modo somente leitura no SIHRD9 local (211.824.495 internações). Para cada pergunta comparei o resultado com uma consulta de referência construída separadamente. A classificação usa sete predicados. Preservamos `internacao` e incluímos os grupos com probabilidade ≥ 0,5 ou sem resposta. O limiar é exploratório. Removemos somente descrições de tabelas. Todas as regras, junções e exemplos permaneceram, inclusive referências a tabelas omitidas. O teste não mede a seleção de um contexto mínimo completo.

| Métrica | Contexto completo | Decisions + contexto reduzido |
|---|---:|---:|
| Totais iguais à referência | 8/8 | 8/8 |
| Entrada do gerador no lote | 102.182 tokens | 83.319 tokens |
| Entrada da classificação | 0 | 8.038 tokens |
| Leitura do cache do gerador | 101.976 tokens | 10.410 tokens |
| Escrita do cache do gerador | 182 tokens | 72.885 tokens |
| Mediana até receber o plano | 3,04 s | 3,19 s |
| Média até receber o plano | 3,25 s | 4,35 s |
| Custo estimado das chamadas | US$ 0,00226 | US$ 0,01125 |

O gerador recebeu 18,5% menos tokens e a entrada total caiu 10,6%. Mesmo assim, o recorte foi mais lento em cinco dos oito pares. A mediana cresceu 5% e o custo ficou em 4,99 vezes o atual. Houve uma chamada lenta no caso de procedimento. O contexto completo já estava aquecido. Os diferentes prefixos do recorte exigiram mais gravações no cache. O resultado não prevê um cenário com caches igualmente aquecidos ou ambos frios.

**Próximo controle.** Comparar perfis estáveis por assunto, com regras globais no início e conteúdo variável no fim. Medir com e sem reutilização, variando a ordem e repetindo os mesmos perfis. Controlar também a alternativa de selecionar localmente, sem pagar por uma segunda chamada. Manter contexto completo em dúvidas, mudança de assunto e reparos.

| Caso em contexto.jsonl | Recorte validado por ano da alta | Total nas duas variantes e na referência |
|---|---|---:|
| 1 | 2017, todas | 11.518.524 |
| 2 | 2016, residência em SC | 469.240 |
| 3 | 2019, uso de UTI | 854.196 |
| 4 | 2022, mulheres com óbito | 282.265 |
| 5 | 2018, hospital em MG | 1.239.891 |
| 6 | 2021, diagnóstico principal B342 segundo o dicionário | 1.165.979 |
| 7 | 2020, AIHs com procedimento 0411010026 | 169.938 |
| 8 | 2015, urgência | 8.961.650 |

As 16 consultas foram revisadas antes de executar. Igualdade de um total nesse banco não demonstra equivalência lógica de SQL, nem avalia a redação final. As perguntas são simples, com padrões já descritos no dicionário.

## Avaliação do chat comum

[Entrada HTTP](../src/api.py#L1296) → [agente](../src/agent.py#L442) → [valores das dimensões](../src/value_linker.py) → [plano estruturado](../src/llm.py#L154) → [DuckDB](../src/db.py) → gráfico e resposta. O contexto é montado no construtor e reutilizado. A etapa “interpretar” no streaming registra o contexto. O modelo recebe a pergunta, dicas e histórico na geração. Esclarecimento e recusa já saem nessa mesma chamada.

Na tabela, “estimado” usa a diferença entre etapas observadas ou um cenário condicional. Valores locais são medianas com cache aquecido no computador deste piloto. Não se devem somar economias sobre a mesma chamada.

| Etapa | O que testar e por quê | Ganho, custo ou risco |
|---|---|---|
| Histórico e continuidade | Em acompanhamentos, classificar manter, trocar ou substituir parte do recorte. Passar pergunta anterior, filtros confirmados e escolha pendente. A aplicação preserva valores exatos. | Hoje está dentro do plano. Chamada serial adicional estimada em 0,3–0,4 s. Medir filtros perdidos e herdados por engano. |
| Geografia | Uma escolha entre residência, hospital, ambas, indefinida e nenhuma. Perguntar somente se a consulta for possível e a perspectiva continuar aberta. | Em seis ambiguidades, o plano atual levou 2,62 s de mediana. Um atalho de ~0,31 s pouparia ~2,3 s por acerto. Nas demais perguntas o custo extra pode anular o ganho. |
| Disponibilidade e cobertura | Separar intenção e validação. O código cruza campo, período, unidade e cobertura. Distinguir intervalo parcial de indisponível. | Teto aproximado de 2,9 s por limitação inequívoca com resposta pronta (3,23 s menos 0,31 s). O desempenho de 8/18 impede ativar a decisão ampla. |
| Busca de valores | Manter a busca local por códigos. Avaliar predicados apenas para desempatar candidatos conflitantes. | 0,003–3,39 ms de mediana em seis perguntas, 30 repetições cada. Uma chamada remota para evitar essa busca pioraria a latência. Medir precisão e cobertura de códigos. |
| Tabelas, regras e exemplos | O [dicionário](../knowledge/sihrd9.yaml) alimenta 22 tabelas, 18 junções, 27 regras e cinco exemplos. Classificar assuntos e expandir as dependências em Python. | Só o corte de descrições foi testado. Mesmos oito totais, +0,15 s de mediana e maior custo. A seleção conjunta ainda não foi medida. |
| Estratégia de SQL | Usar modelos SQL parametrizados somente quando métrica, data, filtros e granularidade forem reconhecidos sem perda. Rejeitar filtros desconhecidos. | Nas seis consultas da primeira amostra o plano custou 5,08 s de mediana. Para o total simples de 2024 o plano levou 2,54 s. Um classificador de 0,31 s pouparia ~2,2 s nesse caso. Comparar primeiro com regra local. |
| Geração livre | Manter o gerador estruturado para SQL, aliases, gráfico, condições e explicações. | Decisions não gera o objeto arbitrário exigido. Adicioná-la sem eliminar trabalho custa uma chamada. |
| Validação estrutural e segurança | Manter validação de leitura, parser, limites, precisão e EXPLAIN. | EXPLAIN levou 0,28 ms no total de 2024. Ganho remoto esperado nulo. Nenhum escore pode liberar SQL bloqueado. |
| Validação semântica | Confrontar a intenção com tabelas, filtros, joins, denominador e unidade. Preferir verificações locais para regras conhecidas. Revisão remota em consultas de risco. | Estimar +0,3 s ou mais por revisão, conforme o tamanho da entrada. Medir erros silenciosos interceptados e consultas corretas bloqueadas. |
| Execução | DuckDB executa a consulta validada. Não delegar contagem nem cálculo ao modelo. | Total de 2024 em ~35 ms, 20 repetições. O custo varia por SQL. Benefício só ao evitar consulta indevida. |
| Reparo | Distinguir erro corrigível, indisponibilidade e falha transitória. Passar histórico e filtros ao reparo, que hoje recebe pergunta, SQL, erro e dicas. | Pode poupar uma ou duas gerações inúteis. Começar pelo tipo de exceção local. O tempo de reparo não foi medido. |
| Gráfico | O plano declara a forma, o código confere as colunas. Usar regras locais para dados incompletos ou unidades incompatíveis. | Nenhuma chamada separada a remover. Medir gráficos inválidos ou descartados. |
| Síntese | Manter o atalho escalar. Estender formatos locais a resultados inequívocos, preservando ressalvas e limites. | O caminho escalar existente leva ~0,001 ms para formatar o exemplo. Novos casos elegíveis economizariam uma síntese inteira, duração ainda não medida. |

**Oportunidade de acurácia verificada no banco.** Entre 620.490 óbitos hospitalares com alta em 2024, nenhum registro tinha `CID_MORTE` diferente de vazio ou `0000`. Em 2014 foram 420.085 códigos preenchidos em 449.241 óbitos. O banco permite contar óbitos em 2024. A causa registrada está indisponível nesse ano. Impedir a substituição silenciosa por diagnóstico principal é uma proteção objetiva, independente da confiança do modelo. A tabela socioeconômica também não tem 2010, 2022, 2023 ou 2025. Para comparar anos, informar cobertura e evitar denominadores de outro período.

## Fluxos complementares

| Onde | Decisão e implementação proposta | Estimativa e métrica |
|---|---|---|
| [Painéis](../src/paineis/rotear.py) | Trocar a classificação entre widget, filtro e análise por `choice`. Manter um motivo local para a interface. Na dúvida seguir a rota existente. Planejamento, SQL do widget e geração de filtros continuam generativos. | Medido −0,97 s na mediana da classificação, −70% de tempo e −79% de custo do roteamento. Acurácia observada igual. Verificar em particular se um gráfico é confundido com filtro global. |
| [Roteamento de temas](../src/roteador.py) | Classificar destino e escopo. Uma rota simples para banco pode dispensar a geração atual. Web e pedidos mistos ainda exigem reescrita de texto e separação das partes. | Se a chamada substituída durar 1,4 s como no painel e Decisions 0,4 s, poupa 1 s em rotas simples e custa 0,4 s nas demais. Empate com ~29% de substituições. Hipótese, sem cronometragem de temas. |
| [Blocos de temas](../src/themes/resposta.py) | Predicados por bloco do índice, com confirmação de período, conceito e filtros por código. Preservar a saída de recusa e o retorno ao banco se faltarem dados. | Pode evitar uma consulta completa quando identifica um bloco que hoje seria perdido. Reaproveitamento já existe. Medir ganho incremental e falsas correspondências. |
| [Busca web](../src/websearch.py) | Manter busca, domínios permitidos e proveniência. Só avaliar relevância se houver ruído demonstrado. | Nenhuma chamada externa eliminada por reordenar trechos. Custo adicional de classificação. |
| [Lupa de conceitos](../src/concepts.py) | Manter expansão de termos e contagem sem duplicar internações. Testar um predicado por grupo CID ou procedimento na classificação. Manter seleção humana e explicação de alertas. | Até uma classificação generativa substituída por lote quando o motivo puder ser produzido localmente. Medir falsos negativos por conceito e impacto no total. |
| [Investigação](../src/investigation/phases.py) | Preservar plano, descrição de definições e relatório. Na reflexão, avaliar os quatro [defeitos do contrato](../src/investigation/contracts.py#L73) no mesmo pedido. Só gerar passos adicionais quando houver lacuna. | Uma geração substituída quando tudo está completo. Nos casos com falhas pode haver uma chamada extra. Medir lacunas ignoradas, consultas adicionais e duração do lote paralelo. |

## Como integrar e avaliar

A [Decisions API](https://developers.openai.com/api/docs/guides/decisions) usa `POST /v1/decisions` com `gpt-6-luna`. O projeto já usa esse identificador em Chat Completions. No ambiente avaliado, `openai==2.48.0` não expõe `client.decisions`. O piloto usa HTTP com `httpx`, já instalado. O ganho de velocidade divulgado pela OpenAI usa a Responses API como referência. O ponto de comparação aqui é Chat Completions.

- `choice` escolhe uma categoria e devolve distribuição e confiança. Para destino ou geografia, incluir opções distintas para ausência de recorte e recorte indefinido.
- `predicate` estima a probabilidade de uma condição. Vários assuntos podem coexistir. Para conjuntos de tabelas, formular condições independentes e resolver dependências localmente.
- `score` calcula uma média ponderada de níveis ordenados. Pode priorizar revisão por risco após calibração. Não equivale à probabilidade de o SQL estar correto.
- Cabem até 400 perguntas independentes na mesma requisição. Todas compartilham a entrada. Uma pergunta não lê a resposta de outra. O código pode combinar os sinais sem novas chamadas.
- A aplicação deve associar respostas por nome. Recusa, sinal ausente, conflito, timeout ou confiança insuficiente devem preservar o fluxo original. Não converter uma recusa do classificador em recusa do chatbot. Nunca enviar linhas individuais de pacientes.

**Exemplo de integração.** Na [função de roteamento de painéis](../src/paineis/rotear.py#L60), substituir experimentalmente apenas a obtenção de `alvo` por este tipo de chamada. O exemplo pressupõe um cliente HTTP autenticado com URL base `https://api.openai.com/v1/`. O [piloto](../eval/piloto_decisions.py) contém as opções completas e o uso de `httpx`.

```python
response = client.post("decisions", json={
    "model": "gpt-6-luna",
    "input": pedido,
    "questions": PAINEL_DM,
})
response.raise_for_status()
answers = {item["name"]: item for item in response.json()["answers"]}
route = answers.get("alvo", {})
if route.get("type") == "choice":
    candidato = route["choice"]
    confianca = route["confidence"]
```

**Ordem de adoção sugerida**

1. Comparar em paralelo sem mudar respostas. Registrar duração, tokens, cache, decisão, confiança, discordância e resultado revisado. Não adicionar o tempo da coleta à resposta. Separar chat, tema, painel e investigação.
2. Liberar primeiro painéis atrás de uma opção desligável, após um conjunto independente com comandos ambíguos. Calibrar o limiar por classe. Errar para análise completa dispara mais consultas do que errar para widget.
3. No chat, medir geografia só em perguntas territoriais potencialmente ambíguas. Não sobrescrever perspectiva confirmada. Usar uma política comum a `ask` e `ask_stream`. O executor da investigação chama `generate_sql` diretamente e exige tratamento próprio. Não mudar apenas a interface.
4. Para o chat, estimar ganho médio como `fração de chamadas evitadas × tempo médio evitado − tempo médio da classificação`, dentro do subconjunto triado. Com 0,344 s de classificação e 2,967 s médios para esclarecer, seria necessário evitar a geração em mais de 11,6% das triagens. Não contar decisões erradas como economia.
5. Medir com perguntas inéditas por família, incluindo seguimentos, anos sem cobertura, ambiguidades e perguntas compostas. Separar acurácia da ação, equivalência do resultado SQL, correção da resposta, cobertura e erros silenciosos. Comparar amostras pareadas, intervalos de confiança, P50/P95 ponta a ponta e custo por resposta correta. Os 272 casos históricos precisam de gabaritos revisados para o SIHRD9.

## Reprodução e evidência

[Classificação pareada](../eval/results/decisions/pares.jsonl) · [Componentes e geografia](../eval/results/decisions/foco.jsonl) · [SQL, sinais e uso de tokens](../eval/results/decisions/contexto.jsonl)

Os arquivos incluem 114 chamadas dos três ensaios, com custo estimado de US$ 0,02381. Outras 20 chamadas de conexão, exploração e repetição elevam a estimativa total para US$ 0,02555. Nenhum histórico privado ou registro individual foi enviado. O gerador recebeu instruções e o dicionário do projeto, com estatísticas agregadas. O ensaio usa o contrato de geração sem histórico, dicas ou tema e limita a saída a 1.600 tokens. As consultas e respostas finais do produto completo não fizeram parte do tempo medido.

Pelos [preços padrão](https://developers.openai.com/api/docs/pricing) e pela [política de cache](https://developers.openai.com/api/docs/guides/prompt-caching), calcular em US$ por milhão de tokens, com entrada curta e gravação padrão de 30 minutos. Entrada comum 0,10, leitura 0,01, gravação 0,125, saída gerativa 0,50 e saída de Decisions sem cobrança. Subtrair leituras e gravações da entrada total antes de aplicar a tarifa comum. A parte `questions` de Decisions fica fora do prefixo reutilizável. A inferência do custo do piloto depende desse cenário de tarifação.

A partir da raiz, sem `--executar` o script só informa os lotes. As três linhas seguintes com a opção fazem chamadas pagas e gravam novos dados em arquivos temporários. O script não roda SQL. Conferir consultas antes de executá-las separadamente em modo somente leitura.

```bash
.venv/bin/python eval/piloto_decisions.py
.venv/bin/python eval/piloto_decisions.py --executar > /tmp/decisions-pares.jsonl
.venv/bin/python eval/piloto_decisions.py --foco --executar > /tmp/decisions-foco.jsonl
.venv/bin/python eval/piloto_decisions.py --contexto --executar > /tmp/decisions-contexto.jsonl
```
