# Avaliação do SIHRD9

Na [ablação com diagnóstico do Decisions](DIAGNOSTICO_LUNA.md), quatro políticas compartilharam 1.200 respostas iniciais novas (400 perguntas × 3 rodadas). O agente original e a seleção estrutural passaram em 1.187 turnos. Com a seleção do Decisions, o Luna passou em 1.186 com ou sem o parecer. As duas revisões perderam o mesmo acerto e não corrigiram os dois erros selecionados, ambos da mesma pergunta. Mantivemos o chat inalterado.

**26/12/2026** · [Ablação do agente Luna na v3.2](ABLACAO_LUNA.md). Três variantes, 400 perguntas e três rodadas por variante. Decisions encaminhou cinco divergências para revisão e nenhuma das 126 revisões em B e C mudou a nota final.

Para consultar a cobertura da base e as limitações conhecidas dos gabaritos, veja o [perfil do SIHRD9](auditoria/PERFIL.md) e a [auditoria das 338 perguntas](auditoria/README.md).

Execute os comandos na raiz do repositório, após [configurar o projeto](../README.md#começar-em-5-minutos). O caminho mais curto para verificar uma alteração é rodar os testes locais e validar os gabaritos no banco. A validação não chama o modelo.

A [etapa 1 do agente para o CBMS 2027](ETAPA_1_AGENTE.md) reúne testes de filtros e geografia e duas reexecuções locais dos 540 planos históricos. A segunda recuperou mais 23 resultados, preservou os 513 acertos anteriores e deixou quatro casos em aberto.

## Conjunto ativo

O padrão de `eval.run_eval` é o [SIHRD9 v3.2](sihrd9_v32.yaml), com 400 consultas SQL e 100 por nível. A [etapa 5.4](ETAPA_5_4.md) preservou 301 consultas, reservou seis médias e acrescentou 99 inéditas. Os [gabaritos congelados](gold_v32.json) são conferidos antes da inferência. Os relatórios separam o resultado das consultas e a resposta com requisitos de texto por dificuldade.

As seis médias (`--reserva`) e os 23 casos de recusa ou esclarecimento (`--comportamento`) ficam fora dos 400. Para reproduzir os 330 casos da [etapa 5.3](ETAPA_5_3.md), use `--v3` com os [resultados originais](gold_v3.json). O [protocolo da etapa 6.2](ETAPA_6_2.md) usa a v3.1 na comparação principal e reserva 180 famílias inéditas para um controle cego futuro. A [etapa 6.3](ETAPA_6_3.md) reúne [372 pares para desenvolvimento](pares_63.yaml), 28 exclusões justificadas e a [conferência de execução por ID](auditoria/pares_63.csv).

No [piloto 6.4.1](ETAPA_6_4_1.md), Helium e Sonnet 5.5 concordaram nos 64 vereditos e confirmaram integralmente 30 de 32 pares sintéticos adicionais. Na [revisão em lote 6.5](ETAPA_6_5.md), os mesmos juízes concordaram em 658/734 vereditos comparáveis e confirmaram integralmente 217/372 pares da v3.1. Dez SQLs ficaram sem dois pareceres válidos. Na [etapa 6.6](ETAPA_6_6.md), com glossário ampliado e critérios de classe revisados, a confirmação passou para 283/372 (94 ganhos e 28 perdas). Os modelos identificaram os três desvios de preenchimento antes aceitos por ambos. A meta de 80% continua pendente. Os rótulos seguem provisórios até a revisão humana.

A [baseline da etapa 5.5](ETAPA_5_5.md) registrou 1.160 acertos completos e 1.164 resultados SQL equivalentes em 1.200 turnos. A mediana foi de 6,27 s e o custo estimado de US$ 0,5562 por mil perguntas. O relatório detalha os quatro níveis e os 40 erros.

A [etapa 5.6](ETAPA_5_6.md) corrigiu a exigência de `MORTE` nos indicadores municipais. Em três rodadas pareadas, os acertos completos passaram de 1.157 para 1.169 em 1.200 turnos e o custo estimado por mil caiu 3,85%. Os intervalos de acurácia e latência gerais ainda incluem variação zero.

A [etapa 5.7](ETAPA_5_7.md) analisa os 31 erros restantes em 22 perguntas, com contraprovas no banco, revisão das três falhas persistentes e propostas de correção. A nota da 5.6 permanece inalterada.

A [etapa 5.8](ETAPA_5_8.md) reavalia a 5.6 na v3.2. Use `--v31` para conservar os [enunciados e critérios anteriores](sihrd9_v31.yaml) e seus [resultados congelados](gold_v31.json). A versão dos pares da etapa 6.3 permanece fixa.

A [verificação determinística de granularidade](GRANULARIDADE.md) empatou com o controle em 1.178/1.200 acertos completos (98,17 ± 0,88% com regras e 98,17 ± 0,63% no controle). A versão corrigida acionou um reparo de ranking e permanece opcional. O relatório também preserva as cinco regressões da primeira versão.

A [verificação de consistência semântica pelo Luna](CONSISTENCIA_SEMANTICA.md) registrou 1.176/1.200 acertos (98,00 ± 0,66%) ante 1.174/1.200 no controle (97,83 ± 0,29%). A diferença de +0,17 p.p. tem IC de 95% de −0,83 a +1,25. O recurso permanece opcional.

O [planejamento semântico com o Luna](PLANO_SEMANTICO.md) teve 1.171/1.200 acertos completos (97,58 ± 0,63%) frente a 1.177/1.200 no controle contemporâneo (98,08 ± 0,95%). A diferença foi de −0,50 p.p. (IC de 95% de −1,58 a +0,58). O recurso permanece opcional.

Com [180 perguntas sintéticas novas](TRIAGEM_NOVA.md) e 124 revisões por política, a triagem estrutural com Decisions corrigiu 16 erros em 540 turnos, preservando os 498 acertos. Sem Decisions, recuperou oito. Os oito ganhos adicionais concentraram-se em dois perfis com filtros de CID. O custo estimado total foi de US$ 0,3584 com Decisions e US$ 0,2812 sem ele.

Na [triagem híbrida](SELECAO_HIBRIDA.md), consultar o Decisions em 529 SQLs inconclusivos recuperou os mesmos três acertos das regras. Com um filtro estrutural exploratório, o Luna recuperou quatro acertos em 124 revisões. Nenhuma resposta piorou nas seleções fixas.

Na [seleção com orçamento igual](SELECAO_REVISAO.md), o Luna corrigiu seis erros com 124 SQLs selecionados pelo Decisions e três com regras e preenchimento de vagas. Nenhum acerto piorou. Com quatro revisões por seletor, ambos recuperaram o mesmo erro. A comparação reutiliza revisões neutras já executadas.

Na [revisão pareada dos 1.862 turnos](REVISAO_PAREADA.md), sem recusa automática, o Luna corrigiu 21 erros e perdeu quatro acertos. Com o diagnóstico do Decisions, corrigiu 19 e perdeu quatro. O parecer não mostrou ganho adicional sobre a segunda leitura (−0,11 p.p., IC de 95% de −0,54 a +0,27).

No [teste de reparo de filtros](REPARO_FILTROS.md), o Luna revisou os alertas do Decisions e recuperou dois acertos em 1.200 turnos e três em 662 continuações geográficas. Nenhum acerto foi perdido na revisão. Recusar após alerta persistente bloquearia 55 e 44 respostas antes corretas, respectivamente. O chat permanece sem essa intervenção.

O [teste condicional](REGRAS_LUNA.md) nos mesmos 1.200 SQLs do Luna detectou 1 de 27 erros e gerou 57 falsos positivos. Nos 529 turnos sem cobertura das regras, o Decisions acrescentou 54 falsos positivos e nenhuma detecção. Os [objetivos do CBMS 2027](OBJETIVOS_CBMS.md) separam o efeito no roteamento, no esclarecimento e na resposta final.

O [teste cego do Decisions](DECISIONS_LUNA.md) sinalizou 7 dos 27 erros e 223 dos 1.173 acertos do Luna. Com precisão de 3,04%, o alerta não aciona reparos no chat.

Na [avaliação local do Qwen3.5 4B](QWEN35_400.md) com 400 perguntas e três rodadas, o agente teve 530/1.200 acertos completos (44,17 ± 0,80%) e 559 resultados SQL aceitos (46,58 ± 0,95%). O Qwen gerou SQL, reparos e respostas quando necessário. O uso de Decisions permaneceu inalterado. A coleta foi separada da comparação em Flex.

A [avaliação completa em Flex](TERRA_LUNA_400.md) registrou 1.173/1.200 acertos do Luna e 1.175/1.200 do Terra. O ganho de acurácia é incerto e o Terra custou 7,10 vezes mais. O Luna continua como padrão.

O [piloto Terra e Luna](TERRA_LUNA.md) compara os modelos em três rodadas com 17 perguntas que tiveram erros na etapa 5.8 e 23 controles. A seleção dirigida permite examinar correções e regressões sem extrapolar para as 400 perguntas.

## Referências históricas

Os experimentos anteriores preservam as cinco fontes abaixo. Os 66 controles já estão incluídos na v3.0. Somá-los novamente duplicaria casos.

| Conjunto | Consultas | Recusas | Esclarecimentos | Finalidade |
|---|---:|---:|---:|---|
| [Desenvolvimento](ground_truth.yaml) | 266 | 6 | 0 | Comparação principal, com um exemplo literal do prompt |
| [Controle inicial](controle.yaml) | 6 | 4 | 2 | Regressões conhecidas |
| [Controle da 2.4](controle_24.yaml) | 18 | 4 | 2 | Combinações inéditas na 2.4, agora já observadas |
| [Controle da 3.2](controle_32.yaml) | 14 | 2 | 2 | Confirmação após congelar os três modos de contexto |
| [Controle da 3.3](controle_33.yaml) | 11 | 0 | 1 | Séries, rankings e limites da síntese local |

O gabarito histórico de `gt_gt028` ordena as taxas já arredondadas. Ariranha e Senador José Bento empatam em 7,99% na décima posição. Uma reexecução pode trocar o último município. Nas comparações históricas, mantenha o [snapshot original](gold_snapshot.json) e consulte a [revisão auxiliar](revisao_21.yaml), que ordena pela taxa integral.

## O que rodar

```bash
# Testes com dados temporários e respostas simuladas
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py'

# DuckDB local, sem chave da API
.venv/bin/python -m eval.run_eval --validar
.venv/bin/python -m eval.run_eval --acao sql --nivel muito_dificil --validar

.venv/bin/python -m eval.auditoria.validar_54
.venv/bin/python -m eval.run_eval --reserva --validar
.venv/bin/python -m eval.run_eval --comportamento --validar

# Conjuntos históricos
.venv/bin/python -m eval.run_eval --v31 --validar
.venv/bin/python -m eval.run_eval --v3 --validar
.venv/bin/python -m eval.run_eval --v2 --validar
.venv/bin/python -m eval.run_eval --controle --validar
.venv/bin/python eval/testa_painel_manual.py
.venv/bin/python eval/testa_painel_manual.py --tudo
```

`--tudo` cobre o produto dos campos e medidas do painel e pode levar vários minutos. Para a interface, consulte os [testes do frontend](../frontend/README.md).

Os próximos comandos fazem **chamadas pagas**. Escolha o teste da área modificada.

```bash
.venv/bin/python -m eval.run_eval --controle --workers 4
.venv/bin/python -m eval.run_eval --workers 8 --nota "SIHRD9 v3.2"
.venv/bin/python eval/testa_reflexao.py
.venv/bin/python eval/testa_continuidade.py --completo
.venv/bin/python eval/testa_investigacao.py

# Requer a API local na porta 8000, configurável por EVAL_ASK_URL
.venv/bin/python eval/testa_graficos.py
```

## Como ler uma execução

[run_eval.py](run_eval.py) valida os casos e executa os gabaritos antes da inferência. O modelo recebe somente a pergunta. [scoring.py](scoring.py) verifica a ação, as colunas exigidas, a associação entre valores, a multiplicidade das linhas e as ressalvas especificadas. A nota automática não substitui a revisão do texto.

O [índice](results/indice.md) aponta para os resumos. Os relatórios completos com perguntas, consultas e respostas ficam locais. Com esses arquivos, `.venv/bin/python -m eval.rescore` recalcula a última medição sem chamadas pagas. [build_gold.py](build_gold.py) regrava somente o snapshot da v3.2 após uma mudança deliberada no conjunto. Investigue qualquer divergência antes de regenerar os resultados.

## Comparações pareadas

| Relatório | Escopo |
|---|---|
| [Baseline](BASELINE_SIHRD9.md) | Gabaritos e critérios do SIHRD9 |
| [2](ETAPA_2.md) | Simplificação da arquitetura |
| [2.1](ETAPA_2_1.md) | Telemetria por etapa |
| [2.2](ETAPA_2_2.md) | Otimizações avaliadas em conjunto |
| [2.3](ETAPA_2_3.md) | Testes isolados e consolidação seletiva |
| [2.4](ETAPA_2_4.md) | Validação de indicadores e novo controle |

[paired.py](paired.py) alterna AB e BA em três rodadas. [summarize_pairs.py](summarize_pairs.py) verifica hashes e recalcula as notas. Para uma cópia recém-clonada, use os [CSVs do conjunto principal](results/etapa_24/rodadas.csv) e do [controle](results/controle_24/rodadas.csv). Reexecutar o protocolo histórico requer os relatórios locais 9 e 11, os arquivos brutos das rodadas para a sumarização e o snapshot da versão A para novas chamadas. O commit `453ac65` preserva o código medido na 2.4 antes da reorganização HTTP.

## Avaliações das etapas 3.1 a 3.3

A [etapa 3.1](ETAPA_3_1.md) tem [90 pedidos](painel_31.csv) e métricas separadas do chat. Rode `.venv/bin/python -m eval.painel_31` para recalcular os CSVs das três rodadas locais. Para fazer novas chamadas pagas, acrescente `--executar --output eval/results/repeticao_31` e use uma pasta nova. A avaliação envia só o pedido sintético ao roteador. Nenhum painel é modificado.

O [relatório histórico da etapa 3.2](ETAPA_3_2.md) registra por que o agente manteve o dicionário completo. Os seletores e o executor experimental foram retirados. O [controle de 18 perguntas](controle_32.yaml) continua como teste de regressão.

A [etapa 3.3](ETAPA_3_3.md) compara a síntese anterior e a síntese local de contagens. Inclui o [controle específico](controle_33.yaml), pares com custo completo e a conferência dos valores exibidos.

Os scripts e dados da importação histórica dos 228 casos estão em [legacy/](legacy/). O [piloto de Decisions](../docs/DECISION_ENGINE.md) continua separado do agente. O roteador de painéis usa Decisions por padrão e retorna ao LLM tradicional em caso de falha ou baixa confiança.

## Esforço na geração de SQL

A [etapa 4.1](ETAPA_4_1.md) comparou quatro modos. A [etapa 4.1.1](ETAPA_4_1_1.md)
comparou o esforço implícito da versão `dadd863` com `low` explícito, agora
padrão na geração inicial. Os seletores e os executores experimentais foram
retirados. Os relatórios preservam os resultados e os hashes históricos.
Para medir o agente atual, use os comandos de `eval.run_eval` acima.

## Geografia e artigo CBMS

A [etapa 4.2](ETAPA_4_2.md) acrescentou [90 cenários](geografia_42.yaml) aos 338 anteriores. A medição original abrangeu 3.852 turnos. Os [resultados por turno](results/etapa_42/turnos.csv), [agregados](results/etapa_42/rodadas.csv) e [intervalos](results/etapa_42/intervalos.csv) correspondem ao [filtro original](results/etapa_42/snapshot_inicial/src/geography.py) identificado no [manifesto](results/etapa_42/config.json). O [reteste dirigido](results/etapa_42/correcao.csv) usou o filtro corrigido.

A [repetição completa com o filtro corrigido](GEO_CORRIGIDA.md) inclui outros 3.852 turnos iniciais e 662 continuações. O [protocolo de reprodução](GEO_CORRIGIDA.md#reprodução) separa a validação local das chamadas pagas. Os arquivos brutos necessários ao sumarizador ficam apenas na máquina da execução.
