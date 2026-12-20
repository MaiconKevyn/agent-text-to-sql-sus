# Etapa 5.3 · Gabaritos e dificuldade do SIHRD9 v3.0

A [versão 3.0](sihrd9_v3.yaml) contém **330 casos**, dos quais 307 exigem SQL, 16 exigem recusa e sete exigem esclarecimento. Todas as perguntas vêm das cinco fontes da [auditoria de 338 casos](auditoria/README.md). Oito variantes passaram a apontar para perguntas existentes. A [classificação por ID](classificacao_53.csv) mostra o nível anterior, o nível atual, o motivo predominante e o enunciado vigente. Para contar os casos da v3 nessa tabela, filtre por `situacao=ativo`.

Os [resultados esperados](gold_v3.json) foram obtidos no DuckDB local, com 211.824.495 internações. A referência de cada consulta é o resultado da execução do SQL. A avaliação admite outras implementações que reproduzam o resultado segundo o [contrato](scoring.py). O nível descreve a tarefa. Não foi estimado a partir dos acertos de um modelo.

## Critério de classificação

Escolher a faixa mais alta exigida pela solução correta mais simples. Começar pela unidade solicitada, identificar as fontes e os filtros, verificar se há mudança de granularidade, denominadores, comparações entre grupos e exceções do [SIHRD9](auditoria/PERFIL.md). Uma CTE opcional, uma consulta longa, o número de linhas ou a apresentação em gráfico, por si sós, não elevam o nível. O campo `criterion` identifica o fator predominante em cada caso.

| Faixa | Tarefa SQL | Referência |
|---|---|---|
| Fácil · `facil` | Uma fonte, valor ou agregado direto e filtros usuais, sem construir grupos nem resolver exceções. | `temp_internacoes_2020` e `gt_gt036` usam o mesmo raciocínio em anos diferentes. |
| Médio · `media` | Uma operação adicional, como agrupamento simples, taxa global, cruzamento direto com dimensão, filtro combinado ou aplicação de uma regra de domínio. | `cid_categoria_j18_completa` exige distinguir categoria e código. `trap_municipios_validos` exige consolidar o DF antes da contagem distinta. |
| Difícil · `dificil` | Combinar operações em uma análise, como medida derivada por grupo, ranking com restrições, categorias calculadas, junções encadeadas, tratamento de ausências ou deduplicação de AIHs. Também inclui transições de registro entre períodos. | `gt_gt028` exige definir elegibilidade e ordenar pela taxa integral. `gt_gt043` reúne os dois regimes de diagnóstico secundário. |
| Muito difícil · `muito_dificil` | Conciliar populações ou granularidades, combinar resultados intermediários, comparar com referência calculada em outro universo, aplicar janela sobre agregados com recorte adicional ou classificar dentro de grupos compostos. | `gt_gt205` usa todas as internações para a taxa estadual e apenas municípios elegíveis para o ranking. `gt_gt223` combina quintis, população e altas por residência. |

Em casos sem SQL, medir a dificuldade de tomar a decisão correta. Uma ausência direta de dado ou ano é fácil. Identificar ambiguidade territorial ou falta de vínculo entre pessoas é médio. Uma impossibilidade que depende da qualidade de um campo ou de cobertura específica é difícil. Nenhum dos 23 casos atuais exige múltiplas decisões dependentes que justifiquem muito difícil. A métrica de SQL por nível exclui esses 23 casos.

| Nível | SQL | Recusa | Esclarecimento | Total |
|---|---:|---:|---:|---:|
| Fácil | 71 | 4 | 0 | 75 |
| Médio | 106 | 6 | 7 | 119 |
| Difícil | 84 | 6 | 0 | 90 |
| Muito difícil | 46 | 0 | 0 | 46 |
| **Total** | **307** | **16** | **7** | **330** |

Entre os 330 ativos, 157 mantiveram o nível, 107 mudaram de faixa e os 66 controles receberam a primeira classificação. A distribuição reflete a revisão técnica, sem cotas. Para chegar a 400 consultas faltam 93. Já há seis consultas médias acima de uma eventual cota de 100. Exigir exatamente 100 por faixa implicaria selecionar seis para um conjunto suplementar e adicionar 99, preservando as classificações justificadas.

## Consolidação

O campo `merged_into` registra as equivalências. Cada ID à esquerda permanece nas fontes históricas, fora da contagem ativa.

| Variante histórica | ID ativo | Motivo |
|---|---|---|
| `gt_gt053` | `agg_valor_total` | Gasto total |
| `gt_gt017` | `agg_media_permanencia` | Permanência média |
| `gt_gt176` | `demo_idade_media_por_sexo` | Idade média por sexo |
| `gt_gt051` | `geo_top10_municipios` | Mesmo ranking municipal |
| `gt_gt007` | `uti_total` | Uso de UTI |
| `gt_gt066` | `temp_serie_anual` | Preserva cronologia e aviso de cobertura parcial |
| `cid_por_capitulo` | `gt_gt174` | Preserva ordem por volume e capítulo ausente |
| `geo_por_uf` | `dq_sp_subrepresentado` | Preserva ranking e inclusão do DF |

Há 330 textos e 307 SQLs distintos após normalização. Na comparação sem ordem das projeções, 11 pares ainda devolvem valores iguais por coincidência. Seis têm resultado zero, três contam 5.570 municípios por critérios diferentes, um compara CNES cadastrados e ativos e um compara cobertura de ocupação e vínculo. Foram mantidos porque a intenção difere.

## Correções e evidências

A comparação com o conjunto congelado anterior encontrou 22 SQLs editados, desconsiderando espaços nas extremidades, e 28 enunciados com ajustes de escopo, ordenação, unidade ou formato. Nenhum ID novo foi introduzido. Dos 307 resultados, 303 mantiveram os mesmos dados na precisão avaliada, dois ganharam uma coluna e dois tiveram mudança de conteúdo.

| Caso | Verificação |
|---|---|
| `gt_gt028` | Senador José Bento, MG, ocupa a décima posição com 150/1.877, à frente de Ariranha, SP, com 682/8.539. Ambos exibem 7,99%. A classificação usa a taxa integral antes do arredondamento. |
| `trap_municipios_validos` | Os 5.588 códigos brutos passam a 5.570 municípios de residência ao reunir as regiões administrativas do DF em Brasília. |
| `gt_gt082` e `gt_gt204` | Incluem o código CID junto à descrição. Ao remover a nova coluna, os resultados coincidem com as seis linhas anteriores de cada caso. |
| `gt_gt205` | As 114 linhas devem seguir a taxa integral decrescente e o nome crescente em empate. A inversão é rejeitada. |
| `unans_leitos` | O limite de 10.000 comporta os 5.570 códigos no executor do agente. Foram preservados 2.130 valores ausentes. |
| Cobertura temporal | Dos 16 casos com ressalva ausente na auditoria, um foi incorporado à série anual que já tinha o requisito. Os outros 15 passaram a exigi-lo. Somados aos cinco casos históricos, 20 exigem 2025 e ressalva de cobertura. |
| Formatos | `gt_gt072`, `gt_gt120`, `gt_gt133` e `gt_gt213` admitem equivalências explícitas por caso. `gt_gt220` exige uma linha por mês e grupo. `gt_gt230` e `gt_gt231` explicitam os rótulos textuais. Tabelas transpostas e valores booleanos nesses três casos continuam fora do formato pedido. |
| Semântica | Foram esclarecidos o custo positivo de UTI, a categoria sem informação, o universo de rankings, os períodos, a interpretação do código B342 e os nomes de saída que confundiam internação com pessoa ou exame com laudo. |

Ações e valores foram conferidos com o [histórico](auditoria/casos.csv) e as [contraprovas](auditoria/contraprovas.csv). A revisão de conteúdo é técnica. Não houve validação clínica externa, inferência do agente ou calibração empírica da dificuldade. A validação automática de ressalvas depende de termos e a de SQL compara resultados em uma base. O exemplo literal `demo_mulheres_2019` continua identificado. Todos os controles já foram observados.

## Reprodução local

```bash
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py'
.venv/bin/python -m eval.auditoria.validar
.venv/bin/python -m eval.run_eval --v3 --validar
.venv/bin/python -m eval.run_eval --v3 --acao sql --nivel muito_dificil --validar
.venv/bin/python -m eval.run_eval --v3 --acao esclarecer --validar
```

A validação executa os SQLs do recorte e confere o hash da especificação, a população, os IDs, as ações e as linhas do snapshot. A geração inicial e a segunda execução completa coincidiram em todas as 307 consultas. Os [testes da v3](testa_sihrd9_v3.py) também verificam a origem dos IDs, a pontuação de saídas congeladas e os casos de regressão. A reprodução de uma pontuação com respostas simuladas testa o avaliador e não mede o agente.

A [etapa 4.2](ETAPA_4_2.md) mantém os 338 casos originais e 90 cenários geográficos em arquivos separados. Os resultados históricos continuam vinculados ao respectivo protocolo. A alteração de denominadores e requisitos de texto exige nova execução antes de comparar modelos na v3.
