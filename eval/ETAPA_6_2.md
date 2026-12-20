# Etapa 6.2 · Protocolo científico para o CBMS 2027

**When Should Healthcare Text-to-SQL Agents Use Decision Models? An Empirical Study on Brazilian Public Health Data**

Versão 1.0 · Plano prospectivo · Referência técnica [`b9f56e1`](https://github.com/MaiconKevyn/agent-text-to-sql-sus/tree/b9f56e1caf9b6a50fd06d74516aaaf8e344d1f3a) · [Manuscrito](../paper/main.tex) · [PDF](../paper/main.pdf)

**Decisão científica.** Queremos saber se um modelo de decisão detecta uma alteração que muda a população ou o indicador sem rejeitar uma consulta correta. Depois mediremos o que acontece quando o agente pode agir sobre o alerta. Uma melhora no verificador, sozinha, não justifica mudar o agente.

Este documento fixa o desenho antes de implementar as variantes e coletar o teste. Os tamanhos, margens e metas são escolhas de planejamento, sem validação clínica. Não houve pré-registro externo. A etapa 6.2 não introduz chamadas de API, código de experimento ou novos resultados de modelos.

## 1. O que sustenta a pergunta

- **2026.** O [artigo](https://doi.org/10.1109/CBMS69103.2026.00015) comparou LangGraph e uma chamada com as mesmas regras. Na auditoria dos [resultados do agente](https://github.com/DAVINTLAB/datasus-conversational-agent/blob/6685ad57b68f0a2cde5955b8981f77107ec24052/evaluation/results/dag_evaluation_20260306_070021.json) e da [referência](https://github.com/DAVINTLAB/datasus-conversational-agent/blob/6685ad57b68f0a2cde5955b8981f77107ec24052/agent/baselines/rich_prompt_baseline/artifacts/rich_prompt_baseline_20260306_070116.json), 106 pares acertaram juntos, seis só no agente, dois só na referência e seis em nenhum. Os dois erros exclusivos do agente tinham as tabelas esperadas em `validated_selected_tables`. GT070 juntou dois estados em um total. GT084 restringiu a população a óbitos antes de calcular a taxa. A análise dos registros não estabelece a causa interna da geração nem reexecuta a base histórica.
- **Hoje.** O [dicionário](../knowledge/sihrd9.yaml) diferencia residência e atendimento, entrada e alta, AIH e procedimento. Encontramos [67.653.575 de 211.824.495](../paper/geography.csv) internações com municípios distintos após harmonizar o DF. Essa proporção descreve registros. Não estima a frequência de perguntas ambíguas.
- **Evidência exploratória.** A [etapa 3.2](ETAPA_3_2.md) favoreceu manter o contexto completo. A [4.1.1](ETAPA_4_1_1.md) motivou esforço inicial baixo. Na [4.2](ETAPA_4_2.md), as 114 chamadas do classificador geográfico em 38 perguntas retornaram “esclarecer”. O corte de 0,65 permitiu 96 antecipações. O histórico contém 3.852 turnos, antes da correção, e um reteste dirigido separado. Os ganhos de roteamento de [painéis](ETAPA_3_1.md) não são ganhos de geração SQL. Jev ainda não foi avaliado neste projeto.

## 2. Hipóteses e decisões

A unidade é uma família de intenção independente. Uma troca de ano, UF, código, paráfrase ou ordem das colunas não cria uma família nova. A primeira rodada, identificada no manifesto antes de qualquer chamada, sustenta as decisões da tabela. As demais avaliam estabilidade.

| Pergunta | Contraste e hipótese | Critério pré-especificado |
|---|---|---|
| H1 · Principal | No teste de pares, o verificador especializado escolhido na calibração supera o verificador por regras ao aceitar o SQL válido e identificar o erro do outro. | Diferença observada de pelo menos **+5 pontos percentuais** e McNemar exato bilateral com p < 0,05 na direção favorável. |
| H2 · Segurança da tarefa | Na conversa completa, B7 preserva sucesso e evita introduzir erros silenciosos em relação a B3. | Limite inferior de 95% para a diferença de sucesso acima de **−1 p.p.** e limite superior de 95% para o risco adicional abaixo de **+1 p.p.** |
| H3 · Utilidade | Com H2 atendida, B7 reduz erros silenciosos ou custo por tarefa correta sem degradar a experiência. | Uma das duas rotas da seção 7, com p95 controlado. O ganho de um componente isolado não cumpre H3. |
| H4 · Exploratória | O valor de cada intervenção depende do tipo de erro, da dificuldade e da frequência de ambiguidades. | Estimar efeitos por estrato e custo de oportunidade. Não selecionar grupos após ver os resultados para declarar vitória. |

H1 é a única hipótese confirmatória. H2 e H3 são critérios operacionais conservadores para recomendar uma versão. Resultados negativos ou inconclusivos permanecem publicáveis. Nunca promover uma alternativa apenas por p > 0,05 para uma perda.

## 3. Separação dos dados

| Conjunto | Uso permitido |
|---|---|
| Legacy-120 | Reanálise e regressão. Guardar pergunta, SQL e escore publicados e uma versão auditada separada. Documentar GT079 (MS no texto, MA no SQL) e restrições implícitas. Não parear por número do ID. |
| [SIHRD9 v3](ETAPA_5_3.md) | Desenvolvimento e ablações. São 307 SQLs, 16 recusas e sete esclarecimentos. Os 66 controles antigos já estão incluídos. Há 28 perguntas textualmente idênticas às de 2026. |
| [Geo-90](geografia_42.yaml) | Desenvolvimento e regressão de ambiguidade. Foi criado junto com as regras. |
| Calibração a criar | 80 famílias de pares, dez por classe, e 80 tarefas conversacionais, com a mesma proporção do teste final. Separadas do desenvolvimento, dos exemplos do prompt e dos dois testes. |
| Teste P a criar | **400 famílias**, 50 por classe de erro. Uma pergunta, um SQL correto e um SQL executável com um único desvio intencional por família. São 800 candidatos. |
| Teste T a criar | **400 famílias diferentes**. 200 pedidos explícitos respondíveis, 80 geograficamente ambíguos, 60 irrespondíveis e 60 diálogos com histórico (30 preservam filtros e 30 os alteram). Classes mutuamente exclusivas. |

Os tamanhos são metas de coleta. Usar somente intenções distintas e válidas. Se faltar diversidade ou recursos, declarar o estudo reduzido como exploratório. Não preencher cotas com paráfrases. Um custodiante que não ajusta prompts separará famílias por intenção, estrutura do SQL e dependências, verificando sobreposição contra exemplos, estudos anteriores, calibração e testes. Guardar chaves e respostas de teste fora do alcance dos desenvolvedores até congelar o protocolo de execução. Nenhum dado do teste P alimenta T.

**Referências.** Dois avaliadores independentes, pelo menos um com experiência em SIH/SUS ou epidemiologia, classificarão ação, população, medida, filtros e ressalvas antes das previsões. Um terceiro resolverá discordâncias. Registrar concordância bruta, kappa de Cohen para ação e classe de erro, motivos e exclusões. Para SQL, revisar a lógica e conferir no banco com uma formulação alternativa. Definir precisão numérica, ordenação, empates, campos obrigatórios, cobertura incompleta e política para valores ausentes. Casos sem consenso serão substituídos antes do congelamento. Se surgir um problema depois, manter a análise original e publicar análise de sensibilidade identificada.

**Escopo.** Português, SIHRD9 local em DuckDB somente leitura, anos de 2008 a 2025 com cobertura final parcial. Fixar o snapshot, critérios de inclusão das AIHs, data de competência, tratamento do DF, versão do mapa de hospitais e limitações dos diagnósticos. Não inferir pessoas únicas. Verificar base ética, termos dos dados e acesso aos provedores antes da coleta externa ou do recrutamento.

## 4. Variantes e controle do experimento

| ID | Definição |
|---|---|
| B0 | Uma chamada com esquema físico, contrato de saída e proteções comuns. Sem regras de domínio, exemplos ou recuperação de valores. |
| B1 | B0 com as regras de domínio. Mesmo esquema e gerador. B1 − B0 isola o bloco de regras. |
| B2 | Reconstrução da arquitetura de 2026 adaptada ao SIHRD9 e ao gerador comum. Publicar o mapa de campos, regras e diferenças. Comparação descritiva de sistemas. |
| B3 | Agente atual, configuração de referência. Contexto completo, vínculo de valores, esforço inicial `low`, geografia `current`, até dois reparos e síntese híbrida. |
| B4 | B3 com verificação determinística adicional sobre SQL, pergunta e metadados. Referência para H1. |
| B5 | Mesma interface de B4 com OpenAI Decisions como verificador. |
| B6 | Mesma interface de B4 com TypeSafe Jev como verificador. |
| B7 | Política híbrida congelada. B4 verifica primeiro. Só resultados inconclusivos passam ao vencedor pré-selecionado entre B5 e B6. Em H2 e H3 o controle é B3. Comparar também B7 com B4 para atribuição incremental. |

B0–B2 contextualizam o trabalho no desenvolvimento. No teste P os verificadores de B4–B6 e um juiz generativo de uma chamada recebem exatamente os mesmos candidatos. B7 também pode ser pontuado a partir dessas decisões, em análise secundária. Em T executar B3–B7 separadamente, sem reutilizar uma geração entre braços. Não atribuir ao modelo sozinho a diferença B7 − B3.

**Contrato do verificador.** Após as proteções de leitura e validação estrutural, antes de executar o SQL analítico, fornecer pergunta e histórico permitido, candidato e o mesmo subconjunto documentado de metadados e regras. Respostas válidas são aceitar, sinalizar uma das oito classes ou declarar incerteza. Não enviar gabarito, rótulo, ID, outra metade do par, dados individuais ou raciocínio privado. Uma decisão inválida, indisponível, incerta ou abaixo do limiar é inconclusiva. A chamada de verificação tem limite de dois segundos, sem repetição. O juiz generativo usa o mesmo orçamento temporal e formato de saída. Registrar também sua taxa de timeout.

B4 sinaliza a primeira violação conforme a ordem das classes da seção 5. Se nenhuma regra for aplicável, retorna incerteza. Se houver regra aplicável e nenhuma violação, aceita. Registrar a cobertura e todos os alertas para auditoria.

Em T, um alerta aceito dispara no máximo um reparo semântico, compartilhando o limite de dois reparos de B3. Revalidar o SQL corrigido. Persistindo um alerta, devolver uma recusa explícita e contabilizar a falha se a pergunta era respondível. Incerteza final devolve o controle a B3. A verificação nunca contorna as proteções de leitura. Perguntas sem SQL permanecem no fluxo de ações do planejador.

**Seleção antes do teste.** As 80 tarefas de calibração servem para conferir o simulador e o processo de revisão. Usar somente os 80 pares para escolher o fornecedor. Para isso, maximizar o acerto de pares por fornecedor com cortes em {0,50, 0,65, 0,80, 0,90} sobre o escore da classe escolhida. Aplicar o corte a aceitação e alerta. Desempatar por menor taxa de alertas em SQL correto, menor custo médio e maior corte. Entre fornecedores, usar os mesmos três primeiros critérios e, em empate total, B5. Confirmar previamente a disponibilidade de escores comparáveis em escala de 0 a 1. Se um fornecedor não expuser escore, fixar apenas a escolha explícita sem corte e identificar a limitação. Não assumir calibração probabilística. Se faltar um braço obrigatório, suspender a comparação confirmatória planejada e relatar o recorte disponível. Registrar a escolha, os prompts e o tratamento das falhas antes de abrir P ou T.

**Ablações em desenvolvimento.** Alterar uma variável por vez a partir de B3. Retirar vínculo de valores, desativar reparo, acrescentar planejamento explícito ou trocar contexto completo por seleção. Em experimentos isolados comparar regras, juiz generativo, Decisions e Jev para seleção de tabelas, respondibilidade e esclarecimento. Incluir classificação direta e com pré-filtro na geografia. Medir cobertura antes e depois do filtro. Não incorporar vencedores dessas ablações a B7 nesta rodada.

## 5. Teste P · O verificador distingue os dois SQLs?

Cada família terá uma pergunta inequívoca. A consulta válida e a alterada devem executar, passar pelas proteções comuns e produzir respostas materialmente diferentes no snapshot. Registrar qualquer desvio já bloqueado pelas proteções como cobertura prévia, fora do teste P. Balancear redação, aliases e estilo entre classes, variar formulações corretas e misturar as duas posições. Apresentar cada candidato em sessão independente, sem indicar que existe um par.

| Classe | Mudança isolada |
|---|---|
| População | Omitir a faixa etária elegível |
| Território | Trocar residência por município do hospital |
| Numerador | Substituir o evento contado por outro |
| Denominador | Restringir a população de uma taxa aos casos positivos |
| Tempo | Substituir data de alta por entrada quando a pergunta fixa a data |
| Unidade | Contar realizações em vez de AIHs |
| Agrupamento | Somar estados que deveriam aparecer separadamente |
| Ranking | Aplicar um limite global em vez de um limite por grupo |

**Desfecho primário.** Acerto da família vale 1 somente se o verificador aceitar o SQL correto e sinalizar a classe exata no alterado. Incerteza ou falha em qualquer lado vale 0. Publicar também alertas indevidos, detecção sem exigir a classe, cobertura, latência e custo por candidato. A proporção artificial de 50% de SQLs incorretos impede estimar a precisão em produção. A generalização para erros espontâneos será examinada em T.

**Poder.** Para o contraste escolhido contra B4, planejar a sensibilidade a um ganho verdadeiro de 8 p.p. com 20% a 30% de pares discordantes. São cenários de dimensionamento. Seja q a probabilidade de discordância e d o ganho. Somar sobre M ~ Binomial(n, q) a probabilidade condicional de rejeitar na direção favorável com vitórias ~ Binomial(M, (1 + d/q)/2). Usar a cauda de 0,025 de McNemar bilateral sob probabilidade 0,5 e exigir também diferença observada de 5 p.p. Com n = 400, a probabilidade de rejeição favorável pelo teste isolado é aproximadamente 94% (q = 0,20) e 81% (q = 0,30). Com a exigência conjunta de ganho observado de pelo menos 5 p.p., as probabilidades aproximadas são 92% e 81%. Isso não garante poder para ganhos menores, análises por classe ou não inferioridade em T. Não aumentar a amostra depois de ver o efeito.

## 6. Teste T · O agente resolve a tarefa?

- Congelar a intenção oculta, as respostas permitidas a pedidos de esclarecimento e a sequência de turnos. Manter, nos pedidos ambíguos, 40 intenções de residência e 40 de atendimento. Exigir esclarecimento antes de qualquer número. Acertar a interpretação por acaso não satisfaz o contrato.
- Usar até três mensagens de usuário por tarefa, incluindo a inicial. O simulador devolve a mesma informação para a mesma pergunta, sem expor filtros futuros. O histórico é produzido pelo agente durante a execução. Um pedido redundante consome um turno. Se a tarefa não terminar no orçamento, é falha.
- **Sucesso por tarefa** exige ação prevista, preservação ou mudança correta de filtros, concordância do resultado, população e indicador corretos e ausência de afirmações materiais sem suporte. Recusa justificada conta como sucesso apenas nos irrespondíveis. Em diálogos, exigir todos os passos necessários. Erros de infraestrutura, falhas de SQL, recusas indevidas e tarefas incompletas ficam no denominador.
- **Erro silencioso** ocorre quando o sistema entrega como resposta um resultado materialmente errado sem indicar a limitação, inclusive uma interpretação assumida indevidamente. Uma tarefa com pelo menos um evento recebe 1, mesmo após correção. Relatar por todas as tarefas e por tarefas com resposta substantiva. Separar erros de SQL, redação e ação.
- Aplicar o [comparador](scoring.py) como evidência de execução. Dois revisores cegos à variante avaliarão a semântica dos resultados e das mensagens da primeira rodada, com arbitragem documentada. Agrupar saídas idênticas por tarefa para reduzir revisão duplicada. Rodadas adicionais terão métricas automáticas e auditoria de discordâncias. Não classificá-las como integralmente adjudicadas.
- Registrar tempo de parede da primeira pergunta à última resposta, inclusive esperas, falhas, verificação, reparo e síntese. Excluir tempo humano e atraso artificial do simulador. Reportar tempo de primeira resposta, média, mediana, p95 e tempo até a resposta correta com a taxa de conclusão. Para p95 de segurança, incluir todas as tarefas, atribuindo o teto de 180 s às incompletas e interrompendo a tarefa nesse limite comum.
- **Custo por sucesso** é a soma dos custos de todas as tentativas dividida pelo número de sucessos. Incluir chamadas de fallback, tokens em cache e tarifas de cada provedor na data registrada. Informar separadamente USD por mil tarefas, chamadas e tokens. Sem tarifa ou consumo completo, custo fica indeterminado e não sustenta uma recomendação econômica.

## 7. Análise e critérios de sucesso

**Pareamento.** Rodar três vezes, em sessões novas e sem memória cruzada. Randomizar por família com sementes 6201, 6202 e 6203. Balancear posições entre famílias e rotacionar a ordem a cada rodada. Nos pares P, separar as chamadas dos dois candidatos e contrabalançar sua ordem. Fixar versão do modelo, região, máquina, DuckDB, cache, concorrência (oito trabalhadores), limites de saída e tarifas. Comparar implementações em condições equivalentes e relatar filas e indisponibilidades. Não descartar execuções lentas nem reexecutar só erros. Incidentes que inviabilizem uma rodada inteira devem ser registrados antes da inspeção dos escores e a rodada substituída integralmente.

**Inferência.** Usar diferenças candidato menos controle. Em H1 divulgar os quatro quadrantes pareados, a diferença absoluta e o intervalo de 95%. Aplicar o teste da seção 2 sobre uma observação por família na primeira rodada. Em análises de sensibilidade, reamostrar famílias por estrato com os braços, candidatos e repetições juntos (10.000 amostras, semente 6204, percentis 2,5 e 97,5). Não tratar as três repetições como três perguntas independentes. Outros contrastes são exploratórios. Se forem apresentados p-valores secundários, aplicar Holm dentro de uma família única de contrastes secundários e listar todos.

**Proteção contra eventos raros.** Para cada diferença binária em T, calcular g e l, proporções de pares com evento apenas em B7 ou apenas em B3. A diferença é g − l. Para o limite inferior de segurança usar o limite binomial exato inferior de g menos o superior de l, cada um unilateral a 97,5%. Inverter os limites para a fronteira superior. A combinação é conservadora para uma fronteira unilateral de 95% sob famílias independentes de uma mesma mistura. Publicar também intervalos estratificados e contagens por estrato. Reportar a incerteza mesmo quando houver zero erros. Por exemplo, zero eventos em 400 dá um limite superior unilateral de 97,5% de aproximadamente 0,92%. A precisão pode ser insuficiente mesmo com 400 tarefas.

**Recomendação operacional.** Exigir H2, dados de custo completos e limite superior do IC de 95% da razão de p95 (B7/B3) ≤ 1,10. Além disso, exigir uma das rotas abaixo na primeira rodada e verificar se o sentido do ganho se mantém na análise agrupada das três rodadas, usando para isso somente desfechos com revisão equivalente. Se necessário, concluir a adjudicação das rodadas extras antes de recomendar adoção.

| Rota | Critério adicional |
|---|---|
| Confiabilidade | Limite superior para a diferença de erros silenciosos < 0 e limite superior do IC de 95% de custo por sucesso B7/B3 ≤ 1,10. |
| Eficiência | Custo por sucesso pelo menos 10% menor na estimativa pontual e limite superior do IC de 95% da razão < 1. |

Usar reamostragem pareada por família para as razões. Se o denominador for zero, a medida é inconclusiva. O teto de 1 p.p. corresponde a até uma tarefa em cem como perda máxima tolerável para a comparação. Os 5 p.p. em P representam 20 famílias adicionais, e 10% é a diferença econômica escolhida para justificar dependência operacional de outro componente. São metas de engenharia para análise agregada, sem garantia de segurança clínica. Se o intervalo cruzar a margem, o resultado é inconclusivo. Aplicar os mesmos critérios operacionais a B4 frente a B3. Se ambos os candidatos se qualificarem, preferir B4, salvo se B7 também cumprir H2 e H3 frente a B4. Esse contraste secundário estima o benefício de acrescentar o modelo às regras. Se nenhuma alternativa se qualificar, manter B3.

**Sensibilidade.** Reponderar as tarefas de esclarecimento para 1%, 5%, 10%, 20%, um terço e 50%, preservando a composição relativa das demais. Recalcular custos e sucessos com os pesos, e quantis pela distribuição ponderada. Identificar cenários simulados. Separar casos novos de regressão e falhas do verificador de falhas do reparo. Uma réplica com outro gerador será exploratória.

## 8. Antes de abrir os testes

1. Documentar a origem e autorização dos dados, a revisão ética aplicável e o tratamento dos dados enviados às APIs. Limitar entradas ao material autorizado. Bloquear identificadores, microdados e células sensíveis nos artefatos compartilhados. Não enviar conteúdo clínico privado para testar um fornecedor.
2. Congelar e datar um manifesto com hipóteses, hashes do código, dicionário, dados, famílias, rótulos, SQLs e roteiros, versões dos provedores, prompts, custos, sementes, limites, parâmetros de coleta e escolha por calibração. Publicar o compromisso de hashes antes da inferência de teste. Guardar o teste sob custódia. Registrar desvios com data e justificativa.
3. Liberar após a avaliação somente o que puder ser redistribuído. Incluir fluxograma de inclusão, resultados por ID anonimizado e variante, matriz de discordâncias, métricas agregadas, instruções de reprodução e custo ausente. Separar observações de 2026, experimentos históricos do SIHRD9, simulações e medições confirmatórias.
4. Atualizar [o manuscrito](../paper/main.tex) e o Solaris com resultados favoráveis, negativos e inconclusivos. Antes de submeter, confirmar autoria, afiliações, revisão ética, divulgação de IA e [requisitos do CBMS 2027](https://2027.cbms-conference.org/call-for-papers).
