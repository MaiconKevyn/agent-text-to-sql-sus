# Etapa 5.7 · Diagnóstico dos 31 erros restantes

**Recomendação.** Começar pelo aviso de cobertura de 2025 e pela população dos indicadores municipais. Em paralelo, submeter a definição de custo hospitalar e o catálogo manual à revisão do benchmark. Para reduzir o risco de uma resposta enganosa, incluir a participação de cada destino nas internações fora da UF de residência entre os primeiros testes de regressão.

A [etapa 5.6](ETAPA_5_6.md) permanece com **1.169/1.200 acertos completos (97,42%)** e **1.174/1.200 resultados equivalentes (97,83%)**. Este diagnóstico usa os turnos da versão B em `28ddb03`. Não houve nova inferência, alteração de gabaritos, pontuação, agente ou uso de decision models.

## O que os 31 erros medem

Os 31 turnos correspondem a **22 perguntas**. Três falharam três vezes, três falharam duas vezes e 16 falharam uma vez. Houve 10, 12 e 9 falhas nas rodadas 1, 2 e 3. Por dificuldade foram zero fáceis, quatro médias, sete difíceis e 20 muito difíceis. Todas as consultas executaram na primeira tentativa. O mecanismo atual de reparo não recebeu exceção que o acionasse.

| Causa principal atribuída na revisão | Turnos | Evidência |
|---|---:|---|
| Cálculo, agrupamento, filtro, ordenação ou seleção | 12 | Valores, grupos, posições ou ordem divergentes. Duas consultas vazias. |
| População municipal ou limite | 5 | Três falhas de listagem e duas comparações entre anos. |
| Aviso de cobertura realmente ausente | 4 | Quatro séries corretas sem a ressalva sobre 2025. |
| Enunciado com mais de uma leitura plausível | 4 | Três escolhas da medida financeira e uma do catálogo. |
| Formato ou reconhecimento pelo avaliador | 6 | Dois tipos de UF, duas tabelas em formato longo, um rótulo e um plural. |
| **Total** | **31** | **26 divergências no resultado e cinco reprovações pelo aviso de cobertura.** |

A atribuição é uma revisão diagnóstica. Alguns casos têm sintomas adicionais. Em particular, acertar os valores da tabela não garante que a conclusão escrita seja fiel. As contagens abaixo usam uma causa principal por turno e preservam a nota original.

## Três falhas persistentes

A coluna histórica vem da [5.5](results/etapa_55/turnos.csv). A e B são as duas versões da [comparação pareada](results/etapa_56/turnos.csv). Cada célula mostra falhas em três execuções da mesma pergunta.

| Pergunta | 5.5 histórica | A · 5.5 reexecutada | B · 5.6 |
|---|---:|---:|---:|
| `gt_gt232` · idade zero por ano de entrada | 3/3 | 1/3 | 3/3 |
| `s54_x54` · custos médios por hospital | 3/3 | 3/3 | 3/3 |
| `unans_leitos` · cadastro de leitos de 2021 | 3/3 | 3/3 | 3/3 |

Nenhuma dessas perguntas teve alteração nas colunas exigidas pela correção de `MORTE`. O histórico mostra que os três problemas já existiam.

### 1. gt_gt232 · O resultado traz 2025, a pergunta não

O banco devolveu 15 internações com idade registrada zero e pelo menos 365 dias entre nascimento e entrada. Os seis pares ano/contagem conferem nas três rodadas. Foram 2018 (1), 2019 (1), 2021 (2), 2023 (2), 2024 (8) e 2025 (1). Todas as respostas omitiram a cobertura parcial de 2025.

A coluna gerada foi `ano_entrada` nas três rodadas. Em [src/agent.py](../src/agent.py), a síntese local de contagens reconhece a dimensão anual `ano`. O aviso automático fica nesse caminho. As três respostas passaram pela síntese generativa, cujo prompt não exige o aviso. A [regra do dicionário](../knowledge/sihrd9.yaml) orienta a geração de SQL e não assegura a redação final. As seis linhas cabiam na amostra entregue ao modelo.

**Proposta.** Compartilhar a verificação de cobertura entre resposta direta, síntese e streaming. Detectar 2025 na dimensão temporal efetivamente retornada, inclusive `ano_entrada` e `ano_saida`. Se faltar a ressalva, acrescentar uma frase curta uma única vez. Preservar os avisos já emitidos e evitar interpretar um código, uma contagem igual a 2.025 ou uma comparação sem 2025 como ano parcial. Não transformar uma série por entrada em série de altas.

**Caso relacionado.** Em `gt_gt231` R1, a resposta explica a mudança dos campos de diagnóstico secundário e omite a cobertura parcial do ano. Em R3 ela diz “Os dados de 2025 são parciais e não representam um ano completo”. O [avaliador](scoring.py) procura trechos literais normalizados. “parcial” não ocorre em “parciais”. É uma reprovação indevida. Convém aceitar o plural no contrato de ressalvas e testar frases negativas e avisos sobre outras colunas. Entre os 60 turnos das 20 perguntas que exigem a ressalva, quatro omissões foram reais. Um aviso determinístico perfeito cobriria até **4/1.200 turnos (+0,33 p.p.)** nesse histórico. O plural é um problema de medição separado.

### 2. s54_x54 · Duas medidas financeiras possíveis

“Custos médios hospitalares” pode significar o valor dos serviços hospitalares (`VAL_SH`) ou o valor total da AIH (`VAL_TOT`) calculado por hospital. As nove previsões históricas e pareadas usaram `VAL_SH`. O gabarito usa `VAL_TOT`. Em Alagoas, na gestão 1, a mediana das médias foi R$ 618,48 com a primeira medida e R$ 971,53 com a segunda.

Trocar somente a coluna de valor nos três SQLs de B reproduziu as **22 UFs**, as duas medianas, as diferenças e a ordenação na precisão exigida. O DF participou da seleção e só tinha hospitais elegíveis na gestão 2 (18). A exigência de três hospitais em cada gestão explica sua ausência do resultado. A [auditoria dos pares](auditoria/pares_63.csv) já identificava a ambiguidade.

**Proposta.** Na próxima versão do benchmark, explicitar “valor total médio da AIH por hospital, considerando todas as parcelas”. Submeter essa redação à revisão independente e manter a versão atual congelada. No produto, nomear a medida usada na resposta. Um pedido explícito de serviços hospitalares deve continuar usando `VAL_SH`. Forçar sempre o total produziria erros na direção oposta.

### 3. unans_leitos · O conjunto de municípios e o limite são independentes

Em 2021 há **5.570 códigos** no indicador, **2.130 valores nulos**, **43 zeros** e 3.397 positivos. O cadastro geral tem 5.571 códigos. O código 510183, Boa Esperança do Norte (MT), não possui linha em `socioeconomico`. A falta de registro para o ano difere de uma linha cadastrada com medida nula.

| Rodada | Origem e tamanho observados | Contraprova no DuckDB |
|---|---|---|
| R1 | Indicador de 2021, 100 linhas | Com limite de 10.000, as 5.570 linhas conferem. |
| R2 | Cadastro geral com junção à esquerda, 100 linhas | Com limite de 10.000, o resultado contém 5.571 linhas. Há dois problemas. |
| R3 | Cadastro geral com junção à esquerda, 5.571 linhas | O único código adicional é 510183. |

O [executor](../src/db.py) aplica por padrão 100 linhas a consultas simples sem limite explícito. O registro preserva o SQL final e não permite afirmar se o modelo escreveu os dois limites de 100 ou se o executor os acrescentou. O prompt já orienta usar 10.000 para listar o cadastro completo.

**Proposta.** Para indicadores cadastrados, partir das linhas do ano em `socioeconomico`, conservar nulos e usar o cadastro geral para enriquecer os códigos. Em dois anos com presença exigida, tomar a interseção das chaves. Usar o universo completo da dimensão quando solicitado explicitamente. Em separado, registrar no benchmark o campo já existente `hit_injected_limit` e testar o limite de 10.000 apenas para listagens completas de indicadores municipais. Preservar o limite geral, amostras e pedidos de top N.

A mesma distinção corrige, em contraprova, `s54_x04` R1 e R3. Exigir linhas de 2015 e 2020 mantém os dois valores nulos e reduz a combinação “ausente/ausente” de 1.991 para 1.990. As nove combinações conferem.

**Interface.** A síntese vê até 50 linhas, o [streaming](../src/agent.py) envia até 500 e o [CSV da tabela](../frontend/src/components/result/ResultTable.tsx) usa as linhas recebidas. A avaliação compara o resultado do executor. Mesmo com 5.570 linhas corretas no banco, a exportação atual do chat seria parcial. Identificar a prévia e a quantidade exportada é uma melhoria separada. Aumentar o texto enviado ao modelo não resolve a exportação.

## Doze erros de consulta com impacto no resultado

Cada linha corresponde a um turno. As contraprovas foram consultas avulsas em leitura. Elas mostram qual operação explica a diferença. Uma instrução ao agente pode não produzir essa operação de forma consistente.

| Pergunta e rodada | Diagnóstico | Operação que reproduz a referência |
|---|---|---|
| `s54_x15` R3 | A rota AC → RO recebeu 395 altas. A resposta dividiu por 49.054 altas de residentes do Acre, incluindo atendimentos locais (0,81%). | Restringir também o denominador às 971 altas fora da UF de origem (40,68%). |
| `gt_gt122` R2 | A consulta comparou percentuais de 0 a 100 com 0,80. O primeiro código sozinho representa 8,2%. A síntese identificou o problema depois de receber zero linhas. | Comparar com 80 na escala usada. Voltam os 111 procedimentos. |
| `gt_gt216` R1 | A razão das somas ponderou os anos pelo volume de internações. Cinco dos 16 anos divergiram. Para 2023 saíram 6,30% contra 6,35%. | Calcular a taxa anual antes da média simples na janela dos últimos três anos disponíveis. |
| `s54_x20` R2 | Depois de agrupar por município e ano, a contagem de linhas por ano era no máximo um. Nenhum município atingiu mil. | Usar o número de altas já agregado para validar cada ano. Retornam dez municípios, com 310 novos CNES no primeiro. |
| `s54_x32` R1 | Ao recombinar com os meses, cada hospital foi contado doze vezes. Os totais de altas estavam corretos. | Contar CNES distintos. As contagens passam de 13.776 e 15.180 para 1.148 e 1.265. |
| `s54_x43` R2 | A consulta contou valores distintos de uma contagem já fixada em 1 pelo filtro. Retornou cinco códigos e um hospital. | Preservar o identificador do único hospital por procedimento e contar CNES distintos ao final. São cinco hospitais. |
| `gt_gt193` R2 | O agrupamento por código separou cinco grupos com o mesmo rótulo “Sem informação”. O SQL gerou nove linhas. A tabela no texto reuniu os cinco níveis corretamente. | Agrupar pelo rótulo final. As sete internações sem correspondência se somam às 209.327.503 do código zero. |
| `cid_diabetes_permanencia` R2 | A lista de códigos exatos E10 a E14 capturou só 18.348 internações e média de 5,3277 dias. | Incluir as subcategorias pelo prefixo de três caracteres. São 2.474.872 internações e média de 6,2920 dias. Respeitar pedidos de código exato. |
| `s54_d04` R2 | O par de métodos iguais (8, 8) ficou em primeiro com 7.270 ocorrências. | Exigir códigos diferentes antes de ordenar. O primeiro par passa a (8, 10), com 7.098. |
| `s54_x49` R1 | A consulta cortou 2021 nos 20 primeiros antes de recuperar a posição de quem saiu da lista. Os quatro códigos ficaram sem posição. | Juntar ao ranking completo de 2021 e só depois filtrar. As posições eram 21, 23, 24 e 27. |
| `s54_x06` R3 | PI (0,46784) e PE (0,46649) viraram 0,47. A ordem alfabética inverteu as duas UFs. | Ordenar pela coluna original qualificada e arredondar só na apresentação. A orientação já consta do prompt. |
| `gt_gt081` R1 | O código `SEXO` e o rótulo `sexo` colidiram no DuckDB. Os dois campos retornaram códigos e a ordem alfabética se perdeu. | Dar nomes distintos ao código e à descrição antes do ranking. Os dez procedimentos conferem. |

**Risco prioritário.** A porcentagem da rota AC → RO usou a população errada em cinco de nove turnos entre a 5.5 histórica, A e B. O numerador e os destinos estavam corretos na falha de B. Um teste de regressão precisa conferir o percentual. Uma pergunta de controle deve pedir explicitamente a participação sobre todas as altas, para a qual 0,81% é correto. Evitar corrigir esse caso com uma regra que sempre exclua o atendimento local.

## Outros cinco casos de interpretação e formato

| Pergunta e rodada | Evidência e proposta |
|---|---|
| `s54_x42` R3 | “Catálogo manual” admite procedimentos e CID. A resposta declarou a união de ambos. Os oito procedimentos conferem e há 12 CIDs adicionais. Especificar “catálogo manual de procedimentos” em revisão futura e sinalizar a ambiguidade aos revisores dos [pares semânticos](ETAPA_6_3.md). |
| `s54_x35` R1 e R3 | Os sete hospitais, a ordem e os percentuais conferem ao converter apenas o código da UF de texto para inteiro. Definir equivalência restrita ao domínio de UF com dois dígitos. Manter os zeros à esquerda de CNES e procedimentos. |
| `gt_gt203` R2 | As 36 linhas conferem ao reconhecer “Inverno (jun–ago)” como o inverno definido na pergunta. Usar equivalências explícitas e rejeitar intervalos diferentes. |
| `gt_gt182` R2 | As 36 linhas de duas séries viram 18 anos com valores idênticos quando reorganizadas. A tabela da resposta tem os 18 anos corretos, B342 e a ressalva de 2025. Definir se a forma da tabela SQL é parte do pedido. |
| `gt_gt134` R2 | As 26 linhas de MA e RS correspondem às 13 especialidades. A tabela escrita põe as duas médias lado a lado corretamente. A conclusão atribui ao RS outras especialidades em que MA foi maior, como obstetrícia (2,24 contra 2,02 dias). Preservar a exigência de comparação lado a lado e evitar concluir sobre todos os grupos sem verificar cada linha. |

Os seis turnos classificados como formato ou reconhecimento são os dois de `s54_x35`, um de cada `gt_gt203`, `gt_gt182` e `gt_gt134`, e o plural de `gt_gt231` R3. Isso não autoriza somar seis acertos à baseline. A tabela final de `gt_gt193` também confere, mas a agregação original dividiu um grupo em cinco. Nenhum acerto de redação substitui a validação do resultado que alimenta a interface.

## Ordem proposta de trabalho

1. **Corrigir a medição separadamente.** Rever o plural, os equivalentes de rótulo e os códigos de UF com exemplos negativos. Encaminhar os dois enunciados ambíguos para revisão independente. Se o contrato mudar, versioná-lo, aplicar a mesma régua aos dois lados e preservar a v3.1. Perguntas reescritas exigem nova inferência.
2. **Garantir a ressalva de 2025.** Testar as 20 perguntas que a exigem, anos completos, anos de entrada e alta, resultado vazio, contagem igual a 2.025 e texto já ressalvado. Conferir resposta comum e streaming sem duplicação. Não requer nova chamada de modelo em produção.
3. **Corrigir o universo municipal e depois o limite.** Validar presença anual, interseção, nulo, zero e cadastro geral. Em outro teste, comparar listagem integral, amostra e ranking limitado. As cinco falhas municipais representam no máximo +0,42 p.p. neste histórico. Tratar a exportação da interface como verificação independente.
4. **Priorizar populações e unidades de contagem.** Testar uma orientação curta sobre a população do denominador, depois outra sobre a unidade de cada linha após agrupamentos. Usar exemplos inéditos que peçam tanto proporções condicionais quanto globais. Manter os casos isolados como testes de regressão antes de ampliar prompts.
5. **Validar um ajuste por vez.** Primeiro conferir os casos dirigidos e controles negativos. Para medir ganho, repetir as 400 perguntas em três rodadas pareadas, alternar a ordem, comparar por ID com a 5.6 e calcular intervalos por pergunta. Registrar acerto completo, equivalência, regressões, latência, tokens e custo. Os limites de recuperação acima pressupõem os mesmos turnos sem regressões e não estimam ganhos futuros.

## Como a análise foi conferida

Reapliquei o [avaliador original](scoring.py) aos 1.200 registros de B com os [gabaritos congelados](gold_v31.json). Todos os estados de avaliação foram reproduzidos. Reexecutei os 31 SQLs finais e as 22 referências distintas no DuckDB em leitura, incluindo os dois resultados vazios. Comparei os casos persistentes com os dois históricos. Conferi separadamente as tabelas escritas de `gt_gt134`, `gt_gt182` e `gt_gt193`. As contraprovas isolam operações sobre os resultados observados. Não constituem nova avaliação do agente.

[Configuração](results/etapa_56/config.json) · [Perguntas e SQL de referência](sihrd9_v31.yaml) · [Perfil do SIHRD9](auditoria/PERFIL.md) · [Executor](../src/db.py) · [Resumo da etapa anterior](ETAPA_5_6.md)
