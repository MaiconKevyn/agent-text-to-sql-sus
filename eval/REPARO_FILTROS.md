# O que o agente corrigiu depois dos alertas do Decisions?

**O Luna recuperou dois acertos na v3.2 e três nas continuações geográficas a partir dos alertas do Decisions. Nenhum acerto virou erro pelo comparador após a revisão.** Se o agente recusasse quando o alerta persistisse, restariam um e três ganhos, com 55 e 44 respostas antes aprovadas bloqueadas. Em 98 dessas 99 perdas, o gerador devolveu o mesmo SQL. O risco observado veio principalmente da decisão de recusar.

[Por turno](results/reparo_filtros/turnos.csv) · [Rodadas e intervalos](results/reparo_filtros/metricas.csv) · [Tempos](results/reparo_filtros/tempos.csv) · [Verificação](results/reparo_filtros/config.json) · [Reparo](results/reparo_filtros/reparo.json)

## Efeito adicional do Decisions

A comparação mantém as revisões locais iguais dos dois lados. A primeira pontuação avalia o resultado executado e a resposta após uma tentativa de reparo. A segunda aplica também a recusa prevista no [protocolo 6.2](ETAPA_6_2.md) se a nova verificação ainda encontrar uma violação. Cada coluna mede a mudança em relação às regras locais com a mesma política de entrega.

| Medida | Luna v3.2 | Após esclarecimento |
|---|---:|---:|
| Turnos originais | 1.200 | 662 |
| Falhas / acertos iniciais | 27 / 1.173 | 124 / 538 |
| Falhas com SQL encaminhadas / acertos encaminhados | 26 / 1.170 | 123 / 538 |
| Alertas em falha / alertas em acerto | 5 / 57 | 14 / 47 |
| Precisão do alerta | 8,1% | 23,0% |
| SQLs que mudaram textualmente / alertas | 4/62 | 9/61 |
| Ganhos / perdas após reparo | **2 / 0** | **3 / 0** |
| Variação em p.p. e IC de 95% | +0,17 [0,00 a +0,42] | +0,45 [0,00 a +1,20] |
| Ganhos / perdas com recusa por alerta persistente | **1 / 55** | **3 / 44** |
| Variação em p.p. e IC de 95% | −4,50 [−6,25 a −2,92] | −6,19 [−11,30 a −2,11] |

A v3.2 tem 23 divergências de resultado e quatro falhas de texto sobre cobertura. Nenhum dos quatro erros de texto gerou alerta. A avaliação geográfica contém 123 divergências e uma recusa sem SQL, preservada. Nela, 49 divergências originais são sensíveis à convenção de comparação, conforme a [auditoria anterior](GEO_CORRIGIDA.md). Mantivemos todos os rótulos. Um alerta sobre uma resposta reprovada não prova que o diagnóstico esteja certo. A classe abaixo é a escolha do modelo.

| Conjunto e classe | Alertas em falha | Falsos positivos | Correções antes da recusa | Ganhos / perdas com recusa |
|---|---:|---:|---:|---:|
| v3.2 · população | 1 | 48 | 1 | 1 / 46 |
| v3.2 · denominador | 4 | 8 | 1 | 0 / 8 |
| v3.2 · escopo | 0 | 1 | 0 | 0 / 1 |
| Geografia · população | 13 | 47 | 2 | 2 / 44 |
| Geografia · denominador | 0 | 0 | 0 | 0 / 0 |
| Geografia · escopo | 1 | 0 | 1 | 1 / 0 |

### O que mudou nos SQLs

- **Entradas e altas** (`s54_x30`, rodada 2). O modelo marcou população. O reparo separou os eventos por ano de entrada e de alta antes de calcular a mudança de sinal do saldo. É uma correção temporal. A classe sugerida foi imprecisa.
- **Média móvel de mortalidade no RS** (`gt_gt216`, rodada 2). O Luna trocou a razão entre somas da janela pela média das taxas anuais. A consulta passou. O Decisions voltou a apontar denominador e a política de recusa descartaria essa correção.
- **Saídas interestaduais** (`s54_x15`, três rodadas). O Decisions detectou o problema de denominador nas três. O gerador manteve as internações na própria UF no divisor. Nenhum ganho.
- **Recém-nascidos no Acre** (`geo42_10`). Na rodada 1 por hospital em B e na rodada 3 por residência em C, o reparo trocou idade zero em anos por 0 a 27 dias na admissão. Na rodada 2 por residência em A, usou a alta para calcular a idade e a nova verificação aceitou o SQL ainda divergente.
- **Dengue em Sergipe** (`geo42_09`, rodada 3 por hospital em A). Os parênteses em torno das alternativas de diagnóstico fizeram o período e a UF valerem para ambas. A contagem caiu de 999.312 para 157. Uma análise local posterior procurou ano explícito e um OR na raiz do WHERE com diagnóstico em todos os ramos e data em apenas parte deles. Entre 1.861 SQLs, só esse caso foi marcado. A regra foi criada após observar a falha e não participou da intervenção.

Os ganhos adicionais representam quatro perguntas distintas. As perdas com recusa abrangem 32 perguntas da v3.2 e 11 geográficas. Antes da recusa, as mudanças de nota completa e de concordância SQL coincidiram. Os alertas em acertos foram frequentes, mas o gerador manteve a maioria dos SQLs e os demais continuaram a passar. Não houve revisão humana integral de equivalência ou da redação.

### Efeito total, incluindo regras

| Política | Acertos v3.2 | Acertos geográficos |
|---|---:|---:|
| Geração original | 1.173 | 538 |
| Reparo local | 1.174 | 538 |
| Reparo local e Decisions | 1.176 | 541 |
| Reparo local com recusa persistente | 1.171 | 538 |
| Reparo local e Decisions com recusa persistente | 1.117 | 497 |

As regras identificaram o corte do intervalo de diabetes em `cid_diabetes_permanencia` na rodada 3. O Luna incluiu os subcódigos E14. Em `s54_f04` os três SQLs corretos usavam a unidade original da idade. A regra continuou exigindo a idade em anos ou o nascimento. A recusa local perderia esses três acertos. Na política completa, a v3.2 ganha dois e perde 58 frente à geração original.

## Método e limites

Em 20/12/2026, partimos de `24c9f36` e das [três rodadas do Luna](TERRA_LUNA_400.md) e [continuações](GEO_CORRIGIDA.md). Reproduzimos as notas e conferimos os arquivos congelados antes da inferência. A v3.2 contém 400 perguntas. As continuações vêm de 37 pedidos com duas escolhas, três variantes e três rodadas, descontados quatro caminhos sem esclarecimento. A geração original é fixa. Houve inferência real do verificador e do reparador, seguida da execução no SIHRD9. O efeito da recusa é calculado sobre essas saídas. Não houve nova geração inicial, nem três agentes independentes. O teste é exploratório, separado da seleção e das hipóteses confirmatórias da v3.1.

1. Aplicamos as [regras existentes](regras_semanticas.py) antes de consultar o modelo. Um teste de campo ou data não assegura a população e o divisor. Por isso, em contraste com o [roteamento anterior](REGRAS_LUNA.md), todos os SQLs sem violação passaram pela revisão restrita, inclusive 667 da v3.2 e 661 da geografia com checagens locais aprovadas. Todos os 19 alertas em falhas do Decisions vieram dessas checagens parciais. Nos 529 SQLs sem cobertura, houve 15 falsos positivos e nenhuma detecção. Mudaram também o glossário e a rubrica.
2. O [verificador](filtros.py) recebeu apenas pergunta, escolha quando aplicável, SQL, esquema e glossário. Uma escolha explícita entre aceitar, população, denominador, escopo ou incerteza. Sem limiar, sem ID, resultado, resposta anterior ou referência. Ordem embaralhada com semente 6901 e oito trabalhadores. Duas falhas HTTP 503 e dez escolhas de incerteza preservaram o original. Cada chamada do Decisions teve limite de dois segundos sem repetição.
3. O [reparador](reparo_filtros.py) recebeu a classe sugerida como hipótese, o SQL, a solicitação e o dicionário do agente, sem gabarito. Usamos GPT-6 Luna Standard no Decisions e no reparo. Permitimos manter o SQL e uma única revisão semântica dentro do orçamento total de dois reparos. O agente aplicou validação, plano, execução somente leitura e síntese. Os 127 candidatos executaram. Nos quatro alertas locais repetimos as regras. Nos 123 do Decisions repetimos as regras e, sem violação, o Decisions. As recusas simuladas incluem os SQLs aprovados pelo comparador que voltaram a gerar alerta.
4. O [sumarizador](resumo_reparo_filtros.py) liga as saídas aos gabaritos. Cada contraste conta pares erro → acerto e acerto → erro. O IC percentil usa 10 mil reamostragens por pergunta inteira em cada conjunto, semente 6204, preservando variantes, escolhas e repetições. Os intervalos antes da recusa incluem zero. Nenhum resultado demonstra segurança ou benefício fora das perguntas conhecidas.

### Execução e custo adicional

| Etapa | n | Média (s) | Mediana (s) | p95 (s) |
|---|---:|---:|---:|---:|
| Verificação v3.2 | 1.196 | 0,267 | 0,259 | 0,351 |
| Reparo v3.2 | 66 | 8,280 | 8,265 | 14,589 |
| Verificação geográfica | 661 | 0,269 | 0,259 | 0,359 |
| Reparo geográfico | 61 | 8,282 | 7,795 | 13,926 |

O reparo inclui nova verificação, execução e síntese até para respostas que seriam recusadas. A medição cobre o trabalho adicional com cache e concorrência locais. Na v3.2, 2.845.790 tokens de entrada e 73.650 de saída somaram US$ 0,2390 conhecidos. Na geografia, 1.949.970 e 55.635 somaram US$ 0,1432. São cerca de US$ 0,199 e US$ 0,216 conhecidos por mil turnos originais. As duas falhas de serviço não tiveram custo informado. Antes da coleta válida, o SDK não interpretou as primeiras 64 respostas por causa do tipo solicitado ao cliente HTTP. Descartamos o bloco inteiro, diagnosticamos o problema em duas chamadas e reiniciamos com a mesma rubrica e ordem, antes dos reparos. Os custos dessas tentativas também ficam fora do total conhecido.

**Decisão para o agente.** Manter o chat atual. Em dados inéditos, comparar a revisão focal com uma segunda leitura do próprio gerador sob o mesmo orçamento. Separar a revisão da decisão de recusar. A repetição do alerta pelo mesmo verificador fornece pouca evidência adicional quando o SQL não mudou. A regra local de escopo merece avaliação independente antes de qualquer adoção.

## Reprodução

Os três comandos sem `--executar` não chamam modelos. A coleta depende dos registros originais privados. Use uma pasta nova para não sobrescrever as medições.

```bash
out="eval/results/reparo_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.filtros "$out" &&
.venv/bin/python -m eval.filtros "$out" --executar &&
.venv/bin/python -m eval.reparo_filtros "$out" &&
.venv/bin/python -m eval.reparo_filtros "$out" --executar &&
.venv/bin/python -m eval.resumo_reparo_filtros "$out"
```

Em `metricas.csv`, `regra` compara regras com o original, `decisions` mede a contribuição adicional sobre as regras e `ambos` mede a intervenção completa frente ao original. `candidate` avalia a revisão e `final` desconta bloqueios. Em `turnos.csv`, `before` é sempre a nota original, `asymmetric_dates` é o diagnóstico posterior e `missing` marca chamadas sem custo conhecido.
