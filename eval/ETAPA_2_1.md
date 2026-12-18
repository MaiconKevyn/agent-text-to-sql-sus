# Etapa 2.1 · Comparação pareada no SIHRD9

**A etapa 2.1 melhorou a acurácia nas três rodadas. A meta de velocidade ficou em aberto e o custo por acerto subiu 3,86%.** Manter a execução 9 como referência histórica e preservar as medições pareadas como ponto de comparação para novos testes. Nenhum decision model foi introduzido.

[Rodadas](results/etapa_21/rodadas.csv) · [272 perguntas](results/etapa_21/casos.csv) · [1.632 turnos](results/etapa_21/turnos.csv) · [Etapas](results/etapa_21/etapas.csv) · [Intervalos](results/etapa_21/intervalos.csv) · [Controle](results/eval_012/resumo.md)

## Resultados com a régua original

| Indicador | A · baseline reexecutada | B · etapa 2.1 | Mudança |
|---|---:|---:|---:|
| Acertos automáticos | 765/816 (93,75%) | 791/816 (96,94%) | +3,19 p.p. |
| Resultados SQL equivalentes | 747/798 (93,61%) | 773/798 (96,87%) | +3,26 p.p. |
| Ação correta | 816/816 | 816/816 | igual |
| Recusas aprovadas | 18/18 | 18/18 | igual |
| SQL executado | 798/798 | 798/798 | igual |
| Acertos fora do prompt | 762/813 | 788/813 | +26 |
| IDs com três acertos | 249/272 | 257/272 | +8 |
| IDs com três falhas | 12/272 | 3/272 | −9 |
| Mediana | 7,812 s | 8,062 s | +3,20% |
| p95 | 20,897 s | 21,167 s | +1,29% |
| Chamadas ao modelo | 1.291 | 1.291 | igual |
| Tokens de entrada | 11.137.923 | 11.418.689 | +2,52% |
| Tokens de saída | 703.259 | 746.283 | +6,12% |
| Entrada lida do cache | 96,14% | 95,27% | −0,87 p.p. |
| Custo estimado pelas 816 respostas | US$ 0,50605 | US$ 0,54344 | +7,39% |
| Custo por 1.000 perguntas nessa mistura | US$ 0,6202 | US$ 0,6660 | +7,39% |
| Custo por 1.000 acertos | US$ 0,6615 | US$ 0,6870 | +3,86% |

Das 816 comparações, 752 passaram nas duas versões, 39 só em B, 13 só em A e 12 em nenhuma. As 51 e 25 falhas foram divergências de resultado. Das equivalências SQL, 539 em A e 467 em B usaram a mesma largura da referência. Outras 208 e 306 passaram com colunas adicionais. O ganho depende do contrato que aceita essas colunas. Nenhuma chamada ficou sem medição de custo.

**Referências históricas.** A execução 9 acertou 260/272 (95,59%) e a execução 11 acertou 250/272 (91,91%) em lotes únicos. B superou os 260 nas três rodadas. A comparação pareada usa a nova execução de A, que variou de 252 a 257 acertos. Comparar B diretamente a 260 dá +1,35 p.p. no agregado. Não havia medição de tokens na execução 9.

| Rodada | Acertos A → B | Mediana A → B | p95 A → B | USD estimados A → B |
|---|---:|---:|---:|---:|
| 1 | 257 → 262 | 7,76 → 7,04 s | 21,05 → 19,05 s | 0,1700 → 0,1904 |
| 2 | 252 → 264 | 7,66 → 8,55 s | 22,52 → 23,77 s | 0,1699 → 0,1776 |
| 3 | 256 → 265 | 8,13 → 8,69 s | 19,46 → 20,08 s | 0,1662 → 0,1754 |

O intervalo de 95% para a diferença de acurácia foi de **+0,86 a +5,88 p.p.** O ganho apareceu nas duas ordens, com 395 contra 381 acertos em AB e 396 contra 384 em BA. A mediana caiu apenas na primeira rodada. Os intervalos para mediana (−0,19 a +0,67 s) e p95 (−1,53 a +2,16 s) incluem zero. A meta de reduzir 10% na mediana não foi atingida. O custo extra estimado ficou entre US$ 0,032 e US$ 0,061 por mil perguntas.

## Onde está o tempo

Tempos por pergunta em que a etapa ocorreu. Havendo repetição, os tempos da etapa foram somados antes de calcular os percentis. A parcela do tempo divide os segundos acumulados de cada etapa pelos segundos acumulados de B.

| Etapa | Turnos em B | Mediana A → B | p95 B | Tempo de B | Custo de B |
|---|---:|---:|---:|---:|---:|
| Vínculo de valores | 816 | 0,007 → 0,007 s | 1,054 s | 2,19% | — |
| Geração de SQL e plano | 816 | 5,169 → 5,312 s | 12,794 s | 65,99% | 71,38% |
| Validação | 798 | 0,002 → 0,002 s | 1,430 s | 2,86% | — |
| Execução | 798 | 0,109 → 0,113 s | 1,364 s | 3,94% | — |
| Reparo | 5 | 7,722 → 5,878 s | 10,874 s | 0,49% | 0,99% |
| Síntese | 470 | 3,104 → 3,323 s | 9,819 s | 24,52% | 27,63% |

A geração explica US$ 0,0313 dos US$ 0,0374 adicionais. Houve 43.024 tokens de saída a mais no fluxo completo e mais gravações de cache. Entradas mais longas, geração de chaves adicionais e cache são hipóteses a separar em um experimento. A execução do SQL consumiu menos de 4% do tempo somado. O p95 dos cinco reparos é apenas descritivo.

## Revisão das perdas anteriores

Dos 12 casos que a etapa 2 havia perdido, dez passaram **3/3** em B. `gt_gt213` passou 2/3 e `gt_gt028` ficou em 0/3. No total foram 32/36 em B, contra 23/36 em A.

| Caso | Acertos A → B | Evidência |
|---|---:|---|
| Cadastro municipal | 2 → 3 | B devolveu os 5.570 municípios nas três tentativas. A entregou apenas 100 em uma delas. |
| Diagnóstico secundário | 0 → 3 | B contou 38.552.374 internações. A excluiu 111.798 em cada tentativa. |
| Distribuição de UTI | 1 → 3 | B acertou todos os grupos e percentuais usando o universo com UTI. |
| Idade média, dois rankings empatados e vencedor por especialidade | 12 → 12 | Precisão e ordem preservadas nas duas versões. |
| UF, trimestre, mês e caráter | 8 → 11 | Os resultados mantiveram mais chaves que permitem comparar as categorias. |
| Ranking de mortalidade municipal | 0 → 0 | O gabarito usa o percentual arredondado para ordenar antes de escolher a décima cidade. |

**Revisão auxiliar.** A [revisão v2.2-r1](revisao_21.yaml) aceita equivalências fechadas de mês, trimestre, UF e caráter nos quatro casos identificados antes da etapa 2.1. Em `gt_gt028` classifica pela taxa antes de arredondar. Senador José Bento (150/1.877) supera Ariranha (682/8.539), embora ambos exibam 7,99%. Aplicando essas regras igualmente às saídas salvas, 9 passa a 259, 11 a 255, A a 771/816 e B a 795/816. A conclusão de qualidade se mantém. Os números oficiais da tabela principal não mudam.

## Onde ainda falha

- **Divergências nas três tentativas.** Além de `gt_gt028`, B errou `gt_gt114` e `gt_gt220`. No primeiro, a saída separa dois códigos sem informação equivalente em 14 linhas, e a referência agrega os métodos pelo rótulo em 13. No segundo, duas tentativas agruparam ano e mês (432 linhas) e a referência pede o mês do calendário (24 linhas). A terceira divergência, com 24 linhas, também envolve rótulos.
- **Perdas de conteúdo.** Em `gt_gt153`, B exigiu óbito em duas consultas sobre preenchimento do campo. Conferi diretamente no DuckDB que 2.843.719 internações têm CID de morte preenchido e 2.843.397 delas têm MORTE. A diferença é de 322. Em `gt_gt044`, uma consulta exigiu passagem pela UTI além de custo positivo. Em `trap_municipios_validos`, uma consulta consolidou códigos de residência do DF antes de contar. Em `gt_gt124`, uma saída trocou o total anual pelo acumulado.
- **Apresentação e granularidade.** As duas perdas em `gt_gt130` incluíram a média nacional em uma linha separada. Nas duas falhas sobre partos os valores estavam corretos, mas vieram em colunas ou com rótulos no plural. Alterar o comparador para aceitar automaticamente formas diferentes poderia ocultar erros de associação entre chaves e totais.

## Validações complementares

- Passaram 43 testes locais, Ruff (F e E9), `pip check` e `git diff --check`. O TestClient do Starlette ainda emite um aviso de depreciação.
- [Controle 12](results/eval_012/resumo.md) com 12/12 e nenhuma alteração na reavaliação offline. Continuidade com 3/3.
- [Streaming da etapa 2.1](results/etapa_21/stream.jsonl) com as [24 perguntas da auditoria](results/auditoria_sihrd9/resumo.md). Foram 24 ações e conclusões corretas, 19/19 resultados equivalentes, gráficos de linha e barras e o caso 4 exibindo **4,30%**. A cobertura parcial de 2025 foi informada. A mediana até a tabela foi 3,66 s e até o primeiro texto 3,88 s. O [teste](audit_stream.py) consome `ask_stream` diretamente, sem HTTP, em série e somente para B. Esses tempos não entram na comparação pareada.

## Próximo ajuste e decisão

Em uma cópia isolada, [distingui preenchimento de CID e confirmação de óbito](results/etapa_21/ajuste_cid.patch). Repeti três vezes cada uma das quatro perguntas sobre preenchimento, ranking de causas, óbito com causa informada e ausência de cobertura. O [piloto](results/etapa_21/piloto_cid.csv) passou 12/12, com 2.843.719 nas três contagens. É uma amostra escolhida após observar a regressão. Mantive esse ajuste separado da versão avaliada para que o código em uso corresponda ao manifesto das três rodadas.

Recomendo priorizar a distinção entre filtros explícitos e regras gerais, confirmar o agrupamento mensal e reduzir as colunas extras e a extensão do plano. Medir novamente o efeito em acurácia, custo, mediana e p95 antes de adotar uma nova baseline. Os dados atuais não justificam prometer economia.

## O que mudou no agente

- [Regras do SIHRD9](../knowledge/sihrd9.yaml) · A migração dos diagnósticos secundários se sobrepõe em 2014. O agente deve consultar os dez campos juntos, excluir marcadores vazios e contar uma internação só uma vez. Para a distribuição por tipo de UTI, numerador e denominador consideram internações com uso de UTI, salvo pedido explícito de outro universo. As instruções também distinguem raça informada, causas de óbito, recortes CID e soma de valores monetários em centavos.
- [Geração do plano](../src/agent.py) · As instruções distinguem uma amostra de um cadastro completo. Pedem preservação das chaves e da precisão ao ordenar, desempate por chave quando o pedido for de um vencedor e aplicação apenas de limites de volume solicitados. São instruções ao modelo, sujeitas a variação. Continuam valendo as proteções do banco.
- [Resposta escalar](../src/agent.py) · O formatador considera a quantidade de casas pedida e mantém zeros significativos. O caminho de um único valor elegível dispensa a síntese.
- [Telemetria](../src/telemetry.py) · O avaliador abre um escopo por pergunta. Vínculo, validação e execução incluem a espera pela conexão. Consultas internas ao vínculo contam uma vez. [Chamadas ao modelo](../src/llm.py) usam o consumo devolvido pelo SDK, inclusive o bloco final de uso em streaming. Fora desse escopo, o chat não envia eventos de telemetria ao usuário. O tempo de streaming inclui o consumo dos blocos pelo leitor.

## Protocolo

**A** usa o código e o dicionário da [execução 9](BASELINE_SIHRD9.md), verificados por SHA-256, com observação da chamada ao SDK. **B** inclui a refatoração da [etapa 2](ETAPA_2.md) e as correções atuais. Ambos usam o mesmo cliente, o mesmo wrapper de banco instrumentado e uma conexão DuckDB 1.5.5 somente leitura. A comparação mede o conjunto das mudanças entre 9 e 2.1. A execução 11 é uma referência histórica separada.

O [executor](paired.py) percorreu os mesmos 272 IDs por rodada, com 136 pares AB e 136 BA. A ordem de cada pergunta inverte na rodada seguinte. Cada par é sequencial, com oito pares em paralelo, sem histórico. Base com 211.824.495 internações, altas de 2008 a 2025, `gpt-6-luna` para SQL e resposta. O [manifesto](results/etapa_21/config.json) contém as versões e os hashes. As durações individuais incluem fila, SQL, reparos e redação até o fim de `ask`. A soma das durações não é o tempo de relógio do lote. Não houve controle de cache frio nem isolamento da fila do provedor.

O [resumo](summarize_pairs.py) confere os IDs, enunciados, ordem, hashes, custos e pontuações de cada saída com as linhas congeladas da execução 9. A nota SIHRD9 v2.2 mede ação, equivalência das linhas nas colunas exigidas, presença de texto e ressalvas especificadas. Não mede a qualidade semântica integral de 1.632 textos. O conjunto é de desenvolvimento e uma pergunta já está no prompt. Nenhum gabarito foi fornecido como entrada do teste.

Os [intervalos de 95%](results/etapa_21/intervalos.csv) são percentis de 2.000 reamostragens dos 272 IDs, preservando os dois lados e as três repetições em cada sorteio. Os deltas são B menos A. Essa estimativa descreve a sensibilidade à composição de perguntas. Há apenas três rodadas e condições de carga compartilhadas.

**Custo estimado.** Para o modelo e a faixa de contexto observados, as [tarifas públicas da OpenAI](https://developers.openai.com/api/docs/pricing) por milhão de tokens são US$ 0,10 de entrada comum, US$ 0,01 de leitura de cache, US$ 0,125 de gravação curta, US$ 0,25 de gravação de 12 h e US$ 0,50 de saída. Leituras e gravações já fazem parte da entrada. Raciocínio faz parte da saída. Cada token entra uma vez na conta. Faltas de uso ou tarifa aparecem sem custo calculado. A estimativa não cobre a máquina local, tentativas internas sem consumo reportado, testes complementares ou faturamento contratado.

## Como reproduzir

Os arquivos de saída completos, o relatório 9 e o snapshot anterior ficam locais e fora do Git. O snapshot contém os arquivos Python e o dicionário da versão A. O executor permite retomar uma pasta com configuração idêntica. Para uma nova medição, escolha outra pasta.

```bash
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py'
# Sem chamadas ao modelo. A revisão auxiliar de gt_gt028 usa a base local.
.venv/bin/python -m eval.summarize_pairs eval/results/etapa_21

# Novas chamadas pagas
.venv/bin/python -m eval.paired --baseline eval/results/etapa_21/snapshot_009 --output eval/results/nova_comparacao
.venv/bin/python -m eval.summarize_pairs eval/results/nova_comparacao
.venv/bin/python -m eval.run_eval --controle --workers 4
.venv/bin/python -m eval.audit_stream eval/results/nova_comparacao/stream.jsonl
.venv/bin/python eval/testa_continuidade.py --completo
```
