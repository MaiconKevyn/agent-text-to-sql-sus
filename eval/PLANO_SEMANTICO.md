# Planejamento semântico explícito com o Luna no SIHRD9

**O planejamento permanece opcional.** Em 23/12/2026, o Luna passou em 1.177 de 1.200 execuções com a configuração padrão e em 1.171 com o plano. A diferença foi de −0,50 ponto percentual (IC de 95% de −1,58 a +0,58). Não demonstramos ganho nem equivalência. A mediana de tempo aumentou 6,79 s.

## O que mudou

Na [geração inicial](../src/agent.py), o mesmo modelo preenche um [objeto estruturado](../src/llm.py) antes de escrever SQL na mesma chamada. Ele define população elegível, período, território, medida, numerador, denominador e granularidade. Campos inaplicáveis admitem `null`. Em esclarecimentos e recusas o plano inteiro pode ser nulo. O plano inicial fica disponível em `AgentResult.initial_plan`. Uma tentativa de reparo posterior pode mudar a consulta.

O controle A manteve o contrato de geração anterior. B acrescentou a instrução e os campos do plano. Ambos usaram contexto completo, o mesmo vínculo de valores, geografia `current`, esforço inicial `low`, até dois reparos, a mesma síntese e os mesmos limites. O plano não exige consulta exploratória nem chamada adicional. Preservamos Decisions no roteamento de painéis e as demais políticas de decisão. As 400 perguntas isoladas não medem o roteamento de painéis nem a continuidade de conversas.

Para ativar o recurso no chat, use `SQL_SEMANTIC_PLAN=1` no ambiente e reinicie a API. O padrão é `0`. Em Python, use `TextToSQLAgent(semantic_planning=True)`. O teste pareado define a opção em cada braço independentemente do padrão do ambiente.

## Comparação pareada

Usamos as [400 perguntas únicas da v3.2](sihrd9_v32.yaml), 100 por dificuldade, com **n = 400 e K = 3**. Cada sessão começou sem histórico. São 1.200 execuções por configuração do mesmo modelo, 2.400 no conjunto. Executamos novamente o controle porque o agente mudou desde a [avaliação anterior](TERRA_LUNA_400.md), que registrou 1.173 acertos do Luna. Usar aquele valor como controle misturaria o efeito do plano com outras mudanças.

Cada célula de rodada conta acertos em 400. A média e o desvio-padrão amostral usam os três percentuais por rodada. O [avaliador](scoring.py) aceita colunas adicionais quando recupera o resultado pedido. O acerto completo exige também ação correta, resposta não vazia e as ressalvas previstas.

| Métrica | Configuração | R1 | R2 | R3 | Média ± DP (%) | Total / 1.200 |
|---|---|---:|---:|---:|---:|---:|
| Acerto completo | A · padrão | 388 | 394 | 395 | 98,08 ± 0,95 | 1.177 |
| Acerto completo | B · plano | 390 | 388 | 393 | 97,58 ± 0,63 | 1.171 |
| Resultado SQL aceito | A · padrão | 391 | 396 | 396 | 98,58 ± 0,72 | 1.183 |
| Resultado SQL aceito | B · plano | 392 | 391 | 394 | 98,08 ± 0,38 | 1.177 |

Em 1.158 pares ambos acertaram e em dez ambos falharam. O plano recuperou 13 acertos e perdeu 19. Por pergunta, houve nove com saldo positivo, 12 com saldo negativo e 379 empatadas nas três rodadas somadas. Acertaram sempre 384 perguntas no controle e 383 com plano.

O resultado SQL teve 11 ganhos e 17 perdas (−0,50 p.p., IC de 95% de −1,58 a +0,50). Com a mesma largura da referência, foram 879 e 880 resultados aceitos, respectivamente. Em cada braço seis respostas com resultado aceito omitiram uma ressalva. Os intervalos usam 10.000 reamostragens pareadas de IDs dentro da dificuldade (semente 6204), preservando as seis observações por pergunta e calculando B menos A. Três rodadas medem variação nas mesmas perguntas. A v3.2 é de desenvolvimento e esta análise exploratória é separada do [protocolo confirmatório](ETAPA_6_2.md).

| Acertos completos por recorte | n | Padrão (%) | Plano (%) |
|---|---:|---:|---:|
| Fácil | 100 | 99,33 ± 0,58 | 99,33 ± 1,15 |
| Média | 100 | 98,33 ± 1,15 | 99,00 ± 1,00 |
| Difícil | 100 | 98,00 ± 1,00 | 97,67 ± 0,58 |
| Muito difícil | 100 | 96,67 ± 3,21 | 94,33 ± 0,58 |
| Herdadas | 301 | 98,67 ± 0,66 | 98,67 ± 0,66 |
| Adicionadas na etapa 5.4 | 99 | 96,30 ± 2,10 | 94,28 ± 0,58 |
| Sem o exemplo do prompt | 399 | 98,08 ± 0,95 | 97,58 ± 0,63 |
| Também sem 28 perguntas do estudo de 2026 | 371 | 97,93 ± 1,02 | 97,39 ± 0,68 |

Os recortes se sobrepõem. As 99 adições concentraram a diferença líquida (286 contra 280 em 297 execuções). Nas muito difíceis o placar foi 290 contra 283 em 300. A análise por dificuldade é descritiva.

## O que mudou em casos concretos

- **Consulta a catálogo, `s54_f14`.** O controle recusou duas vezes converter um código municipal de seis para sete dígitos. O plano consultou o catálogo e acertou nas três rodadas.
- **Denominador, `s54_x15`.** O controle acertou em duas rodadas. Os três planos incluíram atendimentos na própria UF entre as saídas de residentes do Acre para outros estados. Na segunda rodada isso produziu 395/49.054 (0,81%) para Rondônia. A referência usa 395/971 (40,68%). O erro já aparecia na definição da população de referência.
- **Granularidade, `s54_x43`.** O controle acertou três vezes. A referência tem cinco códigos de procedimento elegíveis e cinco hospitais. Na primeira e na terceira rodadas, o SQL com plano voltou às linhas de procedimento e contou 49 ocorrências como códigos. Na segunda, o plano pediu CNES distintos, mas o SQL contou valores distintos de uma contagem já filtrada para um, retornando um hospital.

Uma próxima comparação poderia verificar se o SQL preserva a população do denominador ou a unidade da contagem após uma junção. Convém testar um desses mecanismos por vez em perguntas novas, mantendo a referência congelada.

## Operação e falhas

| Medida agregada | Padrão | Plano |
|---|---:|---:|
| Ação correta e SQL executado registrado | 1.198 | 1.196 |
| Recusas / esclarecimentos indevidos | 2 / 0 | 1 / 0 |
| Exceções | 0 | 3 |
| Gerações / reparos / sínteses | 1.200 / 11 / 632 | 1.200 / 9 / 635 |
| Novas tentativas Flex | 38 | 92 |
| Tempo médio / mediana / p95 (s) | 34,06 / 20,88 / 58,27 | 53,65 / 27,67 / 327,82 |
| Tokens de entrada medidos | 16.502.449 | 16.946.176 |
| Tokens de saída medidos | 789.630 | 1.031.967 |
| Estimativa nas chamadas medidas (US$) | 0,331312 | 0,405984 |
| Chamadas sem custo registrado | 0 | 3 |
| Estimativa por mil execuções, conjunto inteiro (US$) | 0,2761 | desconhecida |

B registrou um plano nos 1.196 turnos com ação SQL. Não há objeto inicial no relatório de exceções. A mediana aumentou 6,79 s (IC de 95% de 5,58 a 8,22). As esperas de Flex somaram 11.400 e 27.600 segundos entre trabalhadores concorrentes e afetam o p95. Nos 1.080 pares sem novas tentativas nem exceções, as medianas foram 19,20 e 25,07 s. Esse recorte posterior não isola o efeito do serviço.

Cada rodada teve uma falha de API em B. Na primeira ocorreu um `BadRequestError` na síntese de `s54_x38` após a execução da consulta. Nas demais, houve `RateLimitError` na geração de `gt_gt162` e `s54_x48`. O avaliador conservou as três como falhas sem resultado pontuável. Retirando os dois lados desses três pares apenas como análise de sensibilidade, A passou em 1.174/1.197 e B em 1.171/1.197 (−0,25 p.p.). Nesses pares com medição completa, a estimativa por mil execuções foi de US$ 0,2761 e US$ 0,3389. O gasto total permanece desconhecido. Usamos as [tarifas do avaliador](terra_luna_400.py), sem imputar preço zero.

## Reprodução e auditoria

Validamos as [400 referências congeladas](gold_v32.json) antes e depois da coleta no DuckDB de 211.824.495 internações em leitura. O limite para a validação local foi 480 s e o do agente, 120 s. Oito trabalhadores usaram apenas `gpt-6-luna` em Flex, com limite de 8.192 tokens de saída por chamada. A semente 6200 distribuiu a primeira posição entre A e B (200 cada). As sementes 6201–6203 embaralharam os IDs. A ordem dentro do par inverteu na segunda rodada e voltou à inicial na terceira.

A [configuração inicial](results/plano_luna_400/config_inicial.json) registra o HEAD anterior à gravação do código em Git. Seus 54 hashes conferem com `37875da`. Após a interrupção na primeira rodada, acrescentamos a retomada em `f49e92c`. Na [configuração da retomada](results/plano_luna_400/config.json) mudou somente o hash do executor entre os 54 arquivos. Preservamos os primeiros 763 registros byte a byte. Outra interrupção ocorreu após 1.574 registros. A retomada manteve todas as posições já gravadas, inclusive exceções. A reavaliação local conferiu 2.400 chaves únicas de pergunta, rodada e braço, os modelos e as notas. Chamadas interrompidas antes da gravação podem ficar fora da telemetria.

```bash
# Nova coleta paga. O executor valida os gabaritos antes da inferência.
out="eval/results/plano_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.terra_luna_400 --planejamento --executar "$out/rodada_flex"

# Apenas se houver interrupção, conserve o mesmo valor de out e as mesmas fontes.
# .venv/bin/python -m eval.terra_luna_400 --planejamento --retomar --executar "$out/rodada_flex"

# Reavaliação local dos registros privados dessa coleta, sem novas chamadas.
.venv/bin/python -m eval.resumo_terra_luna_400 "$out/rodada_flex" "$out"
```

Os arquivos públicos trazem [métricas por turno](results/plano_luna_400/turnos.csv), [rodadas](results/plano_luna_400/rodadas.csv), [médias e desvios](results/plano_luna_400/taxas.csv), [pares por ID](results/plano_luna_400/pares.csv) e [intervalos](results/plano_luna_400/intervalos.csv). A rodada 0 agrega as três rodadas. Os campos `known_*` acumulam apenas medições disponíveis. Planos, SQL gerado, respostas e registros brutos ficam fora do Git.
