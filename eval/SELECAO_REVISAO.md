# Quais SQLs encaminhar para uma segunda leitura do Luna?

Com 124 revisões por seletor, o **Decisions recuperou seis respostas** e as **regras com preenchimento recuperaram três**. Nenhuma resposta correta piorou nessa seleção. Com quatro revisões, ambos corrigiram o mesmo erro. A diferença observada com 124 revisões concentrou-se na segunda rodada e depende de como preenchemos as vagas das regras.

[Seleções por turno](results/selecao_revisao/selecionados.csv) · [Métricas](results/selecao_revisao/metricas.csv) · [Intervalos](results/selecao_revisao/intervalos.csv) · [Desempates](results/selecao_revisao/desempates.csv) · [Recursos](results/selecao_revisao/recursos.csv) · [Confiança dos alertas](results/selecao_revisao/confianca.csv)

## Comparação no agente

Reanálise de 20/12/2026 sobre o commit `c8a2c6d`, sem novas chamadas pagas. A [coleta pareada](REVISAO_PAREADA.md) já tinha uma revisão neutra real do Luna para cada um dos 1.861 SQLs. Reaplicamos somente essas revisões aos turnos selecionados. O restante ficou com a resposta original, inclusive uma recusa sem SQL. Não houve diagnóstico no pedido de revisão, acesso ao gabarito, recusa automática ou nova tentativa. Uma seleção comum aos dois métodos recebe exatamente a mesma resposta revisada.

| Revisões por variante | Seletor | Erros entre selecionados | Acertos entre selecionados | Corrigiu | Piorou | Acertos finais em 1.862 |
|---:|---|---:|---:|---:|---:|---:|
| 0 | Original | — | — | 0 | 0 | 1.711 (91,89%) |
| 4 | Regras, apenas alertas | 1 | 3 | 1 | 0 | 1.712 (91,94%) |
| 4 | Decisions por confiança | 1 | 3 | 1 | 0 | 1.712 (91,94%) |
| 124 | Regras com preenchimento | 13 | 111 | 3 | 0 | 1.714 (92,05%) |
| 124 | Decisions, todos os alertas | 20 | 104 | 6 | 0 | 1.717 (92,21%) |
| 1.861 | Revisão universal, referência anterior | 150 | 1.711 | 21 | 4 | 1.728 (92,80%) |

Os ganhos e perdas são mudanças da nota completa em relação ao original. Nos dois orçamentos pareados, coincidiram com as mudanças de concordância dos resultados SQL. O comparador considera ressalvas obrigatórias na v3.2 e a perspectiva escolhida na geografia. As [limitações do comparador geográfico](GEO_CORRIGIDA.md) permanecem. Uma resposta reprovada pode conter uma alternativa válida. Não avaliamos equivalência semântica em outras bases.

## Como igualamos o orçamento

Sem um número de revisões especificado, usamos os dois totais de alertas observados. O orçamento conta oportunidades de revisar, inclusive quando o Luna mantém o SQL. As cotas são iguais por conjunto e rodada. A seleção usa os sinais guardados, sem ler as notas para ranquear. A definição das políticas é retrospectiva e as perguntas eram conhecidas.

- **Quatro revisões** · As [regras originais](regras_semanticas.py) alertaram apenas na v3.2, uma vez na primeira rodada, uma na segunda e duas na terceira. O Decisions usou os alertas de maior confiança em cada cota. Não interpretamos confiança como probabilidade calibrada. Este recorte não testa cobertura geográfica.
- **124 revisões** · O Decisions marcou 63 SQLs da v3.2 (22, 19 e 22) e 61 geográficos (13, 25 e 23). Os [123 alertas anteriores](REPARO_FILTROS.md) excluíam quatro SQLs examinados pelas regras. Ao avaliar os seletores separadamente, o Decisions também sinalizou um deles. Dois erros HTTP 503 e os pareceres incertos não geraram alertas.
- **Preenchimento das regras** · Priorizamos as quatro violações e depois 59 casos sem cobertura na v3.2. Na geografia, todos os 661 SQLs passaram nas verificações parciais. Preenchemos as 61 vagas entre esses empates. Usamos a ordem crescente do SHA-256 de `6204|group|id|round|choice|side`. As 120 vagas preenchidas não representam alertas das regras. A verificação posterior de datas assimétricas não participou.

## Quais erros foram recuperados

| Conjunto | Revisões por seletor | Regras, ganhos / perdas | Decisions, ganhos / perdas |
|---|---:|---:|---:|
| v3.2, 1.200 turnos | 63 | 1 / 0 | 3 / 0 |
| Geografia, 662 turnos | 61 | 2 / 0 | 3 / 0 |
| Rodada 1, ambos os conjuntos | 35 | 0 / 0 | 0 / 0 |
| Rodada 2, ambos os conjuntos | 44 | 1 / 0 | 4 / 0 |
| Rodada 3, ambos os conjuntos | 45 | 2 / 0 | 2 / 0 |

Com 124 revisões, oito turnos foram selecionados em comum. Houve uma correção compartilhada, cinco exclusivas do Decisions e duas exclusivas do preenchimento local. O saldo entre seletores foi de três respostas em 1.862 (+0,16 p.p., IC de 95% de −0,16 a +0,54). As duas exclusivas do preenchimento continuaram erradas com Decisions. Nenhuma resposta originalmente correta foi perdida.

- **Ambos** · Corrigiram o limite da faixa de CID de diabetes em `cid_diabetes_permanencia`, rodada 3. Foi o único ganho comum, também recuperado com quatro revisões.
- **Somente Decisions** · O Luna separou anos de entrada e alta em `s54_x30`, usou a média das taxas anuais em `gt_gt216`, distinguiu regiões de saúde por UF em dois turnos de `geo42_08` e aplicou estado e período a ambos os códigos de dengue em `geo42_09`.
- **Somente preenchimento local** · Em dois turnos de `geo42_10`, o Luna passou a medir os primeiros 28 dias de vida na admissão. As duas consultas haviam passado nas verificações locais.

O Decisions recuperou respostas em cinco perguntas distintas e a seleção local em duas. Entre as 124 revisões, o Luna alterou 18 SQLs na seleção do Decisions e seis na local. Todos executaram. As demais respostas foram mantidas.

## Incerteza e recursos

Os intervalos usam 10.000 reamostragens de perguntas por conjunto, com rodadas e ramos juntos, condicionadas às seleções fixas. Separadamente, em 10.000 sorteios uniformes sem reposição para resolver os empates locais nas mesmas cotas, observamos em média 2,38 correções e 0,23 perda. Os percentis de 2,5% e 97,5% foram 1 e 5 correções, 0 e 1 perda. O conjunto de alertas do Decisions ficou fixo. O estudo não estabelece superioridade em perguntas inéditas.

| Etapa | Turnos | Média / mediana / p95 (s) | Tokens entrada / saída | US$ conhecidos |
|---|---:|---|---:|---:|
| Seleção pelo Decisions | 1.861 | 0,268 / 0,259 / 0,357 | 2.846.592 / 0 | 0,2768 |
| Revisão dos selecionados localmente | 124 | 3,032 / 2,340 / 6,823 | 1.569.413 / 27.104 | 0,0329 |
| Revisão dos selecionados pelo Decisions | 124 | 4,214 / 2,910 / 11,734 | 1.589.367 / 46.496 | 0,0454 |

Com 124 revisões, os custos de API conhecidos equivalem a US$ 0,0177 por mil turnos com regras e US$ 0,1731 com Decisions, incluindo a triagem de todos os SQLs. Os dois erros de serviço têm custo desconhecido. São estimativas com a telemetria anterior, sem geração inicial, infraestrutura ou tempo das regras. As revisões incluem execução e síntese quando necessárias. Não medimos latência ponta a ponta sob uma nova carga.

## Reprodução

O [script](selecao_revisao.py) verifica os hashes dos dois CSVs de origem. Para recalcular sem a API, execute na raiz do projeto.

```bash
.venv/bin/python -m eval.selecao_revisao
```

Com os arquivos privados da coleta, a opção `--auditar` também recompõe as notas, verifica os registros selados, reaplica as regras e extrai as confianças. Em `selecionados.csv`, A é a nota original, B é a política local e C é a política do Decisions. Ambas usam somente a coluna B da coleta anterior. A coluna `side` continua identificando a política geográfica original. O arquivo inclui a união das duas seleções em cada orçamento. Os demais turnos conservam A. Nos intervalos, BC significa C menos B.
