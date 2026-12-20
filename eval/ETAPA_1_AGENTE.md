# Etapa 1 do agente para o CBMS 2027

Queremos melhorar o agente apresentado ao CBMS 2026 para que a consulta preserve a população, o período e a granularidade pedidos em português. A avaliação de 2026 é uma referência histórica. A base, o gerador e as perguntas mudaram. A comparação abaixo usa os planos iniciais do [painel de triagem](TRIAGEM_NOVA.md) anterior à intervenção.

## Comportamento no chat e no terminal

- **Diagnóstico principal.** O [agente](../src/agent.py) orienta o gerador a agrupar alternativas e aplicar os filtros comuns aos dois ramos. A [verificação local](../src/filters.py) substitui, por exemplo, `LIKE '[IJ]%'` por dois prefixos ligados por `OR` quando a pergunta confirma as letras. Um intervalo explícito de categorias usa os três primeiros caracteres. Assim K93 inclui K939 e exclui K940. Um código completo como J18.9 vira J189. Alternativas ausentes e precedência suspeita nos padrões reconhecidos acionam reparo.
- **Intervalos.** A verificação distingue limites de idade e permanência. Quando a pergunta e um único predicado identificam campo e valor, corrige a inclusão do extremo. “Zero ou superior a 20 dias” inclui 0 e 21 e exclui 20. Para alta no mesmo dia da entrada ou no seguinte, a segunda revisão substitui o teste simples de permanência pelas datas quando o pedido é inequívoco.
- **Geografia.** Uma [escolha curta](../src/geography.py) após o esclarecimento completa a pergunta para vincular valores, planejar, validar e sintetizar. O SQL precisa usar `MUNIC_RES` ou `MUNIC_MOV` conforme a escolha. A confirmação de hospital não pede uma linha por município. Uma troca simples de ano recupera o pedido com ano único no histórico e confere filtros explícitos de igualdade para município, UF e diagnóstico. Uma pergunta nova não recebe essa expansão.

As regras examinam a árvore SQL do DuckDB. A validação de segurança precede os ajustes e volta a ser aplicada no banco. O SQL exibido é o executado. Alertas seguem o limite existente de reparos do agente. O chat mantém o modo geográfico atual e a geração inicial com contexto completo e esforço `low`. A etapa não ativa o Decisions para revisar consultas.

## Primeira reexecução local em `164f24d`

Reutilizamos as 180 perguntas sintéticas em três rodadas, com 360 consultas diretas e 180 continuações roteirizadas. O [replay](replay_filtros_agente.py) confere os arquivos originais, passa os planos do Luna pelo agente e compara o resultado escalar e a perspectiva geográfica com as referências congeladas. O gabarito fica fora das decisões. Desativamos geração, reparo remoto e síntese.

| Resultado original | Correto após execução | Reparo pendente | Erro sem alerta |
|---|---:|---:|---:|
| 498 corretos | 498 | 0 | 0 |
| 42 incorretos | 15 | 26 | 1 |

Os 15 resultados recuperados incluem dez limites de permanência e cinco filtros CID, três de prefixos e dois de categorias. Dos 26 planos sinalizados, 13 agrupavam indevidamente por município. Os demais envolviam alternativas, limites de CID ou datas. O erro sem alerta aplicou o caráter de urgência apenas ao ramo dos óbitos, deixando o ramo de uso de UTI fora dessa restrição.

## Segunda revisão local

Partimos do agente em `164f24d`. Fixamos os 23 turnos de interesse antes de reexecutar os 540 planos. O [código](../src/filters.py) decide com base no pedido, na escolha territorial e na árvore SQL. Não recebe identificadores do painel nem as respostas esperadas.

- **Agregação na UF.** Para pedidos escalares após esclarecimento, exigimos filtro de UF e agrupamento apenas geográfico. Recalculamos a única medida solicitada sobre as internações. Preservamos os filtros e a junção territorial. Isso evita dar o mesmo peso a percentuais de municípios de tamanhos diferentes. Mantemos pedidos de ranking ou divisão municipal. Um limite próprio ou uma condição de grupo ambígua impede a correção automática.
- **CID.** Para alternativas de prefixo com faixa etária comum explícita, verificamos as letras, a idade e o escopo dos filtros antes de reagrupar. Uma classe de letras em `LIKE` precisa coincidir com a lista pedida. Para uma faixa que termina em 99, verificamos o limite inferior do mesmo campo antes de substituir o falso sucessor textual, como `N100`, pela comparação inclusiva nos três primeiros caracteres.
- **Calendário.** Se o pedido é de alta no dia da entrada ou no seguinte e o único teste de permanência é `DIAS_PERM <= 1`, conferimos o período e usamos `date_diff('day', DT_INTER, DT_SAIDA) IN (0,1)`. Uma pergunta sobre permanência registrada mantém o campo original.

| Resultado nos mesmos planos | Antes | Depois |
|---|---:|---:|
| Concordância SQL e perspectiva | 513/540 (95,00%) | 536/540 (99,26%) |
| Reparo pendente | 26 | 3 |
| Resultado incorreto sem alerta | 1 | 1 |

Os 23 ganhos vieram de 19 perguntas distintas. Os 513 acertos anteriores foram preservados. A classificação abaixo identifica a intervenção principal em cada turno. Em `f25_6` também se aplica a regra anterior de limite estrito. R1, R2 e R3 indicam as rodadas originais.

| Correção | Turnos | Perguntas e rodadas |
|---|---:|---|
| Contagem na UF | 5 | `f21_2` R2, `f25_4` R2 e R3, `f25_6` R1, `f28_5` R3 |
| Percentual na UF | 7 | `f22_6` R2 e R3, `f24_5` R2 e R3, `f27_5` R2, `f29_6` R1, `f30_4` R2 |
| Média na UF | 1 | `f23_5` R3 |
| Dois prefixos e filtros comuns | 5 | `f03_1` R1, `f04_1` R2, `f07_1` R3, `f17_1` R1 e R2 |
| Três prefixos | 1 | `f18_5` R1 |
| Categoria final da CID | 2 | `f03_5` R3, `f26_5` R3 |
| Intervalo entre datas | 2 | `f02_3` R2, `f02_6` R1 |

**Quatro casos reservados.** Os planos com `OR FALSE` em `f24_1`, `f25_1` e `f30_1` continuam sinalizados. O filtro de urgência aplicado a apenas um ramo em `f18_6` continua sem alerta. Todos são da primeira rodada. Nenhum recebe crédito. Os 400 SQLs de referência da v3.2 passaram pelas verificações sem alteração.

O painel orientou o desenvolvimento. A reexecução mede concordância dos resultados SQL nos planos arquivados, sem nova geração, reparo remoto ou avaliação da resposta textual. Os ganhos se sobrepõem aos das políticas de triagem. O efeito em perguntas inéditas, a latência e o custo do agente completo permanecem em aberto.

## Reprodução sem API

Os [testes de regressão](testa_filtros_agente.py) usam dados sintéticos e simulam o gerador, o reparo e a síntese. O segundo comando requer o extrato SIHRD9 e os planos privados da coleta original em `eval/results/triagem_nova/rodada_local`. Não recria a coleta.

```bash
.venv/bin/python -m unittest eval.testa_filtros_agente
.venv/bin/python -m eval.replay_filtros_agente
```
