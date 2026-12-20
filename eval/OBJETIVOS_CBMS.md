# CBMS 2027 · Em quais decisões o agente melhora?

**Objetivo geral.** Melhorar o agente que responde em português sobre o SIH/SUS. Identificar em que etapa consultar um modelo de decisão reduz erros relevantes, espera ou custo por resposta correta, preservando o recorte solicitado e evitando interrupções indevidas.

**Pergunta de pesquisa.** Com o mesmo gerador, banco e proteções, o que o usuário ganha quando uma decisão específica passa do fluxo atual ou de uma regra local para uma política que também consulta um modelo?

Esta síntese de 20/12/2026 organiza a contribuição do artigo após os experimentos de desenvolvimento. O [protocolo 6.2](ETAPA_6_2.md) continua sendo a referência para hipóteses, seleção e critérios. A mudança de ênfase é retrospectiva. Não redefine H1 após observar os erros.

## Três decisões com evidências diferentes

| Decisão | Comparação pertinente | O que observamos | O que ainda falta |
|---|---|---|---|
| [Qual ação de painel executar?](ETAPA_3_1.md) | Gerador estruturado versus Decisions com retorno ao gerador | No controle de 60 pedidos × 3, ambos acertaram 180/180 rotas. A mediana do roteamento caiu de 1,314 para 0,269 s e o custo estimado caiu 64%. Houve 27 retornos, que corrigiram nove escolhas erradas. | Medir se o painel entregue satisfaz o pedido. Tempo de roteamento não é tempo de criação do painel. |
| [É preciso perguntar residência ou atendimento?](GEO_CORRIGIDA.md) | Planejador, filtro corrigido e mesmo filtro com confirmação | Na [avaliação original](ETAPA_4_2.md), a confirmação reduziu as antecipações indevidas de 15 para seis. Na repetição, ambas tiveram zero em 993 turnos. Após a escolha, 538/662 respostas passaram. Confirmar acrescentou 0,57 s à mediana de 218 diálogos comuns, sem ganho conclusivo de acerto. | Validar o filtro em perguntas inéditas e testar se o gerador preserva a população e o período em cada ramo do SQL. |
| [O SQL precisa de reparo?](REPARO_FILTROS.md) | Regras locais, revisão após alertas do Decisions e recusa após alerta persistente | Na v3.2 a revisão focal acrescentou dois acertos e perdeu zero. Recusar após a nova verificação reteve apenas um ganho e perdeu 55 acertos. Nas continuações foram três ganhos e zero perdas na revisão, com 44 perdas adicionais pela recusa. | Isolar a contribuição do alerta comparando o mesmo orçamento de revisão com e sem o diagnóstico do modelo. |

As três linhas têm perguntas, populações e desfechos diferentes. O roteamento é evidência auxiliar sobre uma decisão fechada. Esclarecimento e verificação mostram dois riscos do agente de consulta. Uma pergunta desnecessária interrompe a análise. Um reparo desnecessário pode mudar uma resposta correta. Não somar as amostras nem comparar latências entre etapas.

## Objetivos mensuráveis

1. **Localizar o efeito.** Em cada ponto, contar quantos casos chegam à decisão, qual ação muda e quantos casos elegíveis ficam de fora. Comparar o agente atual com regras e depois isolar o acréscimo do modelo com as mesmas regras.
2. **Medir a resposta entregue.** Acompanhar acerto completo, concordância do resultado SQL, erros silenciosos, pedidos de esclarecimento, recusas e preservação de filtros. Mostrar separadamente quantos erros viraram acertos e quantos acertos foram degradados. Uma classificação correta não garante um reparo correto.
3. **Medir utilidade operacional.** Verificar mediana, p95 e custo por acerto, incluindo retornos ao gerador e reparos. Preservar as margens de qualidade e os critérios H2 e H3. Se somente as regras se justificarem, preferir as regras. Se nenhuma intervenção passar, manter o agente atual.

## Próximo experimento com o agente

**Prioridade após o [teste de reparo](REPARO_FILTROS.md)** · Verificar se o diagnóstico ajuda o gerador além de uma segunda leitura. Nos mesmos candidatos elegíveis, comparar uma revisão neutra com uma revisão que recebe a classe sugerida. Manter orçamento, geração original e esquema fixos. Medir ganhos, perdas e recusas em separado. A correção da dengue também foi identificável por uma regra local criada depois do erro. Validar essa regra em novas perguntas.

**Decisão de entrega** · Preservar o teste de recusa do protocolo 6.2 para a comparação planejada. A análise exploratória indica risco de bloquear respostas corretas quando o mesmo modelo repete o alerta. Avaliar separadamente uma alternativa sem recusa automática antes de considerar ativação no chat.

**Confirmação e limites.** Os [372 pares](ETAPA_6_6.md) servem para testar o reconhecimento de erros controlados. A concordância de revisores automáticos não substitui a arbitragem humana. A H1 permanece a única hipótese confirmatória planejada, sobre 180 famílias inéditas. O teste do agente continua separado, com três rodadas pareadas na v3.1 e recortes comportamentais. B3 é o fluxo atual, B4 adiciona regras e B7 acrescenta o especialista escolhido. B7 menos B4 mede a contribuição incremental do modelo. B7 menos B3 mede a intervenção completa. A v3.2 deste replay não substitui essa comparação.

**Escopo editorial.** As comparações de geradores justificam o controle experimental. Os pares ajudam a diagnosticar falhas. O resultado central é a consequência de mudar uma decisão do agente para a pessoa que consulta o SIH/SUS. Uma nova comparação de fornecedores só se justifica se responder a essa pergunta.
