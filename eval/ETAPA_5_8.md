# Etapa 5.8 · Revisão do SIHRD9 e reavaliação da etapa 5.6

A versão B da [etapa 5.6](ETAPA_5_6.md) passou de **1.169 para 1.178 acertos em 1.200 turnos**. Dos nove acertos adicionais, cinco vieram da revisão da pontuação de respostas já registradas e quatro da substituição das respostas às duas perguntas reformuladas. Não houve alteração do agente. A nota combinada da versão B é **98,17%**.

[Enunciados v3.2](sihrd9_v32.yaml) · [Gabaritos](gold_v32.json) · [Configuração](results/etapa_58/config.json) · [Turnos alterados](results/etapa_58/alteracoes.csv) · [Rodadas](results/etapa_58/rodadas.csv) · [Intervalos](results/etapa_58/intervalos.csv)

## O que mudou

A v3.2 é a versão padrão de `eval.run_eval`. A [v3.1](sihrd9_v31.yaml), o [snapshot anterior](gold_v31.json), as [medições originais](results/etapa_56/turnos.csv) e o [protocolo 6.2](ETAPA_6_2.md) foram preservados. Os 400 IDs, a ordem, as dificuldades (100 por nível), os seis itens da reserva, os SQLs de referência e todas as linhas esperadas são iguais. Só mudaram dois enunciados e critérios de avaliação específicos. A v3.2 foi definida após a [análise dos erros](ETAPA_5_7.md) e serve para desenvolvimento.

| Pergunta | Ambiguidade removida | Verificação independente da resposta do agente |
|---|---|---|
| `s54_x54` | Valor total médio da AIH por hospital, incluindo todas as parcelas. O DF segue os mesmos critérios de elegibilidade. | A referência continua usando `VAL_TOT` e contém 22 UFs. A parcela de serviços hospitalares é outra medida. |
| `s54_x42` | Catálogo manual **de procedimentos**. | Os oito códigos do gabarito pertencem ao catálogo de procedimentos. Incluir também o catálogo manual de CID altera o universo. |

O [avaliador](scoring.py) aplica as equivalências apenas quando declaradas no conjunto. Os [testes](testa_sihrd9_v32.py) incluem contraprovas.

- **Cobertura temporal.** Nas 20 perguntas pertinentes, o aviso deve se referir a 2025 na mesma frase. O plural “parciais” é aceito. A verificação é lexical e ainda pode falhar em construções indiretas ou com várias ressalvas.
- **UF.** Em `s54_x35`, o código de dois dígitos pode vir em texto ou número apenas na coluna de UF. CNES, códigos de procedimento e demais colunas mantêm as exigências anteriores.
- **Período.** Em `gt_gt203`, o rótulo de inverno pode identificar junho a agosto. Não se admitem outros intervalos.
- **Séries anuais.** Em `gt_gt182`, o pedido aceita duas colunas de valores ou uma linha por ano e medida. A segunda forma exige rótulos definidos, uma observação de cada medida por ano e as contagens exatas. Não se somam duplicatas nem se preenchem lacunas. A menção de B342 e a ressalva continuam obrigatórias.
- **Comparação lado a lado.** Em `gt_gt134`, a forma solicitada é explícita. O resultado SQL em linhas separadas continua reprovado. A apresentação posterior no texto não substitui a tabela do agente. A pontuação automática não atesta a fidelidade de toda a interpretação escrita.

## Duas fontes de evidência

A é o agente de `7aeca24`. B é a correção de `MORTE` de `28ddb03`. Verificamos os hashes das versões, os demais arquivos do agente e a configuração da 5.6. Os 400 SQLs foram executados no SIHRD9 de 211.824.495 internações e conferidos com os resultados congelados antes da inferência. Nenhum decision model participou.

| Recorte | Turnos por versão | A · v3.1 → v3.2 | B · v3.1 → v3.2 |
|---|---:|---:|---:|
| 398 perguntas iguais, mesmas respostas | 1.194 | 1.154 → 1.155 | 1.167 → 1.172 |
| 2 perguntas reformuladas, novas respostas | 6 | 3 → 6 | 2 → 6 |
| **Combinado** | **1.200** | **1.157 → 1.161** | **1.169 → 1.178** |

1. **Reavaliação offline.** As notas originais foram reproduzidas nos 2.400 registros. Para os 2.388 turnos de enunciado idêntico, reaplicamos a v3.2 às mesmas linhas e ao mesmo texto. Em A, mudou `s54_x35` R2. Em B, mudaram `s54_x35` R1 e R3, `gt_gt182` R2, `gt_gt203` R2 e `gt_gt231` R3. Nenhuma aprovação anterior se perdeu. Tempos e custos desses turnos são os já observados.
2. **Reteste dirigido.** Fizemos 12 inferências reais, duas perguntas × três rodadas × duas versões, em sessões independentes com contexto completo, `gpt-6-luna`, esforço inicial `low` e até dois reparos. Um trabalhador executou `s54_x42` em AB, BA, AB e `s54_x54` em BA, AB, BA. As 12 passaram sem reparo, com custo incremental estimado em **US$ 0,014046**. A geração pode variar entre execuções. As respostas antigas permanecem associadas aos enunciados originais.

Na conferência final, dois testes negativos adicionais motivaram um ajuste para ignorar avisos sobre outro ano ou sobre campos incompletos. A reaplicação do avaliador manteve as notas, os resumos e os intervalos. A configuração registra o hash do avaliador usado no reteste e o da revisão final.

## Resultados combinados

| Métrica | A | B |
|---|---:|---:|
| Acerto completo | 1.161/1.200 (96,75%) | 1.178/1.200 (98,17%) |
| Resultado SQL aceito | 1.167 (97,25%) | 1.182 (98,50%) |
| Ação correta | 1.199 | 1.200 |
| SQL executado | 1.186 | 1.200 |
| Média / mediana / p95 (s) | 8,22 / 6,94 / 18,45 | 7,96 / 6,81 / 17,35 |
| Tokens de entrada / saída | 16.689.680 / 842.287 | 16.295.591 / 804.847 |
| Reparos | 36 | 6 |
| Custo estimado por mil turnos | US$ 0,5436 | US$ 0,5223 |

Houve 1.146 acertos comuns, 32 exclusivos de B, 15 exclusivos de A e sete falhas comuns. A registrou um esclarecimento indevido e 13 falhas de SQL. Não houve recusas, exceções finais ou custos ausentes. Em B, restam **18 divergências no resultado e quatro omissões de ressalva**. Das 400 perguntas, 383 passaram nas três rodadas. Apenas `gt_gt232` (aviso de 2025) e `unans_leitos` (população e limite) falharam nas três.

| Acertos completos | A | B |
|---|---:|---:|
| Rodada 1 | 385/400 | 392/400 |
| Rodada 2 | 389/400 | 391/400 |
| Rodada 3 | 387/400 | 395/400 |
| Fácil | 297/300 | 300/300 |
| Médio | 296/300 | 296/300 |
| Difícil | 292/300 | 295/300 |
| Muito difícil | 276/300 | 287/300 |

**Limites da comparação.** A diferença B − A foi +1,42 p.p. (IC 95% de 0,00 a +2,83). Na mediana foi −0,137 s (−0,418 a +0,266) e no custo estimado por mil foi −US$ 0,02133 (−0,03959 a −0,00589). Os intervalos percentis usam 2.000 reamostragens por ID com reposição, semente 56 e ambas as versões nas três rodadas juntas. A diferença de acurácia ainda inclui zero. O histórico usou oito trabalhadores e o reteste usou um. Os totais combinados descrevem essas observações e não constituem três novas rodadas completas nem evidência de aceleração após a revisão.

## Conferência

```bash
.venv/bin/python -m eval.run_eval --validar
.venv/bin/python -m eval.run_eval --v31 --validar
.venv/bin/python -m unittest eval.testa_sihrd9_v31 eval.testa_sihrd9_v32
```

Para recompor os resultados, partir de `results/etapa_56/turnos.csv` e substituir os campos comuns pelas 18 linhas de `alteracoes.csv`, usando a chave `id,round,side`. O campo `origin` separa as seis alterações de nota dos 12 retestes. Desconsiderar os tempos por etapa do turno substituído. Em `rodadas.csv`, a rodada zero combina as três. Respostas, consultas geradas e linhas brutas ficam locais.
