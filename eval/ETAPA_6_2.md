# Etapa 6.2 · Protocolo científico para o CBMS 2027

**When Should Healthcare Text-to-SQL Agents Use Decision Models? An Empirical Study on Brazilian Public Health Data**

Versão 1.1 · [Manuscrito](../paper/main.tex) · [PDF](../paper/main.pdf) · [Benchmark v3.1](ETAPA_5_4.md) · [Baseline observada](ETAPA_5_5.md)

**Pergunta central.** Quando um modelo de decisão consegue detectar um erro semântico no SQL que as regras deixam passar? Ao agir sobre o alerta, o agente entrega mais respostas corretas ou reduz o custo por acerto?

A v3.1 já fornece as perguntas para a comparação principal e para desenvolver o verificador. Reutilizaremos os testes de comportamento e geografia. A única coleta de perguntas inéditas planejada é um controle cego menor. Esta revisão substitui o [desenho inicial](https://github.com/MaiconKevyn/agent-text-to-sql-sus/blob/a271f0c57d76ba2c3247e079bb2dcb5cc50778bb/eval/ETAPA_6_2.md) depois de observar a baseline e antes de avaliar as intervenções. Não há pré-registro externo.

## 1. Evidência disponível

- **CBMS 2026.** Na reanálise dos 120 casos do [artigo](https://doi.org/10.1109/CBMS69103.2026.00015), os registros do [agente](https://github.com/DAVINTLAB/datasus-conversational-agent/blob/6685ad57b68f0a2cde5955b8981f77107ec24052/evaluation/results/dag_evaluation_20260306_070021.json) e da [referência](https://github.com/DAVINTLAB/datasus-conversational-agent/blob/6685ad57b68f0a2cde5955b8981f77107ec24052/agent/baselines/rich_prompt_baseline/artifacts/rich_prompt_baseline_20260306_070116.json) mostram 106 acertos conjuntos, seis exclusivos do agente, dois exclusivos da referência e seis erros conjuntos. Nos dois erros exclusivos do agente, as tabelas esperadas estavam na seleção. GT070 reuniu dois estados em um total. GT084 excluiu os sobreviventes do denominador.
- **Geografia.** Em [67.653.575 de 211.824.495 internações](../paper/geography.csv) os municípios de residência e atendimento diferem após harmonizar o DF. Essa fração descreve registros. A [etapa 4.2](ETAPA_4_2.md) mediu 3.852 turnos antes da correção e um reteste dirigido separado. Antecipar o esclarecimento também interrompeu pedidos claros.
- **SIHRD9 v3.1.** O [agente de referência](https://github.com/MaiconKevyn/agent-text-to-sql-sus/tree/7aeca24c6ee7e45741a75f45ffc72e6067db8b2a) foi medido na [etapa 5.5](results/etapa_55/rodadas.csv). Houve 1.160/1.200 acertos completos (96,67%) e 1.164/1.200 resultados SQL aceitos (97,00%). A mediana foi 6,27 s, o p95 foi 14,99 s e o custo estimado foi US$ 0,5562 por mil perguntas. São 400 perguntas repetidas três vezes. Os 40 erros incluem 14 bloqueios antes da execução e quatro omissões de ressalva. A verificação proposta ocorre depois das proteções existentes. Ela só alcança consultas que passam por essa etapa.

Um exemplo da [análise de erros](results/etapa_55/erros.csv) mostra por que o denominador importa. Em `s54_x15`, houve 49.054 altas de residentes do Acre em 2022. Destas, 971 foram atendidas em outro estado e 395 em Rondônia. A fração pedida foi 395/971 (40,68%). Em duas rodadas o agente usou 395/49.054 (0,81%).

Os resultados acima contextualizam o estudo. As alternativas de verificação ainda não foram comparadas. Para medir diferenças, executar o controle novamente, intercalado com as intervenções.

## 2. Conjuntos e limites de uso

| Conjunto | Composição | Uso |
|---|---|---|
| [SIHRD9 v3.1](sihrd9_v31.yaml) | 400 perguntas SQL, 100 por nível, 301 herdadas e 99 novas na etapa 5.4 | Comparação principal do agente por ID. Usar os [resultados congelados](gold_v31.json). |
| [Pares derivados na etapa 6.3](ETAPA_6_3.md) | 372 pares com contraste de execução e 28 exclusões na v3.1 | Desenvolvimento e seleção do verificador após revisão independente. |
| [Comportamento](sihrd9_v3.yaml) | 16 recusas e sete esclarecimentos via `--comportamento` | Verificar ação e justificativa, separando as duas classes. |
| [Geo-90](geografia_42.yaml) | 30 ambiguidades e 60 outros cenários, incluindo continuidade | Verificar esclarecimentos necessários e indevidos, perspectiva e filtros conforme cada contrato. |
| Controle cego a coletar | Meta de 180 famílias inéditas, uma pergunta respondível por família | Confirmar H1 em pares novos e medir a transferência para o agente como análise secundária. |

Os 400 SQLs foram executados e conferidos no DuckDB local. As [99 contraprovas](auditoria/contraprovas_54.sql) são formulações alternativas corretas. A verificação de resultados em uma base não garante equivalência semântica geral. As seis médias em reserva e a [v3.0](ETAPA_5_3.md) servem para reprodução histórica. Não somar versões, repetições, pares ou recortes comportamentais em um único denominador.

Publicar as métricas para os 400 casos, por nível e por origem (301 herdados e 99 incorporados). Mostrar também as 399 perguntas fora do exemplo literal do prompt (`demo_mulheres_2019`) e as 371 restantes ao excluir também as 28 idênticas às de 2026. O exemplo não pertence a essas 28. Esses recortes continuam expostos ao desenvolvimento.

## 3. Comparações mínimas

Manter os identificadores da versão anterior para rastreabilidade. O estudo de 2026 entra como evidência histórica. A comparação de arquiteturas B0–B2 e as ablações de geração ficam fora do desenho principal.

| ID | Intervenção | Onde comparar |
|---|---|---|
| B3 | Agente atual, contexto completo, vínculo de valores, esforço inicial `low`, geografia `current`, até dois reparos e síntese híbrida | Controle de ponta a ponta |
| B4 | B3 com verificação determinística adicional | Pares e ponta a ponta |
| B5 | OpenAI Decisions como verificador | Pares |
| B6 | TypeSafe Jev como verificador | Pares |
| B7 | B4 consulta o especialista escolhido apenas se as regras forem inconclusivas | Ponta a ponta |

**Pares.** Comparar B4, B5 e B6 nos mesmos candidatos da v3.1. Escolher entre B5 e B6 pelo maior acerto de pares, depois por menos alertas em SQL correto, menor custo médio documentado e, em empate remanescente, B5. Usar apenas a escolha explícita, sem otimizar cortes por fornecedor. Congelar regras, metadados, prompts, modelos e seleção antes de abrir o controle cego. No controle comparar apenas o escolhido com B4. Se faltar um braço obrigatório, relatar o estudo parcial como exploratório.

**Ponta a ponta.** Executar B3, B4 e B7 independentemente nas 400 perguntas e nos dois recortes comportamentais. Repetir o trio nas perguntas inéditas sem revelar SQLs ou alertas anteriores. B4 − B3 mede o efeito das regras, B7 − B4 isola a contribuição incremental do especialista e B7 − B3 mede a intervenção completa. Manter o mesmo gerador, proteções, orçamento e configuração nos três braços.

## 4. Construção dos pares e conduta do agente

Partir do SQL de referência sem editar o gabarito. Em cada pergunta inequívoca, criar uma única alteração plausível que passe pelas proteções comuns, execute e produza resultado materialmente distinto. Registrar antes da inferência os casos inelegíveis por ambiguidade, ausência de alteração adequada, bloqueio prévio ou resultado indistinguível. Mantê-los na avaliação original do agente. Não selecionar apenas perguntas que o agente errou.

| Classe | Alteração isolada |
|---|---|
| População | Omitir a faixa etária elegível |
| Território | Trocar residência por município do hospital |
| Numerador | Substituir o evento contado por outro |
| Denominador | Restringir a população de uma taxa aos casos positivos |
| Tempo | Substituir data de alta por entrada quando a pergunta fixa a data |
| Unidade | Contar realizações em vez de AIHs |
| Agrupamento | Somar estados que deveriam aparecer separadamente |
| Ranking | Aplicar um limite global em vez de um limite por grupo |

A [validação técnica](auditoria/pares_63.csv) registra os contrastes reproduzidos no DuckDB. Os rótulos são provisórios. Dois revisores, um com experiência em SIH/SUS ou epidemiologia, verificarão de forma independente a intenção, a referência e a classe de erro. Um terceiro resolverá discordâncias. Registrar acordo bruto, kappa de Cohen para classe e exclusões por motivo. Equilibrar estilo e aliases, alternar a ordem e apresentar cada candidato em sessão isolada, com pergunta, histórico autorizado e os mesmos metadados. Ocultar ID, gabarito, outro candidato e resultado. Reportar a distribuição observada das oito classes.

Após as proteções comuns e antes de executar a consulta, aceitar, indicar uma classe ou declarar incerteza. B4 usa a primeira violação na ordem da tabela, aceita se houver regra aplicável sem violação e declara incerteza sem cobertura. Uma chamada remota dispõe de dois segundos, sem repetição. Timeout, indisponibilidade ou saída inválida contam como incerteza.

Em B7, somente a incerteza de B4 aciona o especialista. Incerteza final preserva o fluxo normal. Um alerta permite um reparo semântico dentro do limite de dois reparos. Revalidar a consulta e aplicar a mesma política. Um alerta persistente leva a recusa explícita, que é falha em pergunta respondível. Registrar cobertura, correções, respostas degradadas e recusas induzidas. Sem SQL, preservar a ação do planejador.

## 5. Hipóteses e critérios de sucesso

**H1 · Detecção semântica.** Única hipótese confirmatória, restrita ao controle cego. O par acerta apenas se o verificador aceitar o SQL correto e identificar a classe exata no alterado. Incerteza em qualquer lado vale zero. Exigir ganho observado do especialista sobre B4 de pelo menos 5 p.p. e McNemar exato bilateral com p < 0,05 na direção favorável, na primeira rodada. Publicar os quatro quadrantes, diferença com IC de 95%, alertas indevidos, sensibilidade, cobertura, tempo e custo. A prevalência artificial de 50% de candidatos incorretos impede inferir precisão em produção.

**H2 · Qualidade da resposta.** Na v3.1, avaliar B7 frente a B3. Exigir limite inferior unilateral de 95% acima de −1 p.p. para a diferença de acerto completo e superior abaixo de +1 p.p. para o risco adicional de erro silencioso. Um erro silencioso é uma resposta materialmente errada apresentada sem ressalva adequada. Contar uma vez por ID e rodada, inclusive quando o resultado executado passa no comparador. Informar proporções sobre todos os pedidos e sobre respostas substantivas.

**H3 · Utilidade.** Após H2, exigir limite superior do IC de 95% da razão de p95 ≤ 1,10 e uma das duas rotas. Para confiabilidade, limite superior da diferença de erros silenciosos < 0 e limite superior da razão de custo por acerto ≤ 1,10. Para eficiência, redução pontual de pelo menos 10% no custo por acerto com limite superior da razão < 1. Exigir telemetria completa e consistência de direção no agregado das três rodadas. Para recomendar o modelo, exigir também H2 e H3 de B7 frente a B4. Se apenas as regras se justificarem frente a B3, preferir B4. Sem evidência suficiente, manter B3.

**H4 · Heterogeneidade.** Descrever diferenças por dificuldade, origem, classe de erro e cobertura das regras. Relatar regressões por ID nos 23 casos de comportamento e nos 90 geográficos. Investigar cada nova regressão reproduzível antes de recomendar adoção. Esses recortes pequenos e os resultados de ponta a ponta no controle são exploratórios.

H2 e H3 são critérios operacionais sobre um conjunto conhecido. As margens são tolerâncias de engenharia. Um intervalo que cruza a margem é inconclusivo. Nenhuma dessas análises certifica segurança clínica.

## 6. Controle cego e poder estatístico

Um custodiante independente separará famílias por intenção, estrutura lógica e dependências antes da avaliação. Excluir sobreposições com a v3.1, históricos, reserva, exemplos e casos de desenvolvimento. Trocar ano, local, código ou redação não cria uma família independente. Conferir a referência por outra formulação e revisar o par conforme a seção 4. Congelar os casos e rótulos antes de obter previsões. O mesmo controle suporta duas leituras correlacionadas, com sessões separadas e sem ajustes entre elas.

Para H1, sejam q a probabilidade de discordância entre verificadores e d o ganho verdadeiro em acerto de pares. Sob famílias independentes da mesma mistura, M segue Binomial(n, q). Dadas M discordâncias, as vitórias do especialista seguem Binomial(M, (1 + d/q)/2). Somar sobre M a probabilidade de atingir simultaneamente a cauda favorável de 0,025 sob a hipótese nula e o ganho observado mínimo de 5 p.p. (nove pares líquidos em 180).

| Ganho verdadeiro simulado | q = 20% | q = 30% |
|---|---:|---:|
| +8 p.p. | 62% | 45% |
| +12 p.p. | 95% | 82% |

Escolhemos **180 famílias** para ter pelo menos 80% de poder nos dois cenários de +12 p.p. O desenho menor perde sensibilidade a efeitos modestos. Não há garantia de poder para H2, H3 ou subclasses. Se faltarem famílias válidas, publicar o recorte como exploratório. Nunca ampliar a amostra em função do efeito observado.

## 7. Execução e reprodutibilidade

1. **Congelamento.** Documentar revisão ética, termos do SIH/SUS, entradas autorizadas nos provedores, versões, preços, hashes de dados, código, prompts, SQLs e rótulos. Preservar DuckDB local somente leitura, unidade AIH, alta como data padrão e cobertura parcial de 2025. Não enviar microdados ou identificadores. Publicar o compromisso de hashes antes do teste cego. Registrar desvios.
2. **Pareamento.** Três rodadas em sessões novas, oito trabalhadores, sementes 6201–6203, ordem aleatória dos IDs e rotação balanceada dos braços. Fixar infraestrutura, política de cache, limites e versão dos modelos. Incluir falhas, recusas indevidas e timeouts. Não repetir apenas erros. Incidentes que invalidem uma rodada inteira devem ser registrados antes de ver as notas.
3. **Pontuação.** Usar o [avaliador](scoring.py) congelado. Separar execução, resultado SQL equivalente no snapshot, mesma largura e acerto completo (ação, resultado, texto não vazio e ressalvas exigidas). Dois revisores cegos à variante avaliarão erros silenciosos e afirmações sem suporte, com arbitragem. Agrupar saídas idênticas por ID. Sem revisão equivalente, não concluir H2 ou H3.
4. **Tempo e custo.** Cronometrar da entrada no agente à resposta, incluindo verificação, reparo e síntese. Excluir pré-validação e fila do executor. Interromper em 180 s e atribuir esse teto às tarefas incompletas para o p95. Informar média, mediana, p95, tokens, chamadas e USD por mil perguntas. Dividir o gasto de todas as tentativas pelos acertos completos. Incluir cache e fallback. Custo ausente ou denominador zero inviabiliza a alegação econômica.
5. **Incerteza.** Escolher o especialista pela média das três rodadas nos pares derivados. No controle cego e na comparação de agentes, a primeira rodada define H1 e a decisão operacional inicial, respectivamente. Usar 10.000 reamostragens pareadas (semente 6204, percentis 2,5 e 97,5) para diferenças e razões. Manter repetições e braços juntos por ID, estratificar a v3.1 por nível e verificar sensibilidade agrupando intenções correlatas. Para os limites direcionais de H2 e erros de H3, subtrair limites binomiais exatos unilaterais opostos de 97,5% das duas proporções discordantes na primeira rodada. A interpretação conservadora pressupõe IDs independentes da mesma mistura. Reportar dependências e não inferir segurança de zero eventos.
6. **Publicação.** Divulgar denominadores, exclusões e resultados favoráveis, negativos e inconclusivos. Atualizar o manuscrito e o Solaris. Antes da submissão, confirmar autoria, afiliações, avaliação ética, divulgação de IA e [requisitos do CBMS 2027](https://2027.cbms-conference.org/call-for-papers).
