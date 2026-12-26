# Execuções da avaliação

Na [ablação com diagnóstico do Decisions](../DIAGNOSTICO_LUNA.md), quatro políticas compartilharam 1.200 respostas iniciais novas (400 perguntas × 3 rodadas). O agente original e a seleção estrutural passaram em 1.187 turnos. Com a seleção do Decisions, o Luna passou em 1.186 com ou sem o parecer. As duas revisões perderam o mesmo acerto e não corrigiram os dois erros selecionados, ambos da mesma pergunta. Mantivemos o chat inalterado.

**26/12/2026** · [Ablação do agente Luna na v3.2](../ABLACAO_LUNA.md). Três variantes, 400 perguntas e três rodadas por variante. Decisions encaminhou cinco divergências para revisão e nenhuma das 126 revisões em B e C mudou a nota final.

Compare apenas medições do mesmo conjunto, versão, base e recorte.
A série histórica anterior à SIHRD9 usa outro esquema, outro critério e outras referências.
A coluna de execução considera apenas casos com SQL. A coluna geral inclui as exigências de texto.
O controle tem conjunto e denominador próprios.

| # | quando | conjunto | modelo | casos | geral | execução | recusa | nota |
|---|---|---|---|---|---|---|---|---|
| [15](eval_015/resumo.md) | 2026-12-18 19:21 | sihrd9-controle-v1 | `gpt-6-luna` | 12 | 100.0% | 100.0% | 100.0% | Etapa 2.4 controle |
| [14](eval_014/resumo.md) | 2026-12-18 18:35 | sihrd9-controle-v1 | `gpt-6-luna` | 12 | 100.0% | 100.0% | 100.0% | Etapa 2.3 controle |
| [13](eval_013/resumo.md) | 2026-12-18 17:08 | sihrd9-controle-v1 | `gpt-6-luna` | 12 | 100.0% | 100.0% | 100.0% | Etapa 2.2 controle |
| [12](eval_012/resumo.md) | 2026-12-18 13:15 | sihrd9-controle-v1 | `gpt-6-luna` | 12 | 100.0% | 100.0% | 100.0% | Etapa 2.1 controle |
| [11](eval_011/resumo.md) | 2026-12-18 12:32 | sihrd9-v2.2 | `gpt-6-luna` | 272 | 91.9% | 91.7% | 100.0% | Etapa 2, SIHRD9 v2.2, sem decision models |
| [10](eval_010/resumo.md) | 2026-12-18 12:18 | sihrd9-controle-v1 | `gpt-6-luna` | 12 | 100.0% | 100.0% | 100.0% | Etapa 2 – controle |
| [9](eval_009/resumo.md) | 2026-12-18 12:11 | sihrd9-v2.2 | `gpt-6-luna` | 272 | 95.6% | 95.5% | 100.0% | Reavaliação offline da execução 7 · mesmas respostas |
| [8](eval_008/resumo.md) | 2026-12-18 12:09 | sihrd9-v2.1 | `gpt-6-luna` | 272 | 94.9% | 94.7% | 100.0% | Reavaliação offline da execução 7 · mesmas respostas |
| [7](eval_007/resumo.md) | 2026-12-18 12:06 | sihrd9-v2 | `gpt-6-luna` | 272 | 91.5% | 91.4% | 100.0% | SIHRD9 v2 · baseline antes da refatoração |
| [6](eval_006/resumo.md) | 2026-12-18 12:01 | sihrd9-controle-v1 | `gpt-6-luna` | 12 | 100.0% | 100.0% | 100.0% | Controle separado · primeira medição |
| [5](eval_005/resumo.md) | 2026-08-01 21:01 | legado | `gpt-5-mini` | 237 (parcial) | 70.9% | 70.9% | excluída |  |
| [4](eval_004/resumo.md) | 2026-08-01 20:44 | legado | `gpt-5-mini` | 6 (parcial) | 100.0% | 100.0% | excluída | só respondíveis |
| [3](eval_003/resumo.md) | 2026-08-01 20:35 | legado | `gpt-5-mini` | 272 | 72.8% | 73.4% | 68.6% |  |
| [1](eval_001/resumo.md) | 2026-07-26 13:06 | legado | `gpt-5-mini` | 272 | 73.2% | 72.2% | 80.0% | medição herdada de eval/eval_report.json, antes da reorganização |
