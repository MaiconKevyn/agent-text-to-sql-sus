# CBMS 2027 · Em quais decisões o agente melhora?

Na [ablação com diagnóstico do Decisions](DIAGNOSTICO_LUNA.md), quatro políticas compartilharam 1.200 respostas iniciais novas (400 perguntas × 3 rodadas). O agente original e a seleção estrutural passaram em 1.187 turnos. Com a seleção do Decisions, o Luna passou em 1.186 com ou sem o parecer. As duas revisões perderam o mesmo acerto e não corrigiram os dois erros selecionados, ambos da mesma pergunta. Mantivemos o chat inalterado.

**26/12/2026** · [Ablação do agente Luna na v3.2](ABLACAO_LUNA.md). Três variantes, 400 perguntas e três rodadas por variante. Decisions encaminhou cinco divergências para revisão e nenhuma das 126 revisões em B e C mudou a nota final.

**Objetivo geral.** Melhorar o agente submetido ao CBMS 2026 para responder em português sobre o SIH/SUS, preservando a população, o período e a granularidade pedidos. Identificar em que etapa consultar um modelo de decisão reduz erros relevantes, espera ou custo por resposta correta, preservando o recorte solicitado e evitando interrupções indevidas.

**Pergunta de pesquisa.** Com o mesmo gerador, banco e proteções, o que o usuário ganha quando uma decisão específica passa do fluxo atual ou de uma regra local para uma política que também consulta um modelo?

Esta síntese de 20/12/2026 organiza a contribuição do artigo após os experimentos de desenvolvimento. O [protocolo 6.2](ETAPA_6_2.md) continua sendo a referência para hipóteses, seleção e critérios. A mudança de ênfase é retrospectiva. Não redefine H1 após observar os erros.

## Três decisões com evidências diferentes

| Decisão | Comparação pertinente | O que observamos | O que ainda falta |
|---|---|---|---|
| [Qual ação de painel executar?](ETAPA_3_1.md) | Gerador estruturado versus Decisions com retorno ao gerador | No controle de 60 pedidos × 3, ambos acertaram 180/180 rotas. A mediana do roteamento caiu de 1,314 para 0,269 s e o custo estimado caiu 64%. Houve 27 retornos, que corrigiram nove escolhas erradas. | Medir se o painel entregue satisfaz o pedido. Tempo de roteamento não é tempo de criação do painel. |
| [É preciso perguntar residência ou atendimento?](GEO_CORRIGIDA.md) | Planejador, filtro corrigido e mesmo filtro com confirmação | Na [avaliação original](ETAPA_4_2.md), a confirmação reduziu as antecipações indevidas de 15 para seis. Na repetição, ambas tiveram zero em 993 turnos. Após a escolha, 538/662 respostas passaram. Confirmar acrescentou 0,57 s à mediana de 218 diálogos comuns, sem ganho conclusivo de acerto. | Validar o filtro em perguntas inéditas e testar se o gerador preserva a população e o período em cada ramo do SQL. |
| [O SQL precisa de reparo?](REVISAO_PAREADA.md) | Original, revisão neutra e revisão com diagnóstico, sem recusa automática | Em 1.862 turnos, revisar corrigiu 21 erros e perdeu quatro acertos. Com diagnóstico foram 19 e quatro, respectivamente. O parecer ganhou sete e perdeu nove frente à revisão neutra. No [teste anterior](REPARO_FILTROS.md), recusar por alerta persistente teria bloqueado 99 acertos. | Testar em perguntas inéditas quando vale revisar e como preservar as ressalvas obrigatórias na síntese. |

As três linhas têm perguntas, populações e desfechos diferentes. O roteamento é evidência auxiliar sobre uma decisão fechada. Esclarecimento e verificação mostram dois riscos do agente de consulta. Uma pergunta desnecessária interrompe a análise. Um reparo desnecessário pode mudar uma resposta correta. Não somar as amostras nem comparar latências entre etapas.

## Objetivos mensuráveis

1. **Localizar o efeito.** Em cada ponto, contar quantos casos chegam à decisão, qual ação muda e quantos casos elegíveis ficam de fora. Comparar o agente atual com regras e depois isolar o acréscimo do modelo com as mesmas regras.
2. **Medir a resposta entregue.** Acompanhar acerto completo, concordância do resultado SQL, erros silenciosos, pedidos de esclarecimento, recusas e preservação de filtros. Mostrar separadamente quantos erros viraram acertos e quantos acertos foram degradados. Uma classificação correta não garante um reparo correto.
3. **Medir utilidade operacional.** Verificar mediana, p95 e custo por acerto, incluindo retornos ao gerador e reparos. Preservar as margens de qualidade e os critérios H2 e H3. Se somente as regras se justificarem, preferir as regras. Se nenhuma intervenção passar, manter o agente atual.

## Da seleção de revisões à correção do agente

**Seleção com orçamento igual** · Na [reanálise das revisões neutras](SELECAO_REVISAO.md), o Decisions selecionou seis erros recuperados em 124 revisões e as regras com preenchimento selecionaram três. Nenhum dos dois perdeu acertos. Somente um ganho local veio de um alerta, também recuperado pelo Decisions. A diferença de +0,16 p.p. teve IC de 95% de −0,16 a +0,54. Com quatro revisões os dois recuperaram um erro cada.

**Custo da [triagem híbrida](SELECAO_HIBRIDA.md)** · Consultar o Decisions nos 529 SQLs inconclusivos recuperou as mesmas três respostas das regras e elevou o custo estimado de US$ 0,033 para US$ 0,105. Uma regra estrutural criada em perguntas conhecidas selecionou dois erros recuperados sem Decisions e quatro com ele. A diferença foi inconclusiva. A triagem estrutural com Decisions custou US$ 0,195 conhecidos e perdeu duas oportunidades de correção frente à triagem completa de US$ 0,322.

**Transferência para [perguntas sintéticas novas](TRIAGEM_NOVA.md)** · Congelamos os seis seletores antes da coleta em 30 famílias de seis cenários. Nos 540 turnos, a triagem estrutural com Decisions recuperou 16 respostas e a mesma regra sem o modelo recuperou oito, ambas sem perdas. A diferença de +1,48 p.p. teve IC de 95% de +0,37 a +2,59 por família. Os oito ganhos adicionais envolveram dois recortes de CID. O teste não substitui o controle independente de H1.

**[Etapa 1 do agente](ETAPA_1_AGENTE.md)** · A primeira revisão recuperou 15 dos 42 erros originais. A segunda corrigiu mais 23 em 19 perguntas, preservando os 513 acertos anteriores. Dos 540 planos históricos, 536 concordaram com o resultado e a perspectiva de referência, três ficaram pendentes de reparo e um passou com erro. Este painel é de desenvolvimento. A contribuição incremental do Decisions sobre o agente corrigido exige perguntas inéditas. A recusa do protocolo 6.2 continua separada.

**Confirmação e limites.** Os [372 pares](ETAPA_6_6.md) servem para testar o reconhecimento de erros controlados. A concordância de revisores automáticos não substitui a arbitragem humana. A H1 permanece a única hipótese confirmatória planejada, sobre 180 famílias inéditas. O teste do agente continua separado, com três rodadas pareadas na v3.1 e recortes comportamentais. B3 é o fluxo atual, B4 adiciona regras e B7 acrescenta o especialista escolhido. B7 menos B4 mede a contribuição incremental do modelo. B7 menos B3 mede a intervenção completa. A v3.2 deste replay não substitui essa comparação.

**Escopo editorial.** As comparações de geradores justificam o controle experimental. Os pares ajudam a diagnosticar falhas. O resultado central é a consequência de mudar uma decisão do agente para a pessoa que consulta o SIH/SUS. Uma nova comparação de fornecedores só se justifica se responder a essa pergunta.
