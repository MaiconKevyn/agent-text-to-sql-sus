# Consistência entre pergunta e SQL no SIHRD9

**A revisão pelo Luna permanece opcional.** O agente acertou 1.174/1.200 turnos no controle e 1.176/1.200 com revisão. A diferença de +0,17 ponto percentual (IC de 95% de −0,83 a +1,25) é compatível com perda ou ganho. A mediana de tempo aumentou 1,34 s. No mesmo SQL inicial, oito alterações documentadas corrigiram três resultados e prejudicaram dois.

## Intervenção

O [agente](../src/agent.py) gera o SQL habitual e aplica as validações de leitura, filtros, indicadores e `EXPLAIN`. A [verificação](../src/consistency.py) seleciona perguntas com indícios de razão ou percentual, SQL com divisão ou janela e agregações ou agrupamentos com junção ou múltiplas consultas na árvore do DuckDB. Um caso dispensado não recebeu parecer semântico.

Na configuração B, o Luna confronta pergunta, histórico disponível e SQL validado com as regras do esquema, antes da execução. Ele pode manter, indicar incerteza ou apontar uma incompatibilidade específica e propor o SQL corrigido. As classes são denominador, granularidade e multiplicação de linhas. O revisor não recebe resultados, gabarito, IDs ou notas. Há no máximo uma revisão por turno. A substituição consome uma das duas oportunidades de reparo. A consulta proposta passa novamente pelos controles do agente. Se houver dúvida, falha na revisão ou consulta inválida, o agente usa a original validada. Ao substituir o SQL, descarta o gráfico, texto escalar e suposições do plano original.

Para ativar, defina `SQL_SEMANTIC_CHECK=1` e reinicie a API, ou use `TextToSQLAgent(semantic_check=True)`. O padrão é `0`. O [planejamento explícito](PLANO_SEMANTICO.md) ficou desligado nos dois braços. Decisions continua no roteamento de painéis. A geografia do chat permanece em `current`. Esta comparação não mede roteamento de painéis, esclarecimento nem continuidade de conversas.

## Avaliação de ponta a ponta

Em 24/12/2026 executamos o controle A e a intervenção B com `gpt-6-luna` em Standard. Usamos **n = 400 perguntas únicas e K = 3 rodadas**, com 100 por dificuldade, 1.200 turnos por braço e 2.400 posições registradas. As gerações são independentes, em sessões novas. O controle foi coletado junto com B. A coleta anterior usava Flex e teve esperas prolongadas. Os tempos e custos de serviços distintos não são diretamente comparáveis.

| Desfecho | Configuração | R1 / 400 | R2 / 400 | R3 / 400 | Média ± DP (%) | Total / 1.200 |
|---|---|---:|---:|---:|---:|---:|
| Acerto completo | A · padrão | 392 | 392 | 390 | 97,83 ± 0,29 | 1.174 |
| Acerto completo | B · revisão | 394 | 393 | 389 | 98,00 ± 0,66 | 1.176 |
| Resultado SQL aceito | A · padrão | 395 | 394 | 391 | 98,33 ± 0,52 | 1.180 |
| Resultado SQL aceito | B · revisão | 396 | 395 | 391 | 98,50 ± 0,66 | 1.182 |

O [avaliador](scoring.py) compara o resultado na base congelada, aceita colunas adicionais e exige ação correta, texto não vazio e ressalvas previstas para o acerto completo. Cada braço teve seis falhas por falta de ressalva. Com a mesma largura da referência, houve 879 e 886 resultados aceitos. Uma coincidência na base não estabelece equivalência semântica nem valida cada afirmação do texto.

- **Acerto completo.** Ambos passaram em 1.158 pares e falharam em oito. B passou sozinho em 18 e A em 16. Nas três rodadas somadas, 13 perguntas melhoraram, 12 pioraram e 375 empataram. A acertou 381 perguntas sempre e B, 384.
- **Resultado SQL.** Foram 16 ganhos e 14 perdas (+0,17 p.p., IC de 95% de −0,75 a +1,17).
- **Incerteza.** A média e o desvio-padrão amostral usam os três percentuais de rodada. Para B menos A, usamos 10.000 reamostragens de IDs com reposição dentro de cada dificuldade (semente 6204), preservando as seis observações de cada pergunta. Os limites são os percentis 2,5 e 97,5.

| Acerto completo por recorte | n | A · padrão (%) | B · revisão (%) | Revisões |
|---|---:|---:|---:|---:|
| Fácil | 100 | 99,67 ± 0,58 | 99,00 ± 1,00 | 5 |
| Média | 100 | 99,33 ± 1,15 | 99,00 ± 1,00 | 105 |
| Difícil | 100 | 98,00 ± 1,00 | 97,67 ± 0,58 | 263 |
| Muito difícil | 100 | 94,33 ± 1,53 | 96,33 ± 1,53 | 297 |
| Herdadas | 301 | 98,45 ± 0,51 | 98,12 ± 0,38 | 472 |
| Etapa 5.4 | 99 | 95,96 ± 2,67 | 97,64 ± 1,54 | 198 |
| Sem exemplo literal do prompt | 399 | 97,83 ± 0,29 | 97,99 ± 0,66 | 670 |
| Também sem 28 perguntas do estudo de 2026 | 371 | 97,66 ± 0,31 | 97,93 ± 0,56 | 657 |

Os recortes se sobrepõem. Nas muito difíceis foram 283 contra 289 acertos em 300 (+2,00 p.p., IC de 95% de −1,67 a +5,67). É uma análise exploratória na [v3.2](sihrd9_v32.yaml), informada por erros anteriores. O [protocolo da etapa 6.2](ETAPA_6_2.md) e o teste independente permanecem separados.

## Auditoria sobre o mesmo SQL

A diferença entre braços inclui a variação de geração do Luna. Para examinar cada substituição, [executamos localmente](auditar_consistencia.py) o SQL anterior à revisão e comparamos seu resultado com o SQL final do mesmo turno, sem nova síntese. A auditoria mede só o resultado SQL.

Das 670 chamadas de revisão, 660 recomendaram manter, oito resultaram em alterações documentadas e uma terminou por tempo limite, com retorno à consulta original. Uma chamada ocorreu antes de falha na síntese de `gt_gt229`, sem parecer recuperável. Outros 527 turnos dispensaram revisão e três falharam antes da chamada. Entre os 660 pareceres de manutenção, sete resultados SQL divergiram da referência.

| Classe atribuída pelo Luna | Mudanças documentadas | Corrigiu resultado | Perdeu acerto | Manteve acerto |
|---|---:|---:|---:|---:|
| Granularidade | 3 | 3 | 0 | 0 |
| Denominador | 4 | 0 | 2 | 2 |
| Multiplicação de linhas | 1 | 0 | 0 | 1 |

- Em `s54_x39`, R3, a consulta somava repetições de procedimento na medida por AIH. A revisão separou as AIHs únicas das linhas de realização.
- Em `s54_x49`, R3, a revisão preservou a posição de 2021 mesmo quando o diagnóstico saiu dos 20 primeiros. Em `gt_gt212`, R1, limitou a saída à combinação com maior taxa.
- Em `s54_x15`, R1 e R3, a revisão incluiu internações locais no denominador de viagens interestaduais. Para o Acre, a referência usa 395 de 971 saídas (40,68%). Acrescentar atendimentos na própria UF reduz a porcentagem para 0,81%. As duas consultas originais passavam.

As três correções de granularidade sugerem testar uma revisão limitada a esse problema em perguntas inéditas. A seleção dessa classe após examinar os resultados não demonstra ganho.

## Recursos e falhas

| Medida | A · padrão | B · revisão |
|---|---:|---:|
| Ação correta e execução com resultado registrado | 1.196 | 1.196 |
| Recusas / esclarecimentos indevidos | 1 / 0 | 0 / 0 |
| Exceções finais | 3 | 4 |
| Gerações / revisões / reparos convencionais / sínteses | 1.200 / 0 / 6 / 632 | 1.200 / 670 / 14 / 636 |
| Tempo médio / mediana / p95 (s) | 7,56 / 5,96 / 13,85 | 11,39 / 7,30 / 18,22 |
| Tokens medidos de entrada / saída | 16.403.829 / 808.056 | 25.121.449 / 929.235 |
| Chamadas sem custo registrado | 3 | 5 |
| Estimativa das chamadas medidas (US$) | 0,6460 | 0,8249 |
| Estimativa por mil turnos nos 1.192 pares com medição completa (US$) | 0,5389 | 0,6874 |

A mediana aumentou 1,34 s (IC de 95% de 0,99 a 1,67) e o p95 aumentou 4,37 s (3,11 a 5,40). Oito chamadas excederam o prazo na terceira rodada, incluindo uma revisão com retorno à consulta original em `s54_x35`. Sete falhas finais ficaram no denominador como erros. O executor sinalizou o limite de oito custos ausentes ao encerrar. Conferimos as 2.400 posições únicas, sem repetir os erros registrados. Os tempos incluem as esperas do serviço, algumas de aproximadamente 900 s. O custo total e o custo por mil turnos de todo o conjunto permanecem desconhecidos. As [tarifas do projeto](../src/telemetry.py) estimam somente uso registrado.

Excluindo os dois lados dos oito pares sem medição completa, houve 1.170 contra 1.173 acertos em 1.192. O recorte é uma análise de sensibilidade.

## Interrupção e reprodução

Validamos os [400 gabaritos congelados](gold_v32.json) no DuckDB em leitura com 211.824.495 internações, antes de iniciar e antes de retomar. A geração usou contexto completo, esforço inicial `low`, oito trabalhadores e até 8.192 tokens de saída por chamada. O prazo de consulta do agente foi 120 s. Para a validação local das referências usamos 480 s. A semente 6200 equilibrou a primeira posição (200 por braço). As sementes 6201–6203 embaralharam as perguntas. A segunda rodada inverteu a ordem dentro do par e a terceira restaurou a ordem inicial.

Na primeira rodada, uma previsão não finita interrompeu a pontuação antes da gravação. A única posição ausente entre as 738 já percorridas era `gt_gt230` do controle. Entre a [configuração inicial](results/consistencia_luna_400/config_inicial.json) (`03ff81a`) e a [retomada](results/consistencia_luna_400/config.json) (`0817cef`), só mudou o hash de `eval/scoring.py`. O avaliador passou a reprovar previsões não finitas e continuou rejeitando referências não finitas. As 737 notas existentes foram conferidas e os registros preservados byte a byte. O agente, a seleção e as referências ficaram congelados.

A coleta completou a posição sem registro com uma nova execução, que passou. Não temos a consulta, tempo ou custo da tentativa perdida. Os totais consideram as 2.400 posições registradas. Se contarmos a tentativa perdida como falha no lugar do reteste, o controle teria 1.173 acertos e a diferença seria +0,25 p.p. (IC de 95% de −0,75 a +1,33). A interpretação permanece a mesma.

```bash
# Coleta paga em pasta nova com validação prévia pelo executor
out="eval/results/consistencia_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.terra_luna_400 --consistencia --executar "$out/rodada_standard"

# Somente em caso de interrupção com as mesmas fontes e configurações
# .venv/bin/python -m eval.terra_luna_400 --consistencia --retomar --executar "$out/rodada_standard"

# Reavaliação sem API. A segunda linha requer o SIHRD9 local.
.venv/bin/python -m eval.resumo_terra_luna_400 "$out/rodada_standard" "$out"
.venv/bin/python -m eval.auditar_consistencia "$out/rodada_standard" "$out/revisoes.csv"
```

Publicamos [métricas por turno](results/consistencia_luna_400/turnos.csv), [rodadas](results/consistencia_luna_400/rodadas.csv), [médias e desvios](results/consistencia_luna_400/taxas.csv), [pares por pergunta](results/consistencia_luna_400/pares.csv), [intervalos](results/consistencia_luna_400/intervalos.csv) e [auditoria das alterações](results/consistencia_luna_400/revisoes.csv). A rodada 0 agrega as três rodadas. Os campos `known_*` somam apenas medições disponíveis. SQL gerado, respostas e dados brutos ficam fora do Git.
