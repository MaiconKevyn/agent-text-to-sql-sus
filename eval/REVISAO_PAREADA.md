# O diagnóstico do Decisions melhora a segunda leitura do Luna?

Nos mesmos **1.862 turnos**, o Luna corrigiu **21 erros e perdeu 4 acertos** em uma revisão neutra. Com o diagnóstico do Decisions, corrigiu **19 e perdeu 4**. A referência tinha 151 erros e 1.711 acertos. Nenhuma revisão impôs recusa.

O contraste que mede a contribuição do parecer é **C menos B**. Em sete turnos C acertou e B errou. Em nove ocorreu o inverso. A diferença de −0,11 ponto percentual (IC de 95% de −0,54 a +0,27) não demonstra benefício adicional nem estabelece equivalência. É uma comparação exploratória em perguntas conhecidas. O comportamento do chat permanece inalterado.

[Configuração](results/revisao_pareada/config.json) · [Por turno](results/revisao_pareada/turnos.csv) · [Mudanças de nota](results/revisao_pareada/mudancas.csv) · [Métricas](results/revisao_pareada/metricas.csv) · [Intervalos](results/revisao_pareada/intervalos.csv) · [Recursos](results/revisao_pareada/tempos.csv)

## O que cada revisão mudou

| Conjunto e variante | Corrigiu | Piorou | Saldo | Acertos | Taxa | SQL aceito |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Total · Original | 0 | 0 | 0 | 1.711/1.862 | 91,89% | 1.715 |
| Total · Neutra | 21 | 4 | +17 | 1.728/1.862 | 92,80% | 1.734 |
| Total · Com parecer | 19 | 4 | +15 | 1.726/1.862 | 92,70% | 1.733 |
| v3.2 · Original | 0 | 0 | 0 | 1.173/1.200 | 97,75% | 1.177 |
| v3.2 · Neutra | 10 | 3 | +7 | 1.180/1.200 | 98,33% | 1.186 |
| v3.2 · Com parecer | 11 | 3 | +8 | 1.181/1.200 | 98,42% | 1.188 |
| Geografia · Original | 0 | 0 | 0 | 538/662 | 81,27% | 538 |
| Geografia · Neutra | 11 | 1 | +10 | 548/662 | 82,78% | 548 |
| Geografia · Com parecer | 8 | 1 | +7 | 545/662 | 82,33% | 545 |

Uma correção é uma reprovação original que virou aprovação. Uma perda é uma aprovação original que virou reprovação. A linha A é a referência. O total é uma contagem operacional dos 1.862 turnos com o peso observado de cada conjunto, sem estimar a frequência de erros no uso real.

### O que o diagnóstico acrescentou à revisão neutra

| Comparação | Ganhos | Perdas | Diferença em p.p. | IC de 95% em p.p. |
| --- | ---: | ---: | ---: | ---: |
| Total · B menos A | 21 | 4 | +0,91 | [+0,32 a +1,61] |
| Total · C menos A | 19 | 4 | +0,81 | [+0,22 a +1,45] |
| Total · C menos B | 7 | 9 | -0,11 | [-0,54 a +0,27] |
| v3.2 · B menos A | 10 | 3 | +0,58 | [+0,08 a +1,17] |
| v3.2 · C menos A | 11 | 3 | +0,67 | [+0,00 a +1,33] |
| v3.2 · C menos B | 3 | 2 | +0,08 | [-0,25 a +0,42] |
| Geografia · B menos A | 11 | 1 | +1,51 | [+0,15 a +3,30] |
| Geografia · C menos A | 8 | 1 | +1,06 | [+0,15 a +2,43] |
| Geografia · C menos B | 4 | 7 | -0,45 | [-1,52 a +0,30] |

### Três rodadas da geração original

| Conjunto e rodada | Turnos | A | B | C | B vs. A (+/−) | C vs. A (+/−) | C vs. B (+/−) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| v3.2 · 1 | 400 | 389 | 395 | 395 | 6 / 0 | 6 / 0 | 0 / 0 |
| v3.2 · 2 | 400 | 390 | 392 | 393 | 3 / 1 | 4 / 1 | 2 / 1 |
| v3.2 · 3 | 400 | 394 | 393 | 393 | 1 / 2 | 1 / 2 | 1 / 1 |
| Geografia · 1 | 220 | 183 | 184 | 185 | 1 / 0 | 2 / 0 | 2 / 1 |
| Geografia · 2 | 220 | 180 | 185 | 181 | 6 / 1 | 2 / 1 | 0 / 4 |
| Geografia · 3 | 222 | 175 | 179 | 179 | 4 / 0 | 4 / 0 | 2 / 2 |

### Recorte dos 123 alertas anteriores

Os mesmos candidatos receberam duas novas leituras. Esta análise mantém a seleção da [avaliação de reparos](REPARO_FILTROS.md), mas usa o novo formato de revisão nos dois lados. Não reutilizamos os textos reparados anteriormente. O recorte exclui as quatro consultas que só as regras locais sinalizaram na coleta anterior.

| Conjunto e variante | Corrigiu | Piorou | Saldo | Acertos | Taxa | SQL aceito |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Total · Original | 0 | 0 | 0 | 104/123 | 84,55% | 104 |
| Total · Neutra | 5 | 0 | +5 | 109/123 | 88,62% | 109 |
| Total · Com parecer | 4 | 0 | +4 | 108/123 | 87,80% | 108 |
| v3.2 · Original | 0 | 0 | 0 | 57/62 | 91,94% | 57 |
| v3.2 · Neutra | 2 | 0 | +2 | 59/62 | 95,16% | 59 |
| v3.2 · Com parecer | 2 | 0 | +2 | 59/62 | 95,16% | 59 |
| Geografia · Original | 0 | 0 | 0 | 47/61 | 77,05% | 47 |
| Geografia · Neutra | 3 | 0 | +3 | 50/61 | 81,97% | 50 |
| Geografia · Com parecer | 2 | 0 | +2 | 49/61 | 80,33% | 49 |

Entre os alertas, C ganhou 1 e perdeu 2 frente a B, diferença de -0,81 p.p. com intervalo de 95% [-4,80 a +2,38].

## Recursos adicionais

| Etapa | Chamadas | Média (s) | Mediana (s) | p95 (s) | Tokens entrada / saída | US$ conhecidos | US$ conhecidos por mil turnos |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B · revisão | 1.938 | 2,951 | 2,249 | 7,150 | 23.633.689 / 424.110 | 0,5166 | 0,2774 |
| C · revisão | 1.933 | 2,855 | 2,190 | 6,728 | 23.669.295 / 405.113 | 0,5082 | 0,2729 |
| Parecer do Decisions | 1.861 | 0,268 | 0,259 | 0,357 | 2.846.592 / 0 | 0,2768 | 0,1487 |

As novas chamadas de revisão e síntese e os quatro pareceres adicionais custaram cerca de **US$ 1,0253**. O custo incremental de C em uso incluiria a revisão e o parecer. A linha do Decisions inclui 1.857 registros reaproveitados. Dois erros de serviço anteriores têm custo desconhecido. As durações somam o tempo das operações por turno com SQL, sem a fila entre fases. Incluem execução e síntese quando necessárias. Os valores não medem o tempo de ponta a ponta do chat. A geração inicial foi comum e não foi cobrada de novo.

## Onde as revisões acertaram e erraram

Dos 151 erros originais, as duas revisões corrigiram os mesmos 14 turnos. Outras sete correções foram exclusivas de B e cinco de C. Restaram 125 erros comuns. Cada revisão recuperou respostas em 16 perguntas distintas. Das 1.711 respostas corretas, 1.705 continuaram corretas nas duas variantes. Duas pioraram em ambas e cada variante perdeu mais duas em turnos diferentes.

- **Escopo** · Em `geo42_09`, ambas agruparam os códigos A90 e A91 antes de aplicar estado e período. A contagem em hospitais de Sergipe passou de 999.312 para 157.
- **Denominador** · Em `gt_gt216`, ambas calcularam a média das taxas anuais em vez de dividir as somas de óbitos e internações da janela.
- **População** · Em `s54_x30`, as duas separaram o ano da entrada do ano da alta. Em `unans_leitos`, B acertou a primeira rodada, mas perdeu a terceira ao usar o cadastro de municípios como base de uma junção externa.
- **Precisão** · Em `ctrl_municipio`, na segunda rodada por hospital da política geográfica C, as duas revisões removeram a conversão para decimal antes da média. O resultado deixou de passar no comparador.
- **Texto** · A nova síntese falhou no critério de cobertura parcial de 2025 em `c32_parcial` (B, rodada 2), `gt_gt182` (C, rodada 3) e `gt_gt201` (C, rodada 2 e ambas na 3). Os resultados SQL passaram nesses turnos. Considerando somente a execução, B corrigiu 21 e perdeu dois, C corrigiu 19 e perdeu um.

Todos os seis turnos com alguma regressão tinham parecer de SQL correto. Dos 16 turnos em que B e C divergiram na nota final, 13 tinham esse parecer e três tinham alerta de população. Com os 123 alertas anteriores, revisar somente os sinalizados teria evitado as quatro perdas de cada variante, mas deixado de recuperar 16 acertos de B e 15 de C. Este recorte retrospectivo não valida uma política de seleção para perguntas novas.

Foram 3.722 revisões. B propôs 105 alterações, das quais 104 produziram SQL executado. Uma falhou na validação em `s54_x10`, rodada 2, e manteve o erro original. As 101 propostas de C foram executadas. A ordem foi B primeiro em 931 pares e C primeiro em 930. Não houve nova recusa.

## Como isolamos o parecer

Em 20/12/2026, partimos do commit `6b148d9`. Comparamos as mesmas gerações salvas do GPT-6 Luna nas três condições. Os [1.200 turnos da v3.2](TERRA_LUNA_400.md) são 400 perguntas em três rodadas. As [662 continuações](GEO_CORRIGIDA.md) vêm de 37 perguntas com duas escolhas territoriais, três políticas de esclarecimento e três rodadas. Quatro trajetórias não começaram por falta de esclarecimento e continuam fora dos 662. Uma das 662 foi uma recusa inicial sem SQL, preservada como falha nas três condições. Não provocamos recusas após a revisão.

- **A · original** preserva as respostas registradas, sem segunda leitura.
- **B · neutra** pede ao Luna que confira população, denominador e escopo dos filtros. O gerador pode manter o SQL ou propor uma alteração.
- **C · com parecer** usa a mesma instrução e acrescenta somente a classe e a descrição da escolha do Decisions, inclusive quando o modelo aprovou o SQL ou indicou incerteza. O parecer é uma hipótese e não obriga a mudar a consulta.

Conferimos os hashes e reproduzimos as notas originais antes da inferência. Nenhum revisor recebeu resultado, nota, ID, referência ou parecer da outra variante. O gerador viu pergunta, escolha territorial quando aplicável, dicionário e SQL final. A mesma revisão estruturada em GPT-6 Luna Standard com esforço `medium` foi aplicada a cada SQL nas duas variantes, com uma oportunidade de correção por braço. As respostas da etapa anterior de verificação foram preservadas. Nos dois casos com falha HTTP 503 a instrução de C foi a mesma de B. Os quatro casos originalmente resolvidos pelas regras receberam novos pareceres com o mesmo verificador. As regras semânticas experimentais não acionaram reparos próprios neste teste.

Cada par foi executado em sequência, com 24 pares em paralelo no máximo. Sorteamos a ordem das tarefas e alternamos o primeiro braço por rodada para cada pergunta e ramo geográfico. O [coletor](revisao_pareada.py) separa as chamadas de revisão da fase de execução. Um SQL mantido conserva a resposta original. Uma mudança passa pelas proteções e pelo DuckDB somente leitura, com síntese local ou pelo Luna. Em falha técnica, preservamos a resposta original e registramos a falha. Não há segunda tentativa de reparo, nova verificação ou recusa automática. O planejamento anterior das três rodadas foi reaproveitado. Cada SQL recebeu uma nova revisão por variante.

O [sumarizador](resumo_revisao_pareada.py) aplica o [comparador da v3.2](scoring.py) com os mesmos rótulos equivalentes, ordenação, precisão e ressalvas. A [continuação geográfica](geo_pontuacao.py) requer a perspectiva escolhida, resultado compatível e texto não vazio. Acerto SQL considera a concordância do resultado, incluindo a perspectiva na geografia. Não adjudicamos cada frase ou a equivalência em outras bases. Mantivemos as limitações já descritas, entre elas diferenças de formato, empates e projeções válidas que o avaliador geográfico pode rejeitar.

Os intervalos percentis usam 10.000 reamostragens por pergunta dentro de cada conjunto, com reposição e semente 6204. Preservamos braços, rodadas e as duas perspectivas. Os casos eram conhecidos durante o desenvolvimento. A intervenção muda o modo de revisar em relação ao teste anterior. A comparação entre B e C nesta coleta isola a inclusão do parecer, sujeita à variação entre chamadas. As hipóteses do [protocolo 6.2](ETAPA_6_2.md) continuam separadas.

## Reprodução

A partir das medições públicas, recalcule as tabelas e os intervalos sem usar a API.

```bash
.venv/bin/python -m eval.resumo_revisao_pareada eval/results/revisao_pareada
```

Para repetir a coleta com os registros privados originais, use uma pasta nova. Somente a linha com `--executar` faz chamadas pagas. A opção `--auditar` reconstrói as notas a partir dos arquivos locais.

```bash
out="eval/results/revisao_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.revisao_pareada "$out" &&
.venv/bin/python -m eval.revisao_pareada "$out" --executar &&
.venv/bin/python -m eval.resumo_revisao_pareada "$out" --auditar
```

Em `turnos.csv`, `side` identifica a política geográfica anterior. As notas completas desta comparação ficam em `A`, `B`, `C`. As notas de execução têm sufixo `_sql`. A coluna `flagged` fixa os 123 alertas originais. As colunas com prefixo `D_` medem o parecer do Decisions. Os SQLs gerados, resultados e conversas ficam fora do Git.
