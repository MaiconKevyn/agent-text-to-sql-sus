# Seleção de revisões em 180 perguntas novas

A **triagem estrutural com Decisions corrigiu 16 dos 42 erros e preservou os 498 acertos**. O Luna passou de 92,22% para 95,19% de acerto em três rodadas. A triagem e a revisão acrescentaram US$ 0,11294 ao custo estimado de geração, chegando a US$ 0,35843 pelos 540 turnos.

Com as mesmas regras estruturais e sem o Decisions, o Luna recuperou oito respostas. A diferença pareada foi de oito ganhos e nenhuma perda (+1,48 ponto percentual, IC de 95% de +0,37 a +2,59). Foram ganhos de 4, 2 e 2 turnos por rodada. Todos os oito ocorreram em dois dos seis perfis de população. É um resultado exploratório com políticas congeladas. O chat continua inalterado.

## Resultados nos 540 turnos

| Política | Consultas ao Decisions | Revisões | Erros selecionados | SQLs alterados | Corrigiu | Piorou | Acertos finais | Taxa |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 0 | 0 | 0 | 0 | 0 | 0 | 498 | 92,22% |
| Regras | 0 | 124 | 12 | 10 | 8 | 0 | 506 | 93,70% |
| Confirmar violações | 6 | 124 | 8 | 6 | 4 | 0 | 502 | 92,96% |
| Consultar nos inconclusivos | 0 | 124 | 12 | 10 | 8 | 0 | 506 | 93,70% |
| Estrutura sem Decisions | 0 | 124 | 13 | 10 | 8 | 0 | 506 | 93,70% |
| Estrutura com Decisions | 470 | 124 | 19 | 21 | 16 | 0 | 514 | 95,19% |
| Decisions em todos | 540 | 124 | 14 | 15 | 11 | 0 | 509 | 94,26% |

### Ganhos / perdas por conjunto e rodada

| Política | Diretas (360) | Geográficas (180) | Rodada 1 | Rodada 2 | Rodada 3 |
|---|---:|---:|---:|---:|---:|
| Regras | 5 / 0 | 3 / 0 | 4 / 0 | 2 / 0 | 2 / 0 |
| Confirmar violações | 1 / 0 | 3 / 0 | 3 / 0 | 0 / 0 | 1 / 0 |
| Consultar nos inconclusivos | 5 / 0 | 3 / 0 | 4 / 0 | 2 / 0 | 2 / 0 |
| Estrutura sem Decisions | 5 / 0 | 3 / 0 | 4 / 0 | 2 / 0 | 2 / 0 |
| Estrutura com Decisions | 12 / 0 | 4 / 0 | 8 / 0 | 4 / 0 | 4 / 0 |
| Decisions em todos | 8 / 0 | 3 / 0 | 6 / 0 | 2 / 0 | 3 / 0 |

## Custo estimado de API em dólares

| Política | Decisions | Revisão e síntese | Adicional | Com geração inicial | Total por mil turnos | Chamadas sem custo conhecido |
|---|---:|---:|---:|---:|---:|---:|
| Original | 0,00000 | 0,00000 | 0,00000 | 0,24548 | 0,45460 | 0 |
| Regras | 0,00000 | 0,03535 | 0,03535 | 0,28083 | 0,52006 | 0 |
| Confirmar violações | 0,00109 | 0,03421 | 0,03530 | 0,28079 | 0,51997 | 0 |
| Consultar nos inconclusivos | 0,00000 | 0,03535 | 0,03535 | 0,28083 | 0,52006 | 0 |
| Estrutura sem Decisions | 0,00000 | 0,03573 | 0,03573 | 0,28121 | 0,52076 | 0 |
| Estrutura com Decisions | 0,07610 | 0,03684 | 0,11294 | 0,35843 | 0,66375 | 0 |
| Decisions em todos | 0,08587 | 0,03518 | 0,12106 | 0,36654 | 0,67878 | 0 |

As variantes compartilham a geração inicial de US$ 0,24548. A coleta fez uma única revisão para cada um dos 212 turnos selecionados por pelo menos uma política. A soma conhecida da execução compartilhada é US$ 0,39172. Todas as chamadas tiveram custo estimável.

### Comparações pareadas

| Política menos referência | Ganhos | Perdas | Diferença em p.p. | IC de 95% em p.p. |
|---|---:|---:|---:|---:|
| Regras menos Original | 8 | 0 | 1,48 | [0,56 a 2,59] |
| Confirmar violações menos Original | 4 | 0 | 0,74 | [0,19 a 1,48] |
| Consultar nos inconclusivos menos Original | 8 | 0 | 1,48 | [0,56 a 2,59] |
| Estrutura sem Decisions menos Original | 8 | 0 | 1,48 | [0,56 a 2,59] |
| Estrutura com Decisions menos Original | 16 | 0 | 2,96 | [1,67 a 4,44] |
| Decisions em todos menos Original | 11 | 0 | 2,04 | [0,93 a 3,33] |
| Estrutura com Decisions menos Estrutura sem Decisions | 8 | 0 | 1,48 | [0,37 a 2,59] |
| Consultar nos inconclusivos menos Regras | 0 | 0 | 0,00 | [0,00 a 0,00] |
| Confirmar violações menos Regras | 0 | 4 | -0,74 | [-1,67 a 0,00] |
| Estrutura com Decisions menos Regras | 8 | 0 | 1,48 | [0,37 a 2,59] |
| Estrutura com Decisions menos Decisions em todos | 5 | 0 | 0,93 | [0,19 a 1,85] |

## O que explica o resultado

- **Onde o Decisions contribuiu.** O filtro estrutural encaminhou 470 SQLs ao Decisions, que sinalizou 122. Couberam 101 alertas nas cotas, além de seis violações locais e 17 consultas de risco sem alerta. As seis violações e dez dos 101 alertas selecionados foram corrigidos. Oito ganhos excederam os do controle estrutural. Seis envolviam diagnósticos iniciados por I ou J e dois envolviam faixas de códigos K ou N. Os 16 turnos recuperados correspondem a 14 perguntas de 12 famílias.
- **Por que a triagem completa recuperou menos.** Dos 130 alertas do Decisions, 107 entraram nas cotas. As outras 17 vagas foram preenchidas sem alerta, pois as cotas são separadas por conjunto e rodada. A política híbrida recuperou os mesmos 11 acertos e mais cinco por prioridade local. Em quatro deles o Decisions classificou o SQL como correto. No quinto, o alerta ficou fora da cota na triagem completa.
- **Onde as regras bastaram.** Das seis violações locais, quatro eram de população e duas de tempo. Condicionar a revisão à confirmação do Decisions excluiu quatro reparos úteis. Não houve SQL classificado como inconclusivo pelas regras. Por isso a política de consultar só nos inconclusivos reproduziu a seleção local e seu custo.
- **O que permaneceu errado.** Depois da revisão híbrida, 25 das 26 falhas eram continuações geográficas. A família `f25` concentrou 14 falhas. Entre elas há consultas que incluem permanência de exatamente 20 dias quando a pergunta pede mais de 20. No conjunto geográfico original, 13 saídas tinham várias linhas para uma pergunta escalar. Essas contagens se sobrepõem.
- **Falha de apuração.** Em `f14_1` e `f22_1` na primeira rodada e `f30_1` na terceira, o padrão `LIKE '[IJ]%'` deixou o divisor vazio. Os três valores `NaN` interromperam o comparador. Tratamos a exceção no sumarizador após a coleta inicial, contando cada valor não finito como divergência da referência finita. Os três foram corrigidos na revisão híbrida. Nenhum gabarito, prioridade ou chamada foi alterado. As três referências iguais a zero de `f15` foram preservadas.

Todas as gerações executaram SQL. Não houve recusa, pedido de esclarecimento adicional ou falha técnica nas chamadas e revisões. Das 212 revisões distintas, 191 mantiveram a consulta e 21 propuseram mudanças que executaram. Os ganhos e perdas de concordância SQL coincidiram com os de nota completa. Os ganhos específicos em filtros de diagnóstico e as falhas concentradas na geografia limitam a transferência para outros tipos de pergunta.

## O que ficou fixo

O [protocolo](TRIAGEM_NOVA_PROTOCOLO.md), o [manifesto](results/triagem_nova/config.json), as perguntas e os critérios de pontuação foram publicados no commit `7693a4d` antes das previsões. Reutilizamos as [seis políticas de seleção](SELECAO_HIBRIDA.md) do commit `52fcf37` sem alterar prioridades, regras, sinais estruturais ou desempates. A política de confirmação consulta o Decisions apenas nas violações locais. A de inconclusivos encaminha essas violações direto ao Luna e consulta o Decisions nos casos sem cobertura. O filtro estrutural usa OR, CASE, divisões, janelas, agregados filtrados, vários SELECT ou falha de análise sintática. Quando faltam alertas, o código preenche as cotas. Quando há excesso, mantém a ordem de prioridade e o desempate por hash com semente 6204.

O [painel](perguntas_novas.py) tem 180 perguntas sintéticas de resposta escalar em português. São 30 tarefas com seis populações cada, 120 consultas diretas e 60 continuações com esclarecimento inicial roteirizado (30 por residência e 30 por hospital). As 180 perguntas são distintas após normalização e nenhuma coincide literalmente com as 603 encontradas nos YAML históricos, as 437 da avaliação anterior ou exemplos do prompt. Há reutilização de conceitos e de estruturas. Este teste não representa 180 famílias independentes, usuários reais ou o controle cego de H1.

Conferimos cada medida com duas formulações SQL no mesmo extrato SIHRD9, com 211.824.495 internações. Na geografia cruzamos códigos de UF com o cadastro de municípios. As duas formulações foram elaboradas no projeto, sem adjudicação humana independente. O comparador exige uma linha, igualdade de contagens ou a medida a duas casas decimais e permite colunas adicionais. No recorte geográfico exige também a perspectiva correta. A nota completa requer texto não vazio. Uma aprovação não garante que o texto reproduza o número ou que toda a explicação esteja correta.

A coleta usou GPT-6 Luna Standard com contexto completo, esforço inicial baixo, até dois reparos técnicos e 12 trabalhadores. Três rodadas embaralhadas produziram os mesmos candidatos para todas as variantes. As previsões de cada fase foram seladas antes da fase seguinte. Um parecer do Decisions por SQL serviu à comparação de todas as políticas. Cada uma usa e paga na estimativa apenas pelos pareceres que solicitaria. Uma revisão neutra do Luna, com esforço médio e sem diagnóstico, foi compartilhada sempre que o mesmo turno foi selecionado. O revisor não recebeu o resultado de referência. O agente reexecutou alterações no DuckDB somente leitura. SQL mantido ou falha técnica preserva a resposta inicial. Não há recusa automática depois da revisão.

O orçamento permaneceu em 124 revisões (22, 19 e 22 diretas e 13, 25 e 23 geográficas). Isso cobre 23,0% dos turnos, frente a 6,7% na [reanálise anterior](SELECAO_HIBRIDA.md). Os dois painéis diferem em composição, tamanho e fração revisada. O custo por mil é uma extrapolação na nova fração, sem computação local. A telemetria usa tokens observados e tarifas do projeto com cache. Os tempos de serviço por etapa não medem filas nem latência de produção.

Os intervalos percentis condicionais às seleções fixas usam 10.000 reamostragens das 20 famílias diretas e dez geográficas dentro de cada conjunto. As seis populações, as três rodadas e as variantes permanecem juntas. Poucas mudanças de nota podem produzir intervalos degenerados. Ausência de diferença observada não comprova equivalência.

## Reprodução e dados

[Turnos](results/triagem_nova/turnos.csv) · [Seleções](results/triagem_nova/selecao.csv) · [Métricas](results/triagem_nova/metricas.csv) · [Intervalos](results/triagem_nova/contrastes.csv) · [Tempos, tokens e custos](results/triagem_nova/recursos.csv)

O identificador interno `v32` indica a cota de perguntas diretas novas. A coluna `revised` mostra a nota da revisão compartilhada, quando existe, ou a original. O sufixo `_pick` identifica o motivo de seleção e `_call` indica quando a variante usaria o Decisions. Em `recursos.csv`, `collection` contabiliza o trabalho compartilhado. Os registros brutos não são publicados.

Recalcule os resultados públicos sem a API. Com os registros privados selados, a opção `--auditar` também recompõe as notas e confere as assinaturas dos arquivos.

```bash
.venv/bin/python -m eval.resumo_triagem_nova
```

Para uma coleta independente, use uma pasta nova. Somente a linha com `--executar` chama modelos pagos.

```bash
out="eval/results/nova_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.triagem_nova "$out" &&
.venv/bin/python -m eval.triagem_nova "$out" --executar &&
.venv/bin/python -m eval.resumo_triagem_nova "$out" --auditar
```
