# Quando consultar o Decisions antes da revisão do Luna?

**Com as regras existentes, consultar o Decisions em 529 SQLs inconclusivos corrigiu três erros e não piorou nenhuma resposta.** O custo estimado de triagem e revisão foi de US$ 0,1051 nos 1.862 turnos. As regras sozinhas recuperaram os mesmos três por US$ 0,0329. Consultar somente nas quatro violações locais também recuperou os mesmos três, por US$ 0,0334.

Uma segunda política exploratória identificou riscos pela estrutura do SQL. Recuperou quatro respostas com o Decisions e duas sem ele. O resultado ainda não justifica mudar o chat.

[Resultados por rodada](results/selecao_hibrida/metricas.csv) · [Contrastes](results/selecao_hibrida/contrastes.csv) · [Seleção por turno](results/selecao_hibrida/turnos.csv) · [Sinais locais](results/selecao_hibrida/sinais.csv) · [Recursos](results/selecao_hibrida/recursos.csv) · [Desempates](results/selecao_hibrida/desempates.csv)

## Resultado das 124 revisões por política

A referência teve 1.711 acertos e 151 falhas. A tabela compara as notas completas de cada política com a resposta original. Os ganhos e perdas na concordância dos resultados SQL coincidiram com os da nota completa. A estimativa de API inclui seleção, revisão e eventual síntese. A reanálise não gerou cobranças.

| Política | Consultas ao Decisions | Erros entre os 124 | Corrigiu | Piorou | Acertos finais | US$ triagem | US$ revisão | US$ total | US$ por mil turnos |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Regras existentes | 0 | 13 | 3 | 0 | 1.714 | 0 | 0,03288 | 0,03288 | 0,01766 |
| Confirmar somente violações | 4 | 13 | 3 | 0 | 1.714 | 0,00042 | 0,03297 | 0,03339 | 0,01793 |
| Consultar nos inconclusivos | 529 | 12 | 3 | 0 | 1.714 | 0,07183 | 0,03328 | 0,10511 | 0,05645 |
| Risco estrutural sem Decisions | 0 | 13 | 2 | 0 | 1.713 | 0 | 0,03612 | 0,03612 | 0,01940 |
| Risco estrutural com Decisions | 887 | 13 | 4 | 0 | 1.715 | 0,15484 | 0,04041 | 0,19525 | 0,10486 |
| Decisions em todos os SQLs | 1.861 | 20 | 6 | 0 | 1.717 | 0,27682 | 0,04543 | 0,32225 | 0,17306 |

Os dois últimos totais incluem apenas custos conhecidos. Faltou telemetria de cobrança em duas falhas HTTP 503, tratadas como ausência de alerta. Os valores excluem geração inicial comum, computação local e infraestrutura. Usamos os custos históricos por etapa, com cache observado. As latências em [recursos](results/selecao_hibrida/recursos.csv) medem as etapas, sem simular a fila de atendimento. A fase D mede o Decisions e B mede a revisão neutra com execução e síntese quando necessárias.

## Como isolamos a seleção

Reanálise retrospectiva de 20/12/2026 sobre `831f902`. Mantivemos os 1.200 turnos da v3.2 e as 662 continuações geográficas, incluindo uma recusa sem SQL que permaneceu inalterada. Reutilizamos as [revisões neutras já executadas pelo Luna](REVISAO_PAREADA.md), com o mesmo resultado para qualquer política que escolha o mesmo SQL. Não fornecemos diagnóstico nem gabarito ao revisor. Não houve nova recusa ou revisão adicional. Os dois controles reproduzem exatamente a [seleção anterior](SELECAO_REVISAO.md).

Cada política reservou 22, 19 e 22 revisões na v3.2 e 13, 25 e 23 na geografia. O orçamento conta revisões, inclusive quando o Luna mantém o SQL. As cotas são fixas e independem das respostas do Decisions nesta reanálise. O desempate usa o mesmo hash com semente 6204 da comparação anterior. As notas só entram depois de selecionar os turnos.

1. **Regras existentes** (`rules`). Priorizamos as quatro violações, depois os casos sem cobertura, depois os que passaram em checagens parciais.
2. **Confirmação** (`confirm`). Consultamos o Decisions só nas quatro violações. Uma foi confirmada e as outras três saíram da seleção. Completamos com 62 SQLs inconclusivos e 61 aprovados parcialmente.
3. **Inconclusivos** (`uncovered`). As quatro violações vão direto à revisão. Consultamos o Decisions apenas nos 529 casos sem cobertura. Priorizamos os 15 alertas resultantes e completamos com 44 inconclusivos sem alerta e 61 aprovados parcialmente. Usamos o critério de encaminhamento do [protocolo 6.2](ETAPA_6_2.md). O preenchimento de vagas, a revisão neutra e a ausência de veto tornam este teste distinto da avaliação confirmatória do agente.
4. **Estrutura** (`structure` e `hybrid`). Criamos um filtro retrospectivo para identificar riscos mesmo quando uma verificação parcial passou. Após enviar as quatro violações diretamente ao Luna, marcamos SQLs com OR, CASE, divisão, janela, agregado com FILTER, múltiplos SELECT ou falha de análise sintática. Sem Decisions as 120 vagas restantes vão para esse grupo por desempate. Com Decisions consultamos apenas os 887 marcados, priorizamos os 88 alertas e completamos com 32 dos demais marcados.
5. **Triagem completa** (`all`). Todos os 1.861 SQLs passam pelo Decisions. Os 124 alertas ocupam as vagas.

## Quais correções dependeram do seletor?

As regras existentes e as duas primeiras combinações recuperaram o intervalo de CID de diabetes (`cid_diabetes_permanencia`, rodada 3) e a idade neonatal em dois turnos de `geo42_10` (rodadas 2 e 3). As duas revisões geográficas vieram do preenchimento de vagas. Nenhum dos 15 alertas nos inconclusivos se converteu em correção. Os 661 SQLs geográficos tinham passado em pelo menos uma verificação local e nenhum apresentava violação segundo essas regras.

Na triagem estrutural, o Luna recuperou o mesmo intervalo de diabetes e, por alertas do Decisions, as entradas e altas por ano (`s54_x30`), o denominador da média móvel (`gt_gt216`) e os filtros de dengue em Sergipe (`geo42_09`). A estrutura sem Decisions recuperou diabetes e `s54_x35`. Assim, o Decisions acrescentou três correções e deixou de selecionar uma que o controle estrutural recuperava. A diferença líquida foi de dois acertos (+0,11 p.p., IC de 95% de −0,11 a +0,32). Frente à triagem completa, o filtro estrutural deixou de recuperar dois turnos de regiões de saúde homônimas (`geo42_08`) e reduziu o custo conhecido em 39,4%.

| Política | Ganhos por rodada | Ganhos v3.2 / geografia | SQLs alterados | Regressões |
|---|---|---|---:|---:|
| Inconclusivos | 0 / 1 / 2 | 1 / 2 | 6 | 0 |
| Risco estrutural com Decisions | 0 / 2 / 2 | 3 / 1 | 9 | 0 |

Os intervalos usam 10.000 reamostragens por pergunta dentro de cada conjunto, condicionadas à seleção fixa. Em 10.000 desempates alternativos, a política dos inconclusivos teve média de 2,36 ganhos e 0,19 perda. A estrutural com Decisions teve 4,23 e 0,02. Zero regressão na seleção fixa não garante ausência de perdas em novas amostras. Os casos eram conhecidos ao criar o filtro estrutural. Permanecem as limitações dos [comparadores](REVISAO_PAREADA.md), inclusive na geografia. O teste não estabelece equivalência semântica ou ganho em perguntas inéditas.

## Reprodução

O [script](selecao_hibrida.py) recalcula a seleção e as métricas sem consultar a API.

```bash
.venv/bin/python -m eval.selecao_hibrida
```

Com os registros privados, acrescente `--auditar` para revalidar a coleta, reaplicar as regras e reconstruir os sinais de estrutura a partir das árvores sintáticas do DuckDB. Em `turnos.csv`, a coluna de cada política informa o motivo da revisão ou fica vazia. O sufixo `_call` indica quando o parecer seria consultado. O turno sem SQL fica fora desse arquivo e entra nos denominadores completos. Em `metricas.csv`, A indica a resposta original e B a resposta final da política. Em `contrastes.csv`, o efeito é o destino menos a origem.
