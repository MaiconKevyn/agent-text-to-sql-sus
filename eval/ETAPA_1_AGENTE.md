# Etapa 1 do agente para o CBMS 2027

Queremos melhorar o agente apresentado ao CBMS 2026 para que a consulta preserve a população, o período e a granularidade pedidos em português. A avaliação de 2026 é uma referência histórica. A base, o gerador e as perguntas mudaram. A comparação abaixo usa os planos iniciais do [painel de triagem](TRIAGEM_NOVA.md) anterior à intervenção.

## Comportamento no chat e no terminal

- **Diagnóstico principal.** O [agente](../src/agent.py) orienta o gerador a agrupar alternativas e aplicar os filtros comuns aos dois ramos. A [verificação local](../src/filters.py) substitui, por exemplo, `LIKE '[IJ]%'` por dois prefixos ligados por `OR` quando a pergunta confirma as letras. Um intervalo explícito de categorias usa os três primeiros caracteres. Assim K93 inclui K939 e exclui K940. Um código completo como J18.9 vira J189. Alternativas ausentes e precedência suspeita nos padrões reconhecidos acionam reparo.
- **Intervalos.** A verificação distingue limites de idade e permanência. Quando a pergunta e um único predicado identificam campo e valor, corrige a inclusão do extremo. “Zero ou superior a 20 dias” inclui 0 e 21 e exclui 20. Usar apenas permanência para inferir a alta no mesmo dia da entrada ou no seguinte exige reparo.
- **Geografia.** Uma [escolha curta](../src/geography.py) após o esclarecimento completa a pergunta para vincular valores, planejar, validar e sintetizar. O SQL precisa usar `MUNIC_RES` ou `MUNIC_MOV` conforme a escolha. A confirmação de hospital não pede uma linha por município. Uma troca simples de ano recupera o pedido com ano único no histórico e confere filtros explícitos de igualdade para município, UF e diagnóstico. Uma pergunta nova não recebe essa expansão.

As regras examinam a árvore SQL do DuckDB. A validação de segurança precede os ajustes e volta a ser aplicada no banco. O SQL exibido é o executado. Alertas seguem o limite existente de reparos do agente. O chat mantém o modo geográfico atual e a geração inicial com contexto completo e esforço `low`. A etapa não ativa o Decisions para revisar consultas.

## Reexecução local de desenvolvimento

Reutilizamos as 180 perguntas sintéticas em três rodadas, com 360 consultas diretas e 180 continuações roteirizadas. O [replay](replay_filtros_agente.py) confere os arquivos originais, passa os planos do Luna pelo agente e compara o resultado escalar e a perspectiva geográfica com as referências congeladas. O gabarito fica fora das decisões. Desativamos geração, reparo remoto e síntese.

| Resultado original | Correto após execução | Reparo pendente | Erro sem alerta |
|---|---:|---:|---:|
| 498 corretos | 498 | 0 | 0 |
| 42 incorretos | 15 | 26 | 1 |

Os 15 resultados recuperados incluem dez limites de permanência e cinco filtros CID, três de prefixos e dois de categorias. Dos 26 planos sinalizados, 13 agrupavam indevidamente por município. Os demais envolviam alternativas, limites de CID ou datas. O erro sem alerta aplicou o caráter de urgência apenas ao ramo dos óbitos, deixando o ramo de uso de UTI fora dessa restrição.

Este painel orientou as correções. Os 26 reparos pendentes continuam sem crédito. Não se devem somar os ganhos aos das políticas de triagem, pois os planos se sobrepõem. Faltam medições em perguntas inéditas para estimar acerto de ponta a ponta, custo e latência. A comparação que interessa para o artigo é quanto um modelo de decisão acrescenta ao agente já corrigido.

## Reprodução sem API

Os [testes de regressão](testa_filtros_agente.py) usam dados sintéticos e simulam o gerador, o reparo e a síntese. O segundo comando requer o extrato SIHRD9 e os planos privados da coleta original em `eval/results/triagem_nova/rodada_local`. Não recria a coleta.

```bash
.venv/bin/python -m unittest eval.testa_filtros_agente
.venv/bin/python -m eval.replay_filtros_agente
```
