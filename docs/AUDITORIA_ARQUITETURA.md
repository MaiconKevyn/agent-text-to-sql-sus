# Auditoria do chatbot SIH/SUS e plano de melhoria

18 de dezembro de 2026 · `feature/decision_engine` · versão local baseada em `186f11b`

**Recomendação — manter o monólito modular e adiar a troca de modelo.** A primeira entrega deve tornar confiável a comparação entre versões. Depois, corrigir perda de mensagens e inconsistências em reparos. Para reduzir a espera, o alvo principal é a chamada que interpreta a pergunta e gera o plano. O DuckDB consumiu uma parcela pequena do tempo no chat medido.

[Ver as 24 perguntas, os SQLs, as respostas e o cálculo das métricas](../eval/results/auditoria_sihrd9/resumo.md) · [Notas por componente](#notas-por-componente) · [Plano de execução](#plano-de-execução) · [Critérios de aprovação](#critérios-de-aprovação)

| Dimensão | Nota | Motivo principal |
|---|---:|---|
| Adequação da arquitetura | 7/10 | Os limites entre chat, investigação, temas e painéis fazem sentido. O fluxo de pergunta simples está duplicado. |
| Organização e manutenção | 6/10 | Alguns módulos têm responsabilidades claras. A API concentra 60 operações e a investigação depende de métodos privados do chat. |
| Qualidade das respostas | 8/10 | Bons resultados nos recortes medidos. Uma falha de formatação, reparos inconsistentes em teste controlado e pouca cobertura das perguntas difíceis. |
| Tempo de resposta | 6/10 | Medianas de 3,33 a 4,46 s. O texto da resposta começa perto do fim em boa parte dos casos. |
| Eficiência de chamadas e transporte | 6/10 | 16 de 19 consultas dispensaram redação por modelo em cada rodada. Quase 96% dos bytes observados eram depuração. |
| Confiança para detectar regressões | 4/10 | Referências incompatíveis, comparador permissivo e testes que ficaram desatualizados. |

As notas são julgamentos técnicos. A escala considera correção, simplicidade, custo de manutenção e evidência disponível. **9–10** exige cobertura robusta de casos normais e falhas, **7–8** indica boa base com lacunas delimitadas, **5–6** indica fragilidade recorrente ou pouca visibilidade, **3–4** representa risco reproduzido com proteção insuficiente e **0–2** indica função essencial inviável. Cada dimensão é avaliada separadamente. Uma nota de 8 não significa 80% de acurácia.

## Fluxo atual

```mermaid
flowchart TD
    U["Pergunta no chat + histórico"] --> A["GET /api/ask · FastAPI"]
    A --> B["ask_stream · contexto SIHRD9 em cache"]
    C["CLI e avaliação · ask"] --> D["Vincular termos e códigos locais"]
    B --> D
    D --> E["Uma chamada ao modelo gera o plano estruturado"]
    E --> F{"Ação inicial"}
    F -->|Ambiguidade| G["Perguntar residência ou hospital"]
    F -->|Limite da base| H["Explicar a limitação"]
    F -->|Consultar| I["Validar SQL e rodar EXPLAIN"]
    I --> J["Executar no DuckDB"]
    I -->|Erro| K{"Há tentativas?"}
    J -->|Erro| K
    K -->|Sim| L["Modelo corrige SQL · até dois reparos"]
    L --> I
    K -->|Não| M["Informar falha"]
    J -->|Sucesso| N["Resultado e gráfico se válido"]
    N --> O{"Valor único elegível?"}
    O -->|Sim| P["Formatar localmente"]
    O -->|Não| Q["Modelo redige com amostra e suposições"]
    G --> R["Entregar à interface de origem"]
    H --> R
    M --> R
    P --> R
    Q --> R
    R --> S["No navegador, salvar rodada quando aplicável"]
```

O diagrama reúne decisões que [ask e ask_stream](../src/agent.py#L382) implementam em trechos diferentes. O segundo também transmite progresso, SQL, depuração e resultado. O histórico acompanha o pedido. O carregamento do esquema e a montagem do texto estático usam cache local. Hoje o contexto inclui o esquema completo. A escolha das tabelas compõe a própria geração de SQL. A etapa visual “interpretar” basicamente prepara informações e eventos.

**Três caminhos adicionais têm custos próprios.** A [investigação](../src/investigation/runner.py) planeja várias etapas, executa um lote, reflete e escreve um relatório. O [tema](../src/roteador.py) pode aproveitar blocos, consultar a base ou usar fontes externas. O [painel](../src/paineis/rotear.py) distingue widget, filtro e análise, além de permitir montagem manual. Os tempos do chat simples não devem ser usados como estimativas dessas operações.

## O que foi medido

Ambiente local com Python 3.14, DuckDB 1.5.5, SDK OpenAI 2.48.0 e `gpt-6-luna` para SQL e redação. Base SIHRD9 em leitura, 211.824.495 internações. O diretório já tinha 29 arquivos rastreados modificados e outros ainda fora do Git, inclusive `knowledge/sihrd9.yaml` e testes. O commit sozinho não recompõe este cenário. O [anexo](../eval/results/auditoria_sihrd9/resumo.md) inclui hashes dos arquivos centrais.

O cliente HTTP leu os eventos SSE da API local com chamadas reais ao modelo. Foram **24 turnos sintéticos em duas rodadas na mesma ordem**, incluindo uma conversa de quatro turnos. São 48 observações de tempo sobre os mesmos 24 casos. A primeira rodada coincidiu parcialmente com testes de painel. A segunda ocorreu sem esse teste. O estado dos caches e a carga externa variaram. A diferença entre A e B não mede o efeito de uma otimização.

### Tempo até a resposta

| Indicador | Rodada A | Rodada B | Amostra por rodada |
|---|---:|---:|---:|
| Até o primeiro texto da resposta, mediana | 4,269 s | 3,332 s | 24 |
| Até o primeiro texto, p95 | 5,415 s | 5,899 s | 24 |
| Até a tabela, mediana | 4,604 s | 3,600 s | 19 |
| Até o fim do fluxo, mediana | 4,458 s | 3,333 s | 24 |
| Até o fim, p95 | 5,417 s | 6,890 s | 24 |
| Até o fim, máximo | 7,826 s | 7,701 s | 24 |
| Fim por resposta escalar local, mediana | 4,612 s | 3,333 s | 16 |
| Fim quando há redação pelo modelo, mediana | 4,842 s | 7,007 s | 3 |

O relógio externo começa antes do GET e termina ao fechar o fluxo. Primeiro texto significa o primeiro evento `token`. O usuário pode ver progresso ou tabela antes disso. A tabela tem mediana própria porque pedidos de esclarecimento e recusas não geram linhas. O p95 é descritivo, com interpolação inclusiva. Três casos com síntese são insuficientes para atribuir a diferença de tempo somente à segunda chamada.

| Etapa informada pelo servidor | Mediana A / B | Parcela do tempo total acumulado A / B |
|---|---:|---:|
| Vincular códigos | 7,5 / 4 ms | 0,23% / 0,13% |
| Interpretar e gerar o plano, inclusive recusa e esclarecimento | 4.030,5 / 3.273,5 ms | **89,33% / 91,71%** |
| Execução medida por `db.run` | 122 / 82 ms | 4,72% / 2,21% |
| Redação ou formatação local | 0 / 0 ms | 5,05% / 5,75% |

As medianas das etapas não são aditivas. O denominador das parcelas é a soma dos tempos externos dos 24 turnos. A etapa de execução usa o tempo reportado pelo banco e deixa de fora parte do caminho, como o `EXPLAIN`. A mediana de redação é zero porque predominam respostas locais. Não houve reparos nessa amostra.

**Ordem de grandeza para escolher o próximo experimento.** Se a geração ficasse 10% mais rápida e o resto permanecesse igual, a economia média seria de 355 a 390 ms por turno. Se o tempo de `db.run` caísse pela metade, a economia média seria de 43 a 103 ms por turno, incluindo os cinco sem SQL. São cenários aritméticos, sem previsão de ganho no p95. O vínculo de códigos merece atenção pela qualidade, com pouco espaço para reduzir o tempo observado.

**Transporte.** A média foi de 44,3 e 44,4 kB por turno. Eventos `trace` representaram 95,97% e 95,85% dos bytes das linhas SSE, cerca de 42,5 kB por turno. [ask_stream](../src/agent.py#L470) envia inclusive as instruções do sistema. O botão Debug controla a visualização. A medição soma UTF-8 das linhas `data:` e dois bytes de separação, sem cabeçalhos ou compressão. O percentual é de volume. A economia de tempo precisa ser medida separadamente.

### Qualidade do que chega ao usuário

| Verificação por rodada | A | B | Interpretação |
|---|---:|---:|---|
| Fluxo encerrado com `done` | 24/24 | 24/24 | Transporte completo |
| Ação entre consultar, esclarecer e recusar | 24/24 | 24/24 | 19 consultas, 2 esclarecimentos e 3 recusas |
| SQL executado com sucesso | 19/19 | 19/19 | Nenhuma correção automática necessária |
| Linhas iguais às referências independentes | 19/19 | 19/19 | Valores e grupos conferidos na base atual |
| Formas de gráfico solicitadas sem ambiguidade | 2/2 | 2/2 | Linha e barras |
| Atendimento ao pedido na revisão manual | 23/24 | 23/24 | Falha de duas casas decimais no caso 4 |

A revisão manual cobrou ação apropriada, número ou agrupamento fiel, formato solicitado e ressalvas essenciais. Um único revisor conferiu textos e resultados. As [consultas de controle](../eval/results/auditoria_sihrd9/referencias.sql) foram formuladas separadamente e rodam sobre a mesma base. Igualdade de linhas aqui não prova equivalência lógica dos SQLs em outros dados. A amostra favorece totais simples. Não há taxa geral demonstrada para o produto.

- **Geografia e continuidade.** Em 2019, o Ceará teve 526.999 altas de residentes e 526.884 em hospitais do estado. A diferença de 115 torna um erro de perspectiva difícil de perceber. Para Santa Catarina, o agente pediu esclarecimento, encontrou 532.855 por residência em 2022, manteve o filtro ao mudar para 2023 (579.422) e trocou para hospital quando solicitado (578.714).
- **Limites da base.** Recusou pessoas únicas, causa de óbito de 2024 e taxa com população de 2022. Conferi 620.490 óbitos de 2024, nenhum com `CID_MORTE` preenchido segundo o critério de excluir campos vazios e `0000`. Em 2014 eram 420.085 de 449.241. O agente indicou cobertura parcial em 2025.
- **Apresentação.** Em 2019, 523.954 / 12.182.081 × 100 resulta em 4,3010…%. A consulta retornou 4,30 após arredondamento. [O formatador](../src/agent.py#L193) remove zeros finais e exibiu 4,3% apesar do pedido de duas casas. Corrigir na apresentação, preservando o cálculo e a resposta local.

## Notas por componente

**Evidência** — “real” indica execução com dados, serviço ou navegador. “Controlado” indica entradas fabricadas para reproduzir falhas. “Leitura” indica análise do código. As avaliações de áreas com cobertura parcial têm menor confiança.

| Componente | Nota / 10 | Evidência e mudança mais útil |
|---|---:|---|
| [Configuração](../src/config.py) e [contexto](../src/schema_context.py) | 7 | Real e leitura. As 22 tabelas do esquema existem. Cache local simples e útil. Falta garantir que o YAML ativo e os testes acompanhem a versão entregue. |
| [Vínculo de códigos](../src/value_linker.py) | 7 | Real. Rápido, trouxe J18.9. U09.9 e N18.2 existem em `cid_manuais`, mas não geraram sugestões. Distinguir ausência de sugestão, código sem registros e erro de consulta. |
| [Resolução de conceitos](../src/concepts.py#L213) | 6 | Real e leitura. “Cirurgia” encontrou 39 procedimentos. O corte em 25 precede a ordenação por frequência. Conferir cobertura e custo com uma lista anotada antes de mudar a busca. |
| [Cliente de modelos](../src/llm.py) | 6 | Real e leitura. Cliente reaproveitado, timeout e repetição limitados. Três caminhos repetem parâmetros. O filtro de nomes não envia `reasoning_effort` ao modelo ativo. Registrar parâmetros efetivos e uso quando disponível. |
| [Plano estruturado e geração](../src/agent.py#L230) | 8 | Real. Uma chamada combina ação, SQL, gráfico e metadados. A ação foi correta nos 24 casos. É o principal custo de tempo e depende de instruções extensas. |
| [Orquestração do chat](../src/agent.py#L382) | 6 | Leitura e testes. `ask` ocupa 58 linhas e `ask_stream`, 207. Compartilham funções, mas repetem decisões e saídas. Convergir pela lógica que já diverge. |
| [Validação e execução](../src/db.py) | 7 | Real e controlado. Leitura, validação, limites e timeout são boas bases. Uma regra de precisão divergiu com CTE. Uma conexão com trava serializa operações. `fetchall` ocorre antes do corte por `max_rows`. |
| [Reparo de SQL](../src/agent.py#L320) | 4 | Controlado. Pode entregar plano antigo junto com SQL novo ou insistir após recusa. Retornar a decisão e os metadados finais e preservar o histórico. |
| [Resposta local, síntese e gráficos](../src/agent.py#L177) | 8 | Real. 16 respostas locais em 19 consultas, sem segunda chamada. Preservar precisão solicitada, ressalvas e alinhamento do gráfico com as linhas exibidas. |
| [Histórico e esclarecimento](../src/agent.py#L773) | 8 | Real. Sequência de Santa Catarina e troca de assunto após COVID funcionaram. Avaliar a conversa completa e a reabertura com filtros declarados. |
| [Investigação](../src/investigation/runner.py) | 6 | Real. O fluxo compartilhado é uma boa referência. O fluxo abriu uma dimensão desnecessária e o contador deixou uma chamada de fora. [Executor](../src/investigation/phases.py#L103) usa método privado do agente. |
| [Temas](../src/themes) e [roteamento](../src/roteador.py) | 7 | Real parcial. Tema salvo, bloco indexado e reaberto. A decisão entre bloco, banco e web exige casos de conflito entre fontes. |
| [Busca externa](../src/websearch.py) | 6 | Leitura e teste de status. Domínios configurados e tratamento de indisponibilidade. Relevância, citações e falhas do provedor ainda sem teste ao vivo nesta auditoria. |
| [Painéis manuais](../src/paineis/montar.py) | 8 | Real. 76 verificações passaram. Catálogo declarativo e montagem determinística são boas escolhas. Cobrir combinações de filtros e quantidade de consultas por atualização. |
| [Painéis por linguagem natural](../src/paineis/rotear.py) | 6 | Leitura e piloto anterior. Há uma classe de destino e um motivo. Falhas caem em widget. Medir criação correta, chamadas e tempo até o painel utilizável. |
| [API e transporte](../src/api.py) | 5 | Real e leitura. 1.337 linhas, 60 operações, das quais 24 de painéis e 23 de temas. Depuração volumosa e perguntas na URL. Separar as rotas por domínio quando forem alteradas. |
| [Persistência JSON](../src/storage.py) e [chats](../src/chats/store.py) | 4 | Controlado. A substituição do arquivo é atômica, mas duas inclusões simultâneas conservaram só uma rodada. É o risco mais direto para o usuário. |
| [Estado do chat](../frontend/src/hooks/useChat.ts) e [leitura SSE](../frontend/src/lib/api.ts) | 5 | Real e leitura. Caminho feliz funcionou. Falhas de gravação ficam silenciosas. A continuidade aparece na tela, mas não é copiada para a rodada salva. Blocos inválidos podem ser descartados. |
| [Interface, gráficos e painéis](../frontend/src) | 7 | Real parcial. Build e tipos passaram. Gráfico restaurado em tela larga e estreita. Entrada JavaScript de 1.014,17 kB minificada, 335,72 kB em gzip. Medir carregamento antes de dividir. |
| [CLI](../src/cli.py) | 7 | Real parcial. Consulta direta conferiu o total. A CLI usa o caminho síncrono. Testar paridade de ação, filtros e erros com a API. |
| [Avaliação e gabaritos](../eval/run_eval.py#L272) | 3 | Real e controlado. 14 referências quebradas, dois falsos positivos demonstrados e sobreposição com exemplo do prompt. Corrigir antes de usar uma taxa global para liberar mudanças. |
| [Testes e entrega](../eval) | 4 | Execução local. Descoberta quebrada, scripts com critérios antigos, testes importantes fora do Git e 10 achados de lint. Separar testes locais de testes pagos. |
| [Métricas e rastreio](../src/investigation/runner.py#L56) | 5 | Real. Há tempos por etapa e eventos úteis. Faltam uso efetivo, tentativas, tempo até texto e distinção entre espera da conexão e execução. |

## Falhas que mudam a prioridade

[Reproduções controladas e registros dos retestes](../eval/results/auditoria_sihrd9/reproducoes.md)

### 1. O avaliador pode aprovar uma resposta errada

Dos 272 casos em [ground_truth.yaml](../eval/ground_truth.yaml), 237 têm SQL e 35 não têm. A pré-validação com `Database.explain` aceitou 223 e falhou em 14 que ainda consultam `i.PROC_REA`. Hoje o procedimento está em `internacao_procedimento`. Um simples JOIN pode multiplicar internações. Cada referência precisa preservar a unidade da pergunta. Uma pergunta do conjunto também aparece literalmente entre os cinco exemplos ativos, “Quantas internações de mulheres houve em 2019?”.

| Referência | Resposta fornecida ao comparador | Retorno observado |
|---|---|---|
| RS = 3 e Sem informação = 900 | RS = 3 | Aceitou como exato |
| Rio Grande do Norte = 99 | Rio Grande do Sul = 99 | Aceitou por aproximação de rótulo |

São contraexemplos controlados para `results_match`. A pré-validação verifica se a consulta pode ser planejada. A validade semântica ainda depende de executar e revisar os casos. Por isso não executei 272 chamadas ao agente nem reaproveitei uma porcentagem histórica como nota atual.

### 2. Uma mensagem pode sumir mesmo com um JSON válido

Em pasta temporária, duas threads leram a mesma conversa vazia. Uma barreira sincronizou as leituras antes da gravação. Cada thread acrescentou uma rodada diferente. Ao reabrir, havia **1 de 2**. O bloqueio em `Documentos.salvar` protege a escrita, deixando a leitura e a alteração fora da região protegida. O teste força a condição de corrida e não estima sua frequência. Inspecionar o mesmo padrão em temas e painéis, onde a perda ainda não foi reproduzida.

### 3. O reparo pode separar o número da sua explicação

Com DuckDB temporário e respostas de modelo simuladas, o primeiro plano enviou `SELECT campo_antigo` com a suposição “filtro inicial”. A correção enviou `SELECT 19 AS total` e “filtro corrigido”. Tanto `ask` quanto a síntese do fluxo ficaram com **“filtro inicial”**. O SQL executado era o novo. O gráfico e a continuidade também dependem do plano que ficou no chamador.

Em outro teste, a correção respondeu `answerable=false` com SQL vazio. O agente terminou com três tentativas, dois reparos e erro de SQL vazio, ainda marcado como respondível. A primeira recusa deveria encerrar o fluxo. As rodadas reais de 24 casos não acionaram reparo, portanto não estimam a incidência desses erros.

### 4. O teste pode penalizar uma pergunta de esclarecimento correta

[Gráficos](../eval/testa_graficos.py) marcou 5/7. [Continuidade](../eval/testa_continuidade.py) passou no isolamento e marcou 0/3 no modo completo. Os cinco casos em questão envolviam geografia sem perspectiva. Na repetição com histórico, os cinco pediram esclarecimento. Ao informar residência, vieram barras horizontais para os dez municípios e barras para as 27 UFs. Os dois acompanhamentos sobre óbitos preservaram `B342` e `MORTE`. A pergunta sobre custo médio no RS descartou ambos.

A resposta “por residência” é uma continuação do pedido de custo, mesmo que o pedido de custo tenha mudado o assunto anterior. Conferir SQL e filtros mantidos ou descartados na conversa inteira. Um único rótulo de continuidade não captura as duas transições.

### 5. A investigação pode gastar tempo fora do escopo

Uma investigação real limitada a três etapas comparou os totais nacionais de 2020 e 2021. A conferência separada confirmou 10.530.672 e 11.559.113 internações e 5,71% e 6,63% de óbitos. A investigação abriu também uma etapa regional que dependia de perspectiva geográfica e ficou sem resultado. O texto reconheceu a limitação. Tempo de 19,09 s, **6 chamadas observadas na entrada do SDK e 5 declaradas**. O contador por fase não detalha todas as chamadas auxiliares. Uma execução ilustra o problema e não caracteriza a latência típica.

### 6. A precisão depende da forma do SQL

Em base temporária, a validação bloqueou `ROUND(AVG(x), 2) + 1` e aceitou o mesmo arredondamento em uma CTE seguido de adição fora dela. Adicionar um par de regressão e delimitar as formas cobertas. Não há base para prometer equivalência geral de SQL ou construir um analisador completo por causa desse caso.

## Plano de execução

Cada entrega deve caber em uma revisão independente. As estimativas são de trabalho de uma pessoa com o ambiente pronto. Excluem espera por avaliação externa e revisão especializada do gabarito. As primeiras três entregas tratam a confiabilidade. As demais dependem dos resultados e podem parar quando o benefício deixar de compensar.

### 1. Recuperar a régua de qualidade · prioridade imediata · 2 a 4 dias

1. Confirmar a versão do esquema e dos testes do diretório local. Registrar os arquivos necessários ao funcionamento em uma mudança própria, preservando o trabalho em curso. Reproduzir a inicialização em cópia limpa com base configurada.
2. Corrigir [testa_investigacao.py](../eval/testa_investigacao.py#L18) para os tipos em `src.investigation` e campos de `achado.etapa`. Separar a coleta local dos scripts pagos. Cobrir gráficos e continuidade com dois turnos quando a geografia é ambígua e com um quando a perspectiva é explícita.
3. Fazer o comparador rejeitar grupos ausentes, trocas de UF, duplicatas e ranking invertido. Normalizar somente equivalências documentadas por campo. Usar contagem inteira exata e tolerância declarada por métrica contínua. Guardar aproximações para revisão manual.
4. Corrigir as 14 referências por intenção. Comparar `EXISTS` e contagem por AIH em uma amostra com procedimentos repetidos. Revisar os 35 casos sem SQL por ação e justificativa. Identificar exemplos vistos pelo modelo e publicar seu resultado separadamente.
5. Separar um pequeno lote inédito com junções, taxas, exceções de cobertura, trocas de assunto e recusas difíceis. Congelar expectativas antes dos experimentos e manter os casos do anexo como regressão conhecida.

**Aceite.** Descoberta sem erro de importação, dois falsos positivos rejeitados, 272 casos contabilizados por destino, todas as referências SQL planejadas e executadas ou bloqueadas com motivo explícito. Só usar uma taxa geral após validar o conjunto aplicável. Guardar histórico de pontuação antiga e nova sobre as mesmas respostas.

### 2. Proteger o que o usuário salva · prioridade imediata · 1 a 2 dias

- Incluir em `Documentos` uma operação curta que leia, aplique a mudança e grave sob a mesma trava da instância. Reutilizar o escritor atômico por uma função interna que não readquire a trava. Deixar inferência e SQL fora da região protegida. Verificar a interação com exclusão e renomeação.
- Começar por `Conversas.acrescentar`. Repetir o teste em temas e painéis e aplicar a mesma operação onde houver o mesmo risco. A garantia vale para uma instância no processo. Validar o modo de execução antes de considerar múltiplos processos.
- Em `useChat`, salvar `continuity` junto com a rodada, exibir falha ao gravar e permitir recuperação sem enviar de novo a pergunta ao modelo. Assegurar que uma tentativa de recuperação não duplique a rodada.

**Aceite.** Teste concorrente repetido 100 vezes com duas inclusões, sempre duas rodadas distintas. Simular falha de escrita, confirmar arquivo anterior íntegro e mensagem visível. Reabrir chat antigo e novo com gráfico, filtros e esclarecimento pendente. Manter o formato JSON compatível.

### 3. Tornar o plano final consistente · prioridade alta · 2 a 3 dias

- Escrever testes de caracterização para sucesso direto, síntese, esclarecimento, recusa, primeiro SQL inválido, reparo válido, recusa durante reparo e limite esgotado. Usar a mesma sequência de planos simulados em `ask`, `ask_stream` e na execução da investigação.
- Trocar a tupla do reparo por um resultado pequeno contendo plano final, SQL, dados, tentativas e erros. Manter o contexto necessário à correção. Parar ao receber uma ação sem SQL. Publicar suposições, continuidade e gráfico do plano que de fato gerou o resultado.
- Na apresentação, respeitar casas decimais explicitamente solicitadas. Cobrir 4,30%, 0,01%, moeda, valor zero e taxa pequena. Evitar arredondamento em cálculos intermediários. Tratar a CTE observada com teste específico.
- No navegador, preservar o estado de erro se `done` vier após `failure`. Identificar encerramento prematuro e distinguir cancelamento voluntário. Reaproveitar o leitor SSE entre chat e investigação quando os contratos estiverem cobertos.

**Aceite.** Mesmos dados, ação e metadados entre saídas, sem exigir texto gerado idêntico. A recusa no primeiro reparo faz uma só correção e nenhuma execução vazia. Manter uma chamada de modelo no caminho escalar elegível. Caso 4 passa com duas casas. Um fluxo interrompido nunca aparece como concluído com sucesso.

### 4. Simplificar o código nos pontos de mudança · 1 a 3 dias, em revisões pequenas

| Decisão de design | Aplicação prática | Como conferir |
|---|---|---|
| Manter monólito modular | Continuar com FastAPI, serviços Python, DuckDB local e React. Manter separadas a investigação, o painel e a pergunta simples. | Mesmas formas de iniciar o produto e executar a CLI. |
| Compartilhar o fluxo de decisão | Extrair primeiro a decisão e a execução do plano. Reaproveitar o padrão de [Investigador._passos](../src/investigation/runner.py#L56) se ainda houver caminhos duplicados. | CLI recebe dados completos. Web mantém progresso incremental, até 500 linhas exibidas e o limite atual de 50 linhas para síntese. |
| Separar transporte por domínio | Ao alterar painéis ou temas, mover suas rotas para `APIRouter` no próprio pacote. Deixar criação da aplicação e dependências comuns em `api.py`. | Comparar métodos, caminhos, parâmetros, códigos e eventos das 60 operações antes e depois. |
| Unificar parâmetros do cliente | Uma função pequena em `llm.py` prepara parâmetros para os modos existentes. Testar o corpo efetivamente enviado. | Mesmos parâmetros e contagem de chamadas para cada modo. Avaliar ajustes de inferência em experimento isolado posterior. |
| Preservar módulos declarativos | Manter catálogo de painel e regras SIHRD9 próximos do domínio. Corrigir lint nos arquivos tocados. | Nenhum novo aviso e mesmas saídas nas amostras conhecidas. |

O objetivo é que uma regra de reparo ou de recusa tenha um único lugar para mudar. Se funções pequenas já eliminarem a duplicação, encerrar a refatoração. Não há evidência que justifique microserviços, outro orquestrador, hierarquia de agentes ou troca do armazenamento agora.

### 5. Reduzir espera e volume com experimentos isolados · 1 a 2 dias por hipótese selecionada

1. **Instrumentação mínima.** Registrar por solicitação apenas identificador, tipo de operação, modelo, tempos, tentativas, motivo de saída, bytes, uso de tokens e cache quando disponíveis. Distinguir chamadas lógicas, repetições do SDK e reparos observáveis. Medir a espera pela conexão, `EXPLAIN`, execução, primeiro resultado e primeiro texto. Reconciliar a investigação com o contador na entrada do cliente. Não registrar pergunta, SQL, prompt ou linhas reais na telemetria operacional.
2. **Depuração opcional.** Produzir `trace` detalhado somente no modo solicitado e autorizado. Preservar progresso, gráfico, SQL necessário ao histórico, resposta e falhas. Explicar na interface quando a captura precisa ser ligada antes de perguntar. Evitar que pergunta e histórico fiquem em logs de URL. Se necessário, oferecer POST compatível com o leitor SSE e migrar a interface gradualmente. Meta inicial de pelo menos 90% menos bytes no lote normal, mantendo o modo de diagnóstico útil.
3. **Geração.** Primeiro testar a mesma estrutura de resposta com instruções estáveis e menos texto explicativo redundante. Preservar regras de junção, granularidade, cobertura e geografia. Alterar uma variável por vez. Só depois comparar um perfil fixo de contexto com o completo. Usar o completo quando houver dúvida. Medir tokens de entrada e saída, cache, custo e tempo total. Economizar 10% da geração é uma hipótese mensurável, não um compromisso.
4. **Casos de qualidade.** Anotar códigos manuais e termos amplos com resultados conhecidos. Medir quantos códigos relevantes aparecem entre os candidatos e quantos incorretos entram. Comparar seleção determinística antes do limite com a atual. Separar a resolução de conceitos do vínculo rápido do chat. Exigir que a investigação só expanda dimensões necessárias ao que foi pedido.
5. **Interface e banco, sob condição.** Medir carregamento inicial e primeiro gráfico com cache frio. Testar importação sob demanda de [ResultChart](../frontend/src/components/result/ResultChart.tsx) se o pacote inicial justificar. Medir 1, 2 e 4 solicitações simultâneas e memória com agrupamentos grandes. Só alterar a conexão ou a materialização se houver fila ou consumo significativo, preservando resultados completos de avaliação e as views temporárias dos painéis.

**Onde entram os decision models.** Reavaliar após as entregas de confiabilidade. O [piloto anterior](DECISION_ENGINE.md) registrou 8/8 resultados corretos tanto com esquema completo quanto reduzido. O recorte mudou a mediana de 3,04 para 3,19 s e o custo estimado do lote de US$ 0,00226 para US$ 0,01125, com cache desigual. A classificação do painel foi mais promissora, 12/12 em ambas e mediana de 1.399 para 424 ms só no rótulo. Se ainda houver demanda, comparar primeiro esse roteamento em paralelo, sem comandar a ação, incluindo motivo e custo até a tela pronta. Evitar uma chamada extra em toda pergunta de chat.

## Critérios de aprovação

Estes são limites propostos para a próxima comparação. Nenhum teste finito garante ausência de regressão. Se a amostra não sustentar uma conclusão, manter a versão de referência.

| Dimensão | Condição proposta |
|---|---|
| Ações, dados e texto | Preservar 24/24 ações, 19/19 resultados, dois gráficos e todos os critérios antes satisfeitos. Exigir 24/24 no texto depois de corrigir o caso 4. Zero nova troca de perspectiva, perda de filtro, duplicação de AIH ou afirmação sobre dado indisponível. |
| Conjunto ampliado | Reportar acertos por classe e transições de certo para errado. Revisar cada perda. Não compensar uma falha crítica com acertos em perguntas fáceis. Separar execução, igualdade do resultado, equivalência semântica revisada e texto. |
| Desempenho | Comparar versões intercaladas em ordem AB e BA com mesma base, modelo, configuração e histórico. Começar com três repetições pareadas por caso. Separar cache frio e aquecido, carga normal e concorrência. Medir p50 e p95 de resultado, texto e conclusão por tipo. |
| Decisão sobre tempo | Uma melhoria de velocidade deve reduzir a mediana total em pelo menos 10% no grupo avaliado e preservar p95, primeiro texto e demais grupos. Se aparecer piora ou forte dispersão, repetir. Para concluir sobre p95, ampliar o grupo para pelo menos 100 observações por versão e relatar intervalo por reamostragem de conversas. |
| Custo e falhas | Comparar chamadas, tokens, cache e custo por resposta correta. Medir erros, recusas indevidas, interrupções e tempo até falhar separadamente. Falha rápida não conta como ganho. Sem dados de uso, deixar o custo em aberto. |
| Entrega e reversão | Um comportamento por revisão. Primeiro rodar testes offline e de contrato, depois o lote com modelo. Reverter a mudança isolada se surgir perda ou divergência sem explicação. Manter leitura dos documentos antigos e o fluxo completo de referência. |

## Registro das validações

| Verificação | Resultado |
|---|---|
| `python -m pip check` e `ruff check --no-cache --select F,E9 src eval` | Dependências consistentes. Lint com dez achados, quatro em `src` e seis em `eval`. |
| `python -m unittest discover -s eval -p 'testa_*.py' -v` | Cinco testes passaram, um erro de importação em `src.investigate`. A suíte completa ficou vermelha. |
| `testa_painel_manual.py` e `testa_reflexao.py` | 76 verificações do modo padrão em 99 s e 3/3 casos de reflexão com evidências sintéticas. |
| `testa_graficos.py` e `testa_continuidade.py --completo` | 5/7 e 0/3 nos scripts atuais. Retestes multirrodada descritos acima. |
| API, CLI e documentos de teste | Sete leituras HTTP com 200. Criação, leitura e exclusão em diretórios temporários para temas e painéis. Indexação de bloco. Total da CLI conferido. |
| Frontend | `npm run typecheck` e build Vite passaram com aviso de tamanho. Grade passou em 800 operações. Testes de paleta passaram. |
| Navegador com Playwright | Pergunta real com gráfico de linha, salvamento com HTTP 201 e reabertura após recarregar. Sem estouro horizontal da página em 1.440 e 390 px. Um fluxo de navegador. |

**Limites.** Esta é uma auditoria local. Ficaram sem validação integral a carga sustentada, a busca externa ao vivo, o painel completo gerado por linguagem natural, o roteiro amplo de investigação e a avaliação semântica de todos os 272 casos. O cliente atual não registrou uso suficiente para calcular o custo por resposta deste lote. Nenhum comportamento de produção foi alterado.
