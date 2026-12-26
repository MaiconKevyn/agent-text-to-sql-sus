# Verificação determinística de granularidade no SIHRD9

**O controle e o agente com as regras corrigidas acertaram 1.178 de 1.200 turnos cada.** A diferença de 0,00 ponto percentual tem IC de 95% de −1,00 a +1,00. A única alteração de SQL na segunda coleta corrigiu uma posição de ranking. Não há evidência de ganho geral ou de equivalência. O recurso permanece opcional.

## Funcionamento

O [verificador](../src/granularity.py) combina indícios do pedido em português com a árvore sintática produzida por `json_serialize_sql` do DuckDB. As regras são locais, sem chamada de modelo para decidir se existe conflito. Usam a estrutura da consulta já validada, sem IDs de perguntas, resultados ou gabaritos.

| Regra | Risco identificado |
|---|---|
| `aih_repetida` | Contar linhas ou somar valores por internação sobre linhas de realização. Testar se a chave pertence a uma lista distinta não elimina repetições externas. Somar valores monetários distintos também pode fundir AIHs de mesmo valor. |
| `grupo_unico` | Um pedido de extremo único recebe grupos ordenados sem limitar o resultado. A versão revista exige o extremo na pergunta principal e direção compatível na primeira chave de ordenação. |
| `posicao_truncada` | Uma comparação de saídas de um ranking exibe a posição do segundo período, mas restringe o lado direito do `LEFT JOIN` ou a projeção aos primeiros lugares. |

O [agente](../src/agent.py) pede ao próprio Luna uma correção apenas se houver um alerta e orçamento de reparo. Ela consome uma das duas tentativas já disponíveis. O agente reaplica a validação de leitura, filtros, indicadores, `EXPLAIN` e as regras. Se o conflito persistir, o reparo falhar ou o modelo não fornecer uma consulta, preserva o SQL original validado. Com uma substituição, descarta as suposições, o gráfico e a resposta escalar do plano anterior.

Use `SQL_GRANULARITY_CHECK=1` e reinicie a API ou passe `granularity_check=True` ao agente. Para reproduzir a variante isolada, mantenha `SQL_SEMANTIC_CHECK=0` e `SQL_SEMANTIC_PLAN=0`. Decisions permanece no roteamento dos painéis e o chat usa `geography="current"`. O teste de perguntas isoladas não mede painéis ou diálogo.

## Duas comparações independentes

Em 25 e 26/12/2026, usamos as mesmas [400 perguntas únicas da v3.2](sihrd9_v32.yaml), com 100 por dificuldade. Cada coleta tem **n = 400 e K = 3**, 1.200 execuções por configuração e 2.400 no par. As duas coletas somam 4.800 execuções. Comparamos cada versão com seu próprio controle contemporâneo. A segunda coleta repetiu todo o conjunto depois da correção, sem substituir dados da primeira.

| Coleta | Desfecho | Configuração | R1 / 400 | R2 / 400 | R3 / 400 | Média ± DP (%) | Total / 1.200 |
|---|---|---|---:|---:|---:|---:|---:|
| Inicial | Completo | Controle | 396 | 393 | 397 | 98,83 ± 0,52 | 1.186 |
| Inicial | Completo | Regras | 390 | 395 | 392 | 98,08 ± 0,63 | 1.177 |
| Inicial | SQL aceito | Controle | 397 | 395 | 398 | 99,17 ± 0,38 | 1.190 |
| Inicial | SQL aceito | Regras | 393 | 397 | 395 | 98,75 ± 0,50 | 1.185 |
| Corrigida | Completo | Controle | 393 | 395 | 390 | 98,17 ± 0,63 | 1.178 |
| Corrigida | Completo | Regras | 389 | 396 | 393 | 98,17 ± 0,88 | 1.178 |
| Corrigida | SQL aceito | Controle | 396 | 397 | 392 | 98,75 ± 0,66 | 1.185 |
| Corrigida | SQL aceito | Regras | 395 | 399 | 396 | 99,17 ± 0,52 | 1.190 |

O [avaliador](scoring.py) aceita colunas adicionais se puder recuperar o resultado pedido. Na segunda coleta, 886 resultados no controle e 892 com regras acertaram com a mesma largura da referência. Acerto completo exige também ação correta, resposta não vazia e ressalvas previstas. Coincidência na base congelada não comprova equivalência semântica nem a validade de toda a resposta.

Na primeira comparação, as regras tiveram 11 ganhos e 20 perdas em acerto completo (−0,75 p.p., IC de 95% de −1,75 a +0,17). Para SQL foram dez ganhos e 15 perdas (−0,42 p.p., IC de −1,25 a +0,33).

Na segunda comparação, ambos acertaram em 1.164 pares e erraram em oito. Cada um acertou sozinho em 14. Na soma das três rodadas por pergunta, dez melhoraram, 11 pioraram e 379 empataram. O controle acertou sempre 385 perguntas e a variante, 386. Em SQL houve 11 ganhos e seis perdas (+0,42 p.p., IC de 95% de −0,42 a +1,33). O controle teve sete resultados aceitos sem a ressalva de cobertura parcial de 2025 e a variante, 12. Nenhuma dessas omissões ocorreu no turno alterado pela regra.

As médias e os desvios-padrão amostrais usam os três percentuais de rodada. Calculamos os intervalos para intervenção menos controle com 10.000 reamostragens pareadas de IDs dentro da dificuldade, mantendo as seis observações juntas (semente 6204, percentis 2,5 e 97,5).

## O que as regras mudaram diretamente

As gerações de cada braço são independentes. Para medir cada alteração sobre a mesma proposta, [executamos localmente](auditar_consistencia.py) o SQL validado anterior ao reparo e aplicamos o mesmo avaliador ao resultado. Essa auditoria mede SQL, sem gerar outro texto.

- **Primeira coleta.** Dez alertas levaram a nove substituições. Quatro corrigiram resultados, três em `s54_x49` e uma em `gt_gt212`. Cinco prejudicaram consultas corretas. A regra de extremo confundiu a faixa etária “Menor” de `gt_gt044` com um mínimo e o filtro “maior que zero” de `gt_gt119` com um máximo. Um décimo reparo manteve o conflito e o agente executou a consulta original.
- **Correção.** Mudamos só a seleção de extremos. Em reanálise local das dez propostas da primeira coleta, a regra corrigida descartou os seis alertas indevidos e preservou os quatro úteis. Esses casos orientaram o ajuste.
- **Nova coleta completa.** As duas perguntas de custo passaram nas três rodadas de ambos os braços. O único alerta foi em `s54_x49`, R3. O SQL descartava os diagnósticos abaixo do 20º lugar de 2021 antes de buscar sua posição. A correção preservou o ranking completo e filtrou as saídas depois da junção. A execução anterior falhou e a corrigida passou. Os outros quatro acertos SQL de diferença líquida ocorreram sem intervenção das regras.

**Limites de cobertura.** A versão revista dispensou 1.199 turnos, inclusive dez resultados divergentes. Em `gt_gt212`, R3, uma janela numerou os grupos sem selecionar o primeiro. Em `s54_x43`, houve reexpansão de códigos sobre realizações na primeira rodada e contagem de valores agregados em lugar de hospitais na terceira. A regra de AIH não cobre esses dois erros e não disparou nas coletas. O ganho observado em uma edição não permite estimar a eficácia das três regras em novos pedidos. Esta análise de desenvolvimento é separada do [protocolo confirmatório](ETAPA_6_2.md).

## Recortes da segunda coleta

| Acerto completo | n | Controle (%) | Regras (%) |
|---|---:|---:|---:|
| Fácil | 100 | 100,00 ± 0,00 | 100,00 ± 0,00 |
| Média | 100 | 98,67 ± 0,58 | 99,00 ± 1,00 |
| Difícil | 100 | 97,33 ± 1,53 | 97,67 ± 0,58 |
| Muito difícil | 100 | 96,67 ± 2,31 | 96,00 ± 2,00 |
| Herdadas | 301 | 98,45 ± 0,51 | 98,23 ± 0,77 |
| Adições da etapa 5.4 | 99 | 97,31 ± 2,10 | 97,98 ± 1,75 |
| Fora do exemplo do prompt | 399 | 98,16 ± 0,63 | 98,16 ± 0,88 |
| Também sem 28 coincidências literais de 2026 | 371 | 98,02 ± 0,68 | 98,02 ± 0,95 |

Os recortes se sobrepõem. Os dois últimos mantêm o empate em 1.175/1.197 e 1.091/1.113, respectivamente.

## Operação

| Medida | Controle 1 | Regras 1 | Controle 2 | Regras 2 |
|---|---:|---:|---:|---:|
| Ação correta e SQL executado | 1.200 | 1.200 | 1.200 | 1.200 |
| Alertas / alterações aplicadas | 0 / 0 | 10 / 9 | 0 / 0 | 1 / 1 |
| Reparos totais / sínteses | 5 / 632 | 18 / 628 | 14 / 633 | 10 / 634 |
| Média / mediana / p95 (s) | 6,30 / 5,43 / 13,16 | 6,37 / 5,44 / 13,89 | 6,70 / 5,76 / 14,51 | 6,63 / 5,49 / 14,34 |
| Tokens de entrada | 16.421.471 | 16.592.173 | 16.544.837 | 16.487.094 |
| Tokens de saída | 798.152 | 806.886 | 807.151 | 799.344 |
| US$ estimados por mil turnos | 0,5283 | 0,5307 | 0,5256 | 0,5207 |
| US$ estimados na coleta | 0,6340 | 0,6369 | 0,6307 | 0,6248 |

Cada coluna inclui 1.200 gerações iniciais. Os reparos incluem as correções de granularidade. Não houve chamada para verificação semântica pelo modelo, recusa, esclarecimento indevido, exceção, nova tentativa de API ou lacuna de custo. As [tarifas do projeto](../src/telemetry.py) estimam US$ 2,5264 somando as duas coletas. Na segunda, os intervalos de 95% da diferença incluíram zero para mediana (−0,49 a +0,07 s), p95 (−0,95 a +0,58 s) e custo por mil turnos (−0,0110 a +0,0008 US$).

## Reprodução

Validamos os [400 gabaritos congelados](gold_v32.json) antes de cada coleta no DuckDB de 211.824.495 internações em leitura. Usamos 480 s na validação local e 120 s no agente. Oito trabalhadores rodaram `gpt-6-luna` em Standard, contexto completo, esforço inicial `low` e limite de 8.192 tokens de saída por chamada. As sessões começaram sem histórico. A semente 6200 equilibrou quem respondia primeiro (200 por braço) e as sementes 6201–6203 embaralharam as perguntas. A ordem dentro do par foi invertida na segunda rodada e restaurada na terceira.

| Coleta | Versão do agente | Métricas publicadas |
|---|---|---|
| Inicial | [8b9d486](results/granularidade_luna_400/config.json) | [Rodadas](results/granularidade_luna_400/rodadas.csv) · [Taxas](results/granularidade_luna_400/taxas.csv) · [Intervalos](results/granularidade_luna_400/intervalos.csv) · [Pares](results/granularidade_luna_400/pares.csv) · [Turnos](results/granularidade_luna_400/turnos.csv) · [Reparos](results/granularidade_luna_400/revisoes.csv) |
| Corrigida | [c7c739b](results/granularidade_luna_400_v2/config.json) | [Rodadas](results/granularidade_luna_400_v2/rodadas.csv) · [Taxas](results/granularidade_luna_400_v2/taxas.csv) · [Intervalos](results/granularidade_luna_400_v2/intervalos.csv) · [Pares](results/granularidade_luna_400_v2/pares.csv) · [Turnos](results/granularidade_luna_400_v2/turnos.csv) · [Reparos](results/granularidade_luna_400_v2/revisoes.csv) |

A rodada 0 agrega as três rodadas. A e B identificam controle e regras. Os registros brutos são privados. Os resumos conferem hashes, pares, posições, modelos e notas. Para a primeira versão, o commit `208b888` inclui o sumarizador e mantém os mesmos arquivos de inferência que `8b9d486`.

```bash
# Nova coleta paga, com validação antes da inferência
out="eval/results/granularidade_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.terra_luna_400 --granularidade --executar "$out/rodada_standard"

# Somente em caso de interrupção, com o mesmo diretório e as mesmas fontes
# .venv/bin/python -m eval.terra_luna_400 --granularidade --retomar --executar "$out/rodada_standard"

# Reavaliação local dos registros privados. A última linha requer a base.
.venv/bin/python -m eval.resumo_terra_luna_400 "$out/rodada_standard" "$out"
.venv/bin/python -m eval.auditar_consistencia "$out/rodada_standard" "$out/revisoes.csv"
```
