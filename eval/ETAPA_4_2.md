# Etapa 4.2 · Quando pedir a perspectiva geográfica

> **Atualização de 20/12/2026** · A [repetição completa com o filtro corrigido](GEO_CORRIGIDA.md) inclui as três rodadas e os diálogos após a escolha. Esta página preserva a avaliação original.

**Recomendação histórica** · manter o fluxo atual como padrão. As regras locais foram a alternativa mais econômica no conjunto geográfico. Para os pedidos realmente ambíguos, a mediana caiu de 2,53 s para 9 ms. O benchmark principal não demonstrou ganho global. Houve falsos positivos nos controles e a correção posterior foi reavaliada apenas nos casos afetados.

[90 perguntas e gabaritos](geografia_42.yaml) · [Resultados SQL congelados](results/etapa_42/gold.json) · [Configuração](results/etapa_42/config.json) · [Rodadas](results/etapa_42/rodadas.csv) · [Turnos](results/etapa_42/turnos.csv) · [Intervalos](results/etapa_42/intervalos.csv) · [Reexecução após a correção](results/etapa_42/correcao.csv)

## Fluxo

A pergunta de esclarecimento distingue residência do paciente (`MUNIC_RES`) e localização do estabelecimento (`CNES` e `MUNIC_MOV`). O agente continua usando o contexto completo e esforço `low` na geração inicial. Os modos são selecionados no construtor de [TextToSQLAgent](../src/agent.py) pelo argumento `geography`.

- **A · current** é o padrão da versão 98492e0. O próprio plano SQL pode pedir esclarecimento.
- **B · local** usa um [filtro de texto](../src/geography.py) depois do vínculo de valores e antes de gerar o plano. Procura uma métrica de internações e uma referência territorial. Exclui sinais de perspectiva explícita, cobertura incompatível e outros pedidos de risco.
- **C · decisions** aplica o mesmo filtro e pede uma escolha binária à Decisions API apenas para candidatos. Antecipa se a escolha for esclarecer com confiança de pelo menos 0,65. Resposta inválida, incerteza ou falha levam ao plano habitual.

Histórico ou contexto de tema desativam os atalhos. Em caso de antecipação, o chat e o streaming usam o esclarecimento padrão e preservam a pergunta para o próximo turno. Nenhum atalho escolhe uma perspectiva pelo usuário. O classificador não recebe o SQL de referência.

## Conjunto geográfico

São 30 perguntas ambíguas, dez sobre residência, dez sobre atendimento, seis combinando ambas as perspectivas, cinco nacionais, cinco de cadastros, dez indisponíveis e 14 com histórico. Nos históricos, seis respondem a um esclarecimento e oito preservam ou alteram filtros. O teste mede o último turno com histórico predefinido. Não mede uma conversa inteira gerada pelos modelos.

Não houve repetições literais normalizadas entre as 90 perguntas nem contra os conjuntos anteriores, exemplos e pilotos locais conferidos. Os casos são sintéticos, elaborados junto com as regras. A ausência de duplicatas não equivale a uma validação cega. As 50 consultas de referência foram conferidas com formulações alternativas antes da inferência. Os 315 gabaritos SQL anteriores foram novamente executados e comparados com os resultados congelados, sem divergências.

| Modo | Acertos nas rodadas 1 / 2 / 3 | Acerto total | Média | Mediana | p95 | US$/mil | US$/mil acertos |
|---|---|---:|---:|---:|---:|---:|---:|
| Atual | 88 / 88 / 88 | 264/270 (97,78%) | 3,44 s | 3,09 s | 5,84 s | 0,2923 | 0,2989 |
| Local | 89 / 90 / 88 | 267/270 (98,89%) | 2,86 s | 2,97 s | 5,41 s | 0,2091 | 0,2114 |
| Decisions | 89 / 88 / 88 | 265/270 (98,15%) | 2,91 s | 3,01 s | 4,84 s | 0,2217 | 0,2259 |

A redução de custo foi de 28,47% em B e 24,15% em C. Os intervalos de 95% de acurácia frente a A foram de −0,37 a +2,96 p.p. para B e de −0,74 a +1,85 p.p. para C. Os intervalos da mediana também incluem zero. O p95 de C caiu entre 0,19 e 1,80 s. A proporção de ambiguidades foi fixada em um terço. Esses percentuais de economia dependem da composição do tráfego.

| Resultado verificado | Atual | Local | Decisions |
|---|---:|---:|---:|
| Esclareceu quando necessário | 89/90 | 90/90 | 90/90 |
| Antecipou antes do gerador | 0/90 | 84/90 | 75/90 |
| Esclarecimentos indevidos nos outros 180 turnos | 5 | 3 | 5 |
| Desses, indevidos por antecipação | 0 | 0 | 0 |
| SQL equivalente | 147/150 | 147/150 | 146/150 |
| Recusou indisponíveis | 28/30 | 30/30 | 29/30 |
| Acertos com histórico | 42/42 | 41/42 | 41/42 |

As diferenças com histórico e nos casos que não acionaram o filtro vêm de execuções independentes do mesmo fluxo. A pontuação verifica ação, equivalência de resultados e ressalvas previstas. Não avalia integralmente a redação.

### Apenas os 30 pedidos ambíguos, repetidos três vezes

| Modo | Mediana | Média | p95 | US$/mil | Planos gerados |
|---|---:|---:|---:|---:|---:|
| Atual | 2,529 s | 2,73 s | 3,51 s | 0,2551 | 90 |
| Local | 0,009 s | 1,08 s | 3,08 s | 0,0168 | 6 |
| Decisions | 0,353 s | 1,01 s | 3,76 s | 0,0582 | 15 |

O filtro não reconheceu Ceará e Pará em duas perguntas sem indicação de UF, estado ou município. A versão C chamou Decisions 84 vezes. Nove classificações ficaram abaixo do limiar, portanto o gerador decidiu nesses casos. As duas alternativas reduziram a mediana neste recorte com intervalo de 95% inteiramente abaixo de zero. As médias incluem esperas no vínculo de valores. Por exemplo, em B o vínculo de geo42_21 levou 57,42 s numa rodada.

## Regressões nas perguntas anteriores

| Conjunto | Modo | Acertos | Mediana | US$/mil | Antecipações indevidas |
|---|---|---:|---:|---:|---:|
| Principal | Atual | 799/816 | 5,26 s | 0,5169 | 0 |
| Principal | Local | 792/816 | 5,29 s | 0,5175 | 6 |
| Principal | Decisions | 796/816 | 5,43 s | 0,5258 | 3 |
| Controles | Atual | 198/198 | 3,58 s | 0,3372 | 0 |
| Controles | Local | 189/198 | 3,55 s | 0,2998 | 9 |
| Controles | Decisions | 195/198 | 3,58 s | 0,3110 | 3 |

O conjunto principal não contém perguntas que exigem esclarecimento. Nos controles, uma resposta indevidamente interrompida também evita uma chamada cara. Por isso, parte da economia aparente nesse recorte veio de erros.

### Correção posterior, separada das métricas

A busca de municípios confundiu março com Marco e a expressão “passagem pela UTI” com Passagem. Também houve um pedido de mortalidade infantil do cadastro municipal, com geografia própria. A correção exige a grafia original do nome próprio quando a única pista é a lista do vínculo e mantém pedidos de cadastro e mortalidade infantil no gerador.

Uma verificação local sobre as 428 perguntas identificou alteração apenas em temp_marco_2021, gt_gt190, c24_bissexto, c24_uti_sem_marca e c32_apos. Repetimos esses cinco casos três vezes em cada modo. Cada variante acertou 15/15, sem antecipações. Esse é um teste dirigido após observar os erros. Os quadros acima mantêm a versão medida antes da correção. O resultado corrigido não foi extrapolado para uma nova rodada completa.

## Verificação posterior para o artigo

Em nova conferência local, 364 das 365 consultas SQL coincidiram com as referências congeladas. Em `gt_gt028`, o SQL ordena taxas arredondadas. Na décima posição, Ariranha (682/8.539) e Senador José Bento (150/1.877) têm 7,99%. A consulta ampliada para 11 linhas confirmou o empate e as nove primeiras linhas. A [auditoria](auditoria/README.md) documenta esse risco. Mantivemos o gabarito histórico. Os [turnos](results/etapa_42/turnos.csv) mostram zero acertos nos nove testes desse caso. Excluindo apenas esse ID, o conjunto principal teria 799, 792 e 796 acertos em 813 turnos por variante, na mesma ordem. As 50 referências geográficas e as 49 dos controles coincidiram.

## Protocolo e reprodução

O [executor](geografia_42.py) alternou as seis ordens possíveis com três chamadas independentes ao agente por pergunta e rodada. Cada modo ocupou cada posição uma vez por pergunta. Foram 3.852 turnos com oito workers, GPT-6 Luna e o mesmo DuckDB. A latência vai da entrada no agente à resposta final. Custos estimados pela telemetria incluem Decisions, fallback, reparos e síntese. Todos os trios tiveram consumo completo. O [sumarizador](summarize_42.py) valida ordem, hashes, ação, resposta de esclarecimento, pontuação e custos. Os intervalos usam 2.000 reamostragens por pergunta mantendo as repetições juntas.

Para avaliar o código atual com a correção, use uma pasta nova. A primeira linha faz chamadas pagas. A segunda depende dos arquivos brutos locais e opera sem rede.

```bash
.venv/bin/python -m eval.geografia_42 --executar --output eval/results/repeticao_42
.venv/bin/python -m eval.summarize_42 eval/results/repeticao_42
```
