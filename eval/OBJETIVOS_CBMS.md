# CBMS 2027 · Em quais decisões o agente melhora?

**Objetivo geral.** Melhorar o agente que responde em português sobre o SIH/SUS. Identificar em que etapa consultar um modelo de decisão reduz erros relevantes, espera ou custo por resposta correta, preservando o recorte solicitado e evitando interrupções indevidas.

**Pergunta de pesquisa.** Com o mesmo gerador, banco e proteções, o que o usuário ganha quando uma decisão específica passa do fluxo atual ou de uma regra local para uma política que também consulta um modelo?

Esta síntese de 20/12/2026 organiza a contribuição do artigo após os experimentos de desenvolvimento. O [protocolo 6.2](ETAPA_6_2.md) continua sendo a referência para hipóteses, seleção e critérios. A mudança de ênfase é retrospectiva. Não redefine H1 após observar os erros.

## Três decisões com evidências diferentes

| Decisão | Comparação pertinente | O que observamos | O que ainda falta |
|---|---|---|---|
| [Qual ação de painel executar?](ETAPA_3_1.md) | Gerador estruturado versus Decisions com retorno ao gerador | No controle de 60 pedidos × 3, ambos acertaram 180/180 rotas. A mediana do roteamento caiu de 1,314 para 0,269 s e o custo estimado caiu 64%. Houve 27 retornos, que corrigiram nove escolhas erradas. | Medir se o painel entregue satisfaz o pedido. Tempo de roteamento não é tempo de criação do painel. |
| [É preciso perguntar residência ou atendimento?](ETAPA_4_2.md) | Planejador atual, filtro local e mesmo filtro com confirmação | Nos 90 turnos ambíguos, medianas de 2,529, 0,009 e 0,353 s. Nos 993 turnos anteriores que exigiam SQL ou recusa, a confirmação reduziu as interrupções antecipadas das regras de 15 para seis. Todas as 114 escolhas explícitas favoreceram perguntar. A separação veio do limiar. | Repetir o experimento completo após corrigir o filtro. O reteste com cinco perguntas só cobre as regressões já conhecidas. Medir também a conclusão da tarefa depois da escolha. |
| [O SQL precisa de reparo?](REGRAS_LUNA.md) | Regras, Decisions e consulta ao modelo só sem cobertura | No reuso de 1.200 SQLs, acrescentar o modelo às regras gerou 54 falsos positivos e nenhuma detecção adicional. | Identificar uma propriedade ainda não verificada que justifique intervenção. Medir correções, degradações e recusas quando houver reparo real. |

As três linhas têm perguntas, populações e desfechos diferentes. O roteamento é evidência auxiliar sobre uma decisão fechada. Esclarecimento e verificação mostram dois riscos do agente de consulta. Uma pergunta desnecessária interrompe a análise. Um reparo desnecessário pode mudar uma resposta correta. Não somar as amostras nem comparar latências entre etapas.

## Objetivos mensuráveis

1. **Localizar o efeito.** Em cada ponto, contar quantos casos chegam à decisão, qual ação muda e quantos casos elegíveis ficam de fora. Comparar o agente atual com regras e depois isolar o acréscimo do modelo com as mesmas regras.
2. **Medir a resposta entregue.** Acompanhar acerto completo, concordância do resultado SQL, erros silenciosos, pedidos de esclarecimento, recusas e preservação de filtros. Mostrar separadamente quantos erros viraram acertos e quantos acertos foram degradados. Uma classificação correta não garante um reparo correto.
3. **Medir utilidade operacional.** Verificar mediana, p95 e custo por acerto, incluindo retornos ao gerador e reparos. Preservar as margens de qualidade e os critérios H2 e H3. Se somente as regras se justificarem, preferir as regras. Se nenhuma intervenção passar, manter o agente atual.

## Próximo experimento com o agente

**Prioridade imediata.** Repetir o esclarecimento geográfico com o filtro corrigido, em três rodadas pareadas com ordem alternada. Reusar Geo-90, controles e desenvolvimento históricos para comparar com a avaliação anterior sem misturar denominadores. Congelar antes uma extensão separada de dois turnos para os pedidos ambíguos, com escolha de perspectiva e referência independente. Medir o tempo até a resposta útil, excluindo o tempo humano, e conferir filtros e perspectiva após a continuação. Essa extensão é uma proposta nova.

**Verificação SQL em desenvolvimento.** O teste atual encerrou a revisão de denominadores ao reconhecer uma data ou um território. Antes de pedir reparos, experimentar uma escolha restrita sobre um único ponto pendente. Por exemplo, em uma taxa de saídas interestaduais, identificar se a população do divisor inclui atendimentos na própria UF. Separar exemplos de desenvolvimento e intenções inéditas. Comparar a mesma pergunta binária com uma regra local e registrar ocorrências em que o modelo preserva ou piora a decisão. Manter o verificador fora do chat até demonstrar utilidade.

**Confirmação e limites.** Os [372 pares](ETAPA_6_6.md) servem para testar o reconhecimento de erros controlados. A concordância de revisores automáticos não substitui a arbitragem humana. A H1 permanece a única hipótese confirmatória planejada, sobre 180 famílias inéditas. O teste do agente continua separado, com três rodadas pareadas na v3.1 e recortes comportamentais. B3 é o fluxo atual, B4 adiciona regras e B7 acrescenta o especialista escolhido. B7 menos B4 mede a contribuição incremental do modelo. B7 menos B3 mede a intervenção completa. A v3.2 deste replay não substitui essa comparação.

**Escopo editorial.** As comparações de geradores justificam o controle experimental. Os pares ajudam a diagnosticar falhas. O resultado central é a consequência de mudar uma decisão do agente para a pessoa que consulta o SIH/SUS. Uma nova comparação de fornecedores só se justifica se responder a essa pergunta.
