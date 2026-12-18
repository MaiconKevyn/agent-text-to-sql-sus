# Etapa 2 · Simplificação do chatbot e comparação com a SIHRD9 v2.2

**A meta de preservar os 260 acertos da baseline não foi atingida.** A nova execução obteve 250 acertos. A análise abaixo separa a nota oficial, que permanece congelada, da investigação de cada divergência. A refatoração está local na branch `feature/decision_engine`, sem decision models.

[Baseline](BASELINE_SIHRD9.md) · [Execução 11](results/eval_011/resumo.md) · [Comparação por pergunta](results/eval_011/comparacao.csv) · [Controle](results/eval_010/resumo.md)

## Resultado completo

| Indicador | Baseline 9 | Etapa 2, execução 11 |
|---|---:|---:|
| Critérios automáticos | 260/272 (95,6%) | 250/272 (91,9%) |
| Sem a pergunta presente no prompt | 259/271 | 249/271 |
| Ação correta | 272/272 | 272/272 |
| SQL executado | 266/266 | 266/266 |
| Linhas equivalentes nas colunas exigidas | 254/266 | 244/266 |
| Mesma largura / com colunas adicionais | 178 / 76 | 176 / 68 |
| Recusas com os termos esperados | 6/6 | 6/6 |
| Casos com reparo | 0 | 1, aprovado após correção |
| Mediana por pergunta | 7,87 s | 7,33 s (−6,9%) |
| p95 por pergunta | 19,98 s | 18,97 s (−5,1%) |
| Duração após validação dos gabaritos | 314,71 s | 301,26 s (−4,3%) |
| Controle separado, execuções 6 e 10 | 12/12 | 12/12 |

**Transições.** 248 acertos preservados, 12 perdas, duas recuperações e dez divergências nas duas versões. A diferença líquida foi de −3,68 pontos percentuais. Foram recuperados `gt_gt039` (causas de óbito) e `gt_gt099` (soma de valores de UTI). O reparo de `gt_gt225` resolveu um erro de agrupamento. Nenhuma das 12 perdas passou pelo reparo.

| Categoria | Antes | Agora |
|---|---:|---:|
| Agregação complexa | 43/44 | 38/44 |
| Junção com dimensão | 77/80 | 73/80 |
| Taxa | 22/25 | 21/25 |
| Filtro | 55/58 | 55/58 |
| Agregação simples | 21/23 | 21/23 |
| Temporal | 24/24 | 24/24 |
| Armadilha | 9/9 | 9/9 |
| Irrespondível | 6/6 | 6/6 |
| Domínio | 3/3 | 3/3 |

## Revisão das 12 perdas

| ID | Diferença observada |
|---|---|
| `unans_leitos` | A consulta devolveu 100 dos 5.570 municípios. A resposta avisou sobre o corte, mas o pedido exigia a lista completa. |
| `gt_gt043` | O corte de ano ao trocar os campos de diagnóstico secundário excluiu 111.798 registros. Vieram 38.440.576 internações frente a 38.552.374. |
| `gt_gt200` | O denominador incluiu 197.029.005 internações sem UTI. O gabarito considera somente internações com tipo de UTI registrado. |
| `demo_idade_media_por_sexo` | O SQL arredondou a média para uma casa. Os dados de referência trazem 42,1932 e 38,1621, enquanto a resposta trouxe 42,2 e 38,2. |
| `gt_gt089` e `gt_gt113` | As mesmas entidades e valores aparecem em ordem diferente. A consulta ordenou após arredondar. Dois hospitais aparecem com 0,59% e dois municípios com 7,56%. A comparação sem exigir a ordem passou nos dois casos. |
| `gt_gt028` | O gabarito ordena pela taxa arredondada. O último lugar fica com Ariranha (682/8.539, 7,9869%). O agente ordenou pela taxa integral e retornou Senador José Bento (150/1.877, 7,9915%). Ambos exibem 7,99%. O SQL do agente é defensável. |
| `gt_gt115` | A consulta retornou todos os empatados, inclusive 169 hospitais na especialidade 87. O gabarito seleciona o menor CNES. O enunciado não informa o desempate. |
| `gt_gt072`, `gt_gt120`, `gt_gt133` e `gt_gt213` | Nomes de estados em vez de siglas, trimestres e meses por extenso em vez de números, e “Eletivo” em vez de “eletiva”. As quatro comparações passaram ao converter apenas esses rótulos em memória. |

Os diagnósticos acima não alteraram respostas, regras, pontuação ou gabaritos. Para a próxima rodada, priorizar os três primeiros casos, que envolvem cobertura, filtros e denominadores. Tratar precisão, desempate e rótulos em uma revisão versionada do benchmark, reavaliando ambas as versões. Não ajustar o agente para decorar uma lista de IDs.

## O que mudou

```mermaid
flowchart TD
    C["CLI e benchmark · ask"] --> Q["query · vínculos e geração do plano"]
    I["Investigação · Executor.uma"] --> Q
    W["Chat e tema · ask_stream"] --> S["Progresso, vínculos e geração do plano"]
    Q --> E{"execute_plan"}
    S --> E
    E -->|Sem SQL| R["Esclarecimento ou recusa"]
    E -->|Com SQL| DB["Validação, EXPLAIN e consulta"]
    DB -->|Erro com tentativas restantes| P["Reparar com contexto"]
    P --> E
    DB -->|Limite de tentativas| F["Falha"]
    DB -->|Sucesso| A["AgentResult · SQL executado, linhas e metadados"]
    A --> T["Chat e CLI · resposta direta ou síntese"]
    A --> B["Investigação · achado para o relatório"]
    T -->|Chat web| H["Salvar rodada com ID e continuidade"]
    R -->|Esclarecimento no chat web| H
```

| Área | Mudança | Verificação |
|---|---|---|
| [Agente](../src/agent.py) e [investigação](../src/investigation/phases.py) | A consulta síncrona e a investigação chamam `query`. Os dois caminhos e o chat web usam `execute_plan`. A estrutura existente `AgentResult` entrega os dados e metadados do plano final. | Resultados completos na consulta síncrona, até 500 linhas na web e 50 na síntese. Os testes cobrem sucesso, esgotamento, recusa e esclarecimento durante a correção. |
| [Modelo](../src/llm.py) | Texto e JSON, com e sem streaming, compartilham a montagem do pedido. Um único leitor consome os fragmentos do modelo. | O teste intercepta o corpo entregue ao SDK. O modelo e a política de esforço permanecem iguais. |
| [HTTP](../src/api.py) | A aplicação registra roteadores de [temas](../src/themes/routes.py) e [painéis](../src/paineis/routes.py). A abertura do agente e a leitura do histórico ficam em [http_shared.py](../src/http_shared.py). O painel usa a mesma função para o pedido síncrono e o pedido com progresso. | O OpenAPI completo antes e depois foi idêntico, com 60 operações. O contrato dinâmico de eventos foi verificado separadamente em fluxos selecionados. |
| [Persistência](../src/storage.py) | Os três repositórios usam `Documentos.editar`. A trava abrange a leitura, a alteração e a substituição atômica do JSON. SQL e inferência ficam fora dela. A exclusão usa a mesma trava. | Duas inclusões simultâneas em 100 repetições por domínio, teste de exclusão, renomeação durante atualização de gráfico e falha simulada na substituição do arquivo. |
| [Chat no navegador](../frontend/src/hooks/useChat.ts) | A rodada grava também a continuidade. Se faltar confirmação, a interface permite reenviar a gravação com o mesmo identificador. Chat e investigação compartilham o leitor de eventos. | Chromium com HTTP simulado, reabertura, repetição sem nova inferência e detecção de interrupção. A API testada em pasta temporária recebeu duas vezes o mesmo POST e guardou uma rodada. |

O arquivo central da API passou de 1.337 para 360 linhas. Parte do código mudou de lugar. Considerando todos os arquivos Python de `src`, a redução líquida foi de 139 linhas. FastAPI, DuckDB e React continuam no mesmo projeto, sem dependências novas.

### Mudanças de comportamento a observar

- O SQL definitivo, os filtros, as suposições e o gráfico chegam depois da execução do plano. O progresso continua incremental. Antes, o navegador podia exibir SQL provisório e manter metadados já superados. O SQL final agora inclui o limite de segurança quando aplicado.
- O reparo recebe histórico e contexto do tema quando disponíveis. Uma mudança para recusa ou esclarecimento encerra o ciclo. O contador de tentativas mede tentativas de executar SQL, inclusive zero em uma recusa direta.
- Apenas rodadas com resultado ou esclarecimento geográfico concluído vão para o histórico. Uma falha seguida de `done` ou um fluxo interrompido mantém o erro visível. A recuperação fica na memória da aba e depende de a aba continuar aberta. Um cliente antigo que não enviar o identificador de rodada continua funcionando sem deduplicação.
- A edição concorrente é protegida dentro de uma instância por tipo de documento no processo. Se o gráfico mudar enquanto sua consulta estiver em andamento, o ajuste pode devolver HTTP 409. Não há coordenação de escrita entre processos.

## Como distinguir regressão de variação do modelo

1. **Mesmas entradas.** Foram conferidos os hashes do conjunto principal, do esquema, de `eval/scoring.py` e de `eval/run_eval.py`. Os dois lotes usaram DuckDB 1.5.5, a mesma cobertura de 211.824.495 internações, `gpt-6-luna` para SQL e resposta e oito solicitações em paralelo. O controle antigo, da execução 6, usou uma revisão anterior do comparador. O reprocessamento local com o comparador atual confirmou os 12 acertos.
2. **Referências congeladas.** Em 63 consultas as linhas brutas dos gabaritos não eram idênticas entre execuções. As 266 referências coincidiram sob as regras de ordem e precisão de cada caso. Recalcular toda a execução 11 com as referências congeladas da execução 9 preservou a classificação de todos os casos.
3. **Caminho da consulta.** Conferi a cópia do código anterior com os hashes da execução 9. Nos dois conjuntos de 272 perguntas, simulei as respostas do SDK e do banco com o SQL, as linhas e o texto salvos, as mesmas sugestões de valores da base e duração fixa de consulta. Os corpos das chamadas ao SDK, o SQL entregue ao banco, a ação, as linhas e o texto coincidiram entre as duas implementações nesse teste. A simulação reconstrói um plano mínimo para a consulta final. Não recupera o plano original completo, o atalho escalar ou a sequência de reparos. Esses caminhos têm testes locais específicos.
4. **Repetição real nas 12 perdas.** Fiz uma nova chamada ao agente antigo e outra ao atual para cada pergunta, alternando a ordem AB e BA. Ambas as versões compartilharam uma conexão com limite de 6 GB, quatro pares em paralelo e gabaritos congelados. A versão anterior acertou **8/12** e a atual **6/12**. Cinco casos passaram nas duas, três falharam nas duas, três passaram apenas na anterior e um apenas na atual. Os SQLs gerados diferiram em todos os pares. A [tabela da repetição](results/eval_011/repeticao.csv) não entra no cálculo oficial.
5. **Limites da conclusão.** O próprio código anterior deixou de acertar quatro dos 12 casos que havia acertado. Há variação entre chamadas. Os testes não permitem atribuir toda a queda à arquitetura nem concluir que as versões sejam equivalentes. A amostra da repetição foi selecionada pelas falhas e tem apenas um par por pergunta. Nos lotes completos, 75 dos 266 SQLs coincidiram literalmente.

**Tempo e custo.** Mediana e p95 incluem a espera pela conexão compartilhada até a resposta completa. O lote principal rodou sem o teste pesado de painéis concorrendo pelo banco. Houve outras atividades locais nas medições. São dois lotes únicos, sem controle de cache. A redução observada na mediana ficou abaixo da meta de 10%. Não há dados suficientes sobre tokens e custo por pergunta para afirmar economia.

## Validação

| Verificação | Resultado |
|---|---|
| [Testes do fluxo](testa_execucao.py), [persistência](testa_persistencia.py) e demais testes locais | 36/36 no projeto e em uma cópia isolada sem `.env` ou chave |
| API e CLI | Especificação OpenAPI idêntica e contagem da CLI de 211.824.495 internações |
| Gráficos via HTTP | 7/7 |
| Continuidade completa | 3/3 |
| Reflexão | 3/3 |
| Investigações | Duas concluídas, 3/3 e 4/4 etapas com resultado. Checagem funcional, sem validação científica de todas as afirmações |
| Painel manual | 76/76 verificações do modo padrão na repetição isolada |
| Painel ampliado | 220/220 combinações de medidas, campos e indicadores. Após a interrupção, conferi os nomes dos 136 casos aprovados e retomei os 84 restantes em ordem. |
| Interface | TypeScript, build, grade com 800 operações, paletas e [teste de recuperação em Chromium](../frontend/scripts/testa_chat.mjs) passaram |
| Dependências e código | `pip check`, Ruff com F e E9 e `git diff --check` passaram. Permanecem avisos sobre o tamanho do pacote Vite e a integração de TestClient com httpx |

**Condições de execução.** A primeira tentativa simultânea dos testes de painel sofreu uma interrupção e a combinação de dias médios por procedimento atingiu o tempo limite. A execução isolada passou, inclusive nessa consulta. Uma tentativa de pré-validação do benchmark com limites temporários de 10 GB para memória e 10 GB para disco falhou em `gt_gt210` antes de chamar o modelo. A execução 11 usou os parâmetros originais do projeto. Nenhuma das tentativas interrompidas compõe a nota.

### Reprodução

A cópia de trabalho já tinha alterações locais antes desta etapa. Apenas o commit do Git não recupera a versão avaliada. Os relatórios locais incluem hashes dos arquivos Python de produção, do esquema, do conjunto e do avaliador. A lista de casos, a ordem dos IDs e o procedimento de pontuação foram preservados. Os relatórios completos com as respostas continuam fora do Git.

```bash
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py' -v
.venv/bin/python -m eval.rescore eval/results/eval_009/relatorio.json
.venv/bin/python -m eval.rescore eval/results/eval_011/relatorio.json
.venv/bin/python eval/testa_painel_manual.py
.venv/bin/python eval/testa_painel_manual.py --tudo
(cd frontend && npm run typecheck && npm run build && node scripts/testa_grade.mjs && node scripts/testa_paletas.mjs && node scripts/testa_chat.mjs)

# Novas inferências pagas. Para gráficos, iniciar a API local conforme o README.
.venv/bin/python eval/testa_graficos.py
.venv/bin/python eval/testa_continuidade.py --completo
.venv/bin/python eval/testa_reflexao.py
.venv/bin/python eval/testa_investigacao.py
.venv/bin/python -m eval.run_eval --controle --workers 4
.venv/bin/python -m eval.run_eval --workers 8
```

**Decisão recomendada.** Manter a execução 9 como referência. Antes de promover esta versão, revisar os casos de cobertura e denominador, repetir lotes pareados em condições de carga iguais e confirmar a preservação de cada caso crítico. A medição disponível não sustenta avançar para decision models.
