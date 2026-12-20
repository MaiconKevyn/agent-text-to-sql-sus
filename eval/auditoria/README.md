# 5.2 · Auditoria das 338 perguntas do SIHRD9

**Os 315 SQLs reproduziram os resultados congelados nesta execução.** Antes de ampliar o conjunto, vale corrigir o ranking instável, a exigência de ordem e a incompatibilidade de limite. Também há cinco pares que repetem a mesma intenção e três com o mesmo cálculo e regras de avaliação diferentes.

A auditoria de 19/12/2026 usa as cinco fontes históricas da [etapa 4.1.1](../results/etapa_411/config.json) no checkout de referência `98492e0`. Não inclui a avaliação separada de geografia. Nenhuma pergunta, classificação, referência ou configuração do agente foi alterada. Não houve chamada ao modelo nem medição de acurácia do agente.

- [5.1 · Perfil do banco](PERFIL.md) reúne evidências de cobertura, granularidade, códigos e junções.
- [Inventário executado](casos.csv) traz enunciado original, ação, nível atual, tabelas, saída, quantidade de linhas e comparação por ID.
- [Triagem dos 338 casos](triagem.csv) reúne alertas, observações e IDs relacionados. [Revisão manual](revisao.csv) detalha 48 consultas e as 23 ações sem SQL. Campo vazio significa que não foi registrado alerta específico nessa coluna.
- [Pares investigados](pares.csv), [rankings](rankings.csv), [contraprovas no banco](contraprovas.csv), [testes do comparador](comparador.csv) e [cobertura dos 127 campos](cobertura.csv) permitem conferir as conclusões.

## O que entra na avaliação

| Origem | SQL | Recusar | Esclarecer | Total |
|---|---:|---:|---:|---:|
| [Desenvolvimento v2.2](../ground_truth.yaml) | 266 | 6 | 0 | 272 |
| [Controle inicial](../controle.yaml) | 6 | 4 | 2 | 12 |
| [Controle 2.4](../controle_24.yaml) | 18 | 4 | 2 | 24 |
| [Controle 3.2](../controle_32.yaml) | 14 | 2 | 2 | 18 |
| [Controle 3.3](../controle_33.yaml) | 11 | 0 | 1 | 12 |
| **Total** | **315** | **16** | **7** | **338** |

Os hashes dos cinco YAMLs, do [snapshot principal](../gold_snapshot.json) e dos [resultados de controle](../results/etapa_411/controle.json) conferem com os registrados na 4.1.1. Foram verificados IDs, ações, estrutura, SQL permitido, quantidade de internações, resultados não vazios e reconciliação integral em 13 distribuições marcadas com `count_total`. As consultas foram executadas sem limite implícito, como na validação dos gabaritos.

O resultado `exato` é o do [comparador vigente](../scoring.py) com a precisão, a normalização e as regras de ordem de cada caso. Isso demonstra reprodutibilidade nesta base. SQL semanticamente incorreto pode devolver os mesmos valores. Foram feitas verificações independentes de premissas selecionadas, sem reconstruir os 315 gabaritos do zero.

**Ações sem SQL.** Manter as 16 recusas por falta de dados, cobertura temporal, vínculo individual ou indicador confiável. As sete solicitações de esclarecimento deixam aberta a atribuição por residência ou hospital. A revisão traz a justificativa por ID. Pontuar esse comportamento separadamente da capacidade de obter uma resposta numérica. A presença de termos obrigatórios é uma checagem limitada de explicações livres.

## O que corrigir primeiro

| Prioridade | Caso | Evidência e decisão proposta |
|---|---|---|
| 1 | `gt_gt028` | O snapshot traz Ariranha, SP, com 682/8.539 = 7,986884%. Senador José Bento, MG, tem 150/1.877 = 7,991476% e fica em 10º pela taxa integral. Ambas aparecem como 7,99%. Ordenar pela taxa integral, desempatar por UF e município e só então exibir a taxa arredondada. Já há [SQL auxiliar](../revisao_21.yaml). |
| 1 | `gt_gt205` | O enunciado exige ordem decrescente. As 114 linhas invertidas foram aceitas. Definir desempate consistente no SQL e tornar a ordem obrigatória no avaliador. |
| 1 | `unans_leitos` | O gabarito pede os 5.570 códigos de 2021. O SQL literal recebe limite de 100 na execução padrão do agente. A validação de referência dispensa esse limite. Prever limite explícito suficiente no SQL de referência e preservar os 2.130 valores sem informação. O agente pode gerar um SQL que já faça isso. |
| 2 | `trap_municipios_validos` | O texto pede municípios, o SQL conta 5.588 códigos de residência. Há 5.570 municípios ao consolidar o DF. Definir unidade antes de mudar o valor esperado. |
| 2 | `gt_gt119` e `gt_gt114` | Custo de UTI registrado é interpretado como positivo, embora haja 196.933.853 zeros não nulos. Em contraceptivos, 174 códigos sem rótulo são unidos a 37.020.804 zeros no recorte obstétrico. Explicitar os critérios de inclusão. |
| 2 | Séries até 2025 | Em 18 resultados com 2025 visível em coluna anual, só dois exigem ressalva de cobertura parcial. Os 16 restantes estão marcados na triagem. A contagem exclui totais escalares e colunas de contagem que coincidem com o número 2025. |
| 2 | `gt_gt220`, `gt_gt230`, `gt_gt231`, `gt_gt213` | O comparador rejeita, respectivamente, a tabela mensal equivalente lado a lado, dois desfechos booleanos e o rótulo Eletivo do cadastro. Definir formatos ou equivalências por caso, preservando associações entre valores e grupos. |
| 2 | `gt_gt025`, `gt_gt195`, `gt_gt067`, `gt_gt145`, `gt_gt146` | Nomes de saída sugerem laudo positivo, consultas ou pessoas únicas. Os cálculos contam registros de exame ou internações. Corrigir a nomenclatura na próxima versão. |
| 3 | `gt_gt140`, `gt_gt182`, `gt_gt201`, `gt_gt202`, `gt_gt225` | B342 é a convenção operacional usada para coronavírus. Há 90 registros anteriores a 2020 e 2.008 registros B972 fora do recorte. Documentar exatamente o critério para não sugerir confirmação clínica. |

Dos 53 SQLs com `LIMIT`, 37 tinham ordenação externa por uma única medida no padrão verificado. Para cada um, foi consultada também a primeira linha fora do limite. O único empate no corte foi `gt_gt028`. Em `gt_gt173` há sete códigos I21 disponíveis para um pedido de dez. Aceitar o limite do universo. O teste não cobre todos os rankings internos por janela. Dos 86 casos com ordem obrigatória, 15 retornam uma linha só, em que inverter linhas não testa nada.

## Duplicidades e exposição prévia

Foram comparados os 56.953 pares de enunciados e, entre eles, os 49.455 pares com SQL. Há 338 textos distintos após normalização de caixa, acentos e espaços e 314 SQLs distintos após normalizar caixa e espaços. A triagem considera projeções de mesma dimensão sem exigir a mesma ordem de linhas ou colunas, preservando associações e repetições. Usa duas casas quando ambos os casos exigem duas casas. Encontramos 17 pares com resultados equivalentes nesta base.

| Classificação | Pares | Tratamento sugerido |
|---|---|---|
| Mesma intenção | `agg_valor_total` ↔ `gt_gt053` · `agg_media_permanencia` ↔ `gt_gt017` · `demo_idade_media_por_sexo` ↔ `gt_gt176` · `geo_top10_municipios` ↔ `gt_gt051` · `uti_total` ↔ `gt_gt007` | Contar uma vez por intenção. Guardar a variante para regressão de paráfrases. |
| Mesmo cálculo, exigências diferentes | `temp_serie_anual` ↔ `gt_gt066` · `cid_por_capitulo` ↔ `gt_gt174` · `geo_por_uf` ↔ `dq_sp_subrepresentado` | Decidir se ordem e ressalva constituem testes separados. O último par tem SQL idêntico. |
| Coincidência de valores | Cadastro e atividade de hospitais, indicadores e coordenadas de municípios, vínculo e ocupação, mais seis combinações entre quatro resultados zero | Preservar os nove pares. Verificar predicados quando a igualdade numérica puder ocultar uso da variável errada. |

O arquivo de pares também contém 48 relações de proximidade. A triagem procurou estruturas SQL iguais após substituir literais e aliases, similaridade de Jaccard de pelo menos 0,70 entre conjuntos de palavras alfabéticas e relações identificadas na leitura. É uma lista de candidatos, sem garantia de encontrar toda paráfrase. Manter juntas variantes que trocam só ano, UF, grupo ou tamanho do ranking ao separar desenvolvimento e teste.

`demo_mulheres_2019` coincide literalmente com um exemplo do prompt, `geo_custo_medio_uf_2023` repete a intenção e o ano de outro e `gt_gt067` é próximo do exemplo de especialidade. As quatro coleções de controle já foram usadas. A avaliação atual é apropriada para regressão. Uma estimativa de generalização exigirá casos reservados e independentes.

## Cobertura e dificuldade

| Nível atual | Casos | Com SQL | Com JOIN | Com GROUP BY | Com CTE | Com janela |
|---|---:|---:|---:|---:|---:|---:|
| Fácil | 81 | 80 | 2 | 1 | 0 | 0 |
| Médio | 91 | 90 | 43 | 64 | 0 | 1 |
| Difícil | 100 | 96 | 63 | 86 | 37 | 28 |
| Sem nível | 66 | 49 | 16 | 18 | 3 | 1 |
| **Total** | **338** | **315** | **124** | **169** | **40** | **30** |

A quarta faixa ainda não existe. Há inconsistência entre fácil e médio em `uti_total` e `gt_gt007`, e entre médio e difícil no par de UFs com SQL idêntico. A contagem anual de 2020 é fácil, enquanto a de 2015 é média. Na revisão futura, considerar complexidade do cálculo, conhecimento do domínio, cardinalidade e exceções de cobertura. Manter ações sem SQL em eixo separado. Nenhum nível foi reatribuído.

| Lacuna | Evidência | Prioridade para uma futura ampliação |
|---|---|---|
| Procedimentos e cardinalidade | 19 consultas usam realizações. O catálogo principal aparece só para contagem e o manual nunca aparece. | Alta. Cobrir nomes, códigos faltantes e a diferença entre AIHs, linhas e códigos distintos. |
| Indicadores municipais | 13 consultas usam a tabela. Nove de 17 campos não são referenciados, incluindo trânsito, nascidos vivos e equipes de enfermagem. | Alta. Conferir denominador, população elegível, ausência do ano, indicador nulo e ponderação. |
| Geografia e tempo | 54 consultas citam residência, 16 citam município do hospital. Há 100 referências à alta e 17 à entrada. | Alta. Balancear perspectivas, DF, fluxo interestadual, transição de 2014 e períodos incompletos. |
| Análise em múltiplas etapas | 191 SQLs sem JOIN, 99 com um, 20 com dois e cinco com três. Apenas quatro usam mediana ou quantil, um usa LAG ou LEAD e um usa EXISTS. | Alta. Priorizar raciocínios distintos e verificáveis, incluindo evolução, distribuição, critérios de empate e filtros de existência. |
| Cadastro e perfil | Gestão e natureza hospitalar sem uso. Ocupação e etnia não são ligadas às dimensões. Nenhum SQL cita CID_NOTIF ou COD_IDADE. | Média. Verificar preenchimento e significado antes de selecionar campos. Evitar identificadores individuais. |
| Qualidade da resposta | 154 consultas retornam uma linha. Onze superam 100 linhas e cinco superam 500. A pontuação exige texto e eventuais termos, sem validar integralmente gráficos ou interpretação. | Separar resultado tabular, ressalva, síntese e apresentação. Preservar testes de produto em trilha própria. |

A cobertura conta tabelas físicas reconhecidas na árvore SQL e nomes de colunas referenciados na mesma consulta, inclusive `USING`. São 18 de 22 tabelas e 81 de 127 pares tabela–campo com menção nominal. Essa medida pode superestimar uso em nomes homônimos ou aliases e não atribui campos implícitos em `COUNT(*)`. As quatro tabelas sem uso direto são `cbor`, `etnia`, `procedimentos_manuais` e `tempo`. Nem toda ausência deve ser preenchida. A dimensão de tempo é incompleta, a especialidade não casa com a do fato e dois indicadores sem uso em SQL já são testados por recusa.

## Dimensionamento futuro

Se a meta for **400 perguntas respondíveis com SQL**, a base inicial é de 315. Ao contar uma vez cada uma das cinco intenções repetidas, restam 310 candidatas e faltam 90. Se os três pares com exigências distintas também forem consolidados, restam 307 e faltam 93. São estimativas antes de outras exclusões ou separação dos exemplos do prompt. Se os 23 testes de comportamento entrarem nas 400, as lacunas passam a 67 ou 70. Recomenda-se mantê-los à parte. Nenhuma dessas decisões foi aplicada.

## Reprodução

Na raiz do repositório, usar o banco SIHRD9 configurado, o limite padrão de 100 e os arquivos históricos da etapa 4.1.1. Os comandos escrevem apenas os CSVs de auditoria. `revisao.csv` é a entrada manual. A verificação de hashes interrompe a reprodução se o conjunto mudar.

```bash
.venv/bin/python -m eval.auditoria.perfil
.venv/bin/python -m eval.auditoria.relacoes
.venv/bin/python -m eval.auditoria.auditar
.venv/bin/python -m eval.auditoria.contraprovas
.venv/bin/python -m eval.auditoria.rankings
.venv/bin/python -m eval.auditoria.analisar
.venv/bin/python -m eval.auditoria.validar
```

A última etapa cruza os totais mensais, anuais, geográficos, procedimentos, relações e IDs. Uma reexecução que troque o décimo colocado em `gt_gt028` pode divergir do snapshot e falhar na validação. Inspecionar o ranking antes de considerar qualquer atualização do gabarito.
