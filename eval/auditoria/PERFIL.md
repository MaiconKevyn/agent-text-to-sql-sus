# 5.1 · Perfil do SIHRD9

Medição em 19/12/2026, DuckDB 1.5.5 em modo somente leitura. O escopo cobre integralmente as 22 tabelas analíticas do [dicionário do agente](../../knowledge/sihrd9.yaml), com 127 colunas. O [catálogo técnico](catalogo_tecnico.csv) registra à parte as 15 tabelas de preparação e as 246 de auditoria do dbt. Para essas 261 tabelas fora do escopo do agente, foram coletados apenas metadados e estimativas do catálogo.

**Unidade principal** — 211.824.495 internações, com chave primária `N_AIH`. Há 9.130.741 óbitos hospitalares e 14.795.490 internações com `MARCA_UTI > 0`. A chave identifica a internação. Não há identificador de pessoa que permita medir reinternações individuais, seguimento após alta ou vínculo mãe–filho.

## Granularidade e integridade

| Relação | Medida verificada | Consequência para o gabarito |
|---|---|---|
| Internação × realização | 216.161.697 registros de procedimento. Todas as AIHs têm realização e não há AIH órfã em nenhum sentido. | A junção direta acrescenta 4.337.202 linhas. Ao medir internações, deduplicar por AIH ou testar existência. |
| Repetição de procedimento | 1.176.655 AIHs têm múltiplas linhas, só 622 têm mais de um código. Máximo de 216 linhas por AIH. | Contar linhas, códigos diferentes e internações são três medidas distintas. |
| Procedimentos | 53.573 registros sem par no catálogo principal, cobertos pelos 15 códigos manuais. | Unir os catálogos antes de buscar nomes. Não descartar realizações repetidas. |
| Diagnóstico principal | 11.854 códigos observados. 2.732 linhas dependem de 16 códigos manuais. | Usar código para identificar e descrição para exibir. Catálogos principal e manual são disjuntos em ambas as famílias. |
| Hospital | 7.071 CNES, todos com internação. Há três nomes ausentes e 6.440 nomes distintos. | Agrupar por CNES. A igualdade entre totais de hospitais cadastrados e ativos é contingente. |
| Especialidade | 16 valores na internação e 70 no catálogo. O código 2 do leito é obstétrico no dicionário da AIH e cardiologia no catálogo. | A igualdade numérica das chaves não autoriza essa junção. |
| Valores | 321.095 internações com total zero, nenhuma com valor total negativo. Em todas, a diferença entre total e soma de serviços hospitalares, profissionais e UTI ficou até R$ 0,005. | Usar o total registrado. Evitar somar UTI novamente ou multiplicar custos pelo número de procedimentos. |

Evidências em [tabelas e chaves](tabelas.csv), [perfil de cada coluna](colunas.csv), [36 verificações de correspondência](relacoes.csv), [procedimentos por ano](procedimentos.csv) e [anomalias](anomalias.csv). A verificação entre AIHs e realizações usou junção completa em 16 partições disjuntas pela chave, sem amostragem. Em `relacoes.csv`, sem par inclui nulos, códigos sentinela e chaves ausentes. O número de chaves órfãs exclui os nulos.

## Tempo e preenchimento

- Entrada e alta vão de 01/01/2008 a 31/12/2025, sem inversões. Há 216 meses de alta. A competência padrão do projeto é a alta. A dimensão `tempo` termina em 2024 e uma junção interna pela alta perde 13.870.697 linhas. Pela entrada perde 13.733.489.
- Novembro e dezembro de 2025 registram 1.009.907 e 760.366 altas. O dicionário sinaliza o fim de 2025 como parcial. Não inferir tendência da queda. A base isolada não permite estimar quantas altas faltam.
- `DIAS_PERM` vai de 0 a 364, média de 4,92. Em 456.431 registros difere do intervalo entre as datas. Em 20.074 o intervalo ultrapassa 364 dias. Distinguir permanência registrada, diferença de datas e dias de calendário inclusivos.
- `CID_MORTE` válido só até 2014. Há 2.843.719 preenchidos, inclusive 322 com `MORTE=false` em 2008. Desde 2015 o campo é sempre `0000`. Contar óbitos pela flag e usar causa apenas no período disponível.
- Até 2013 só há secundário no campo legado. Em 2014 coexistem 1.730.314 registros válidos no legado e 111.798 nos novos campos, sem sobreposição. De 2015 em diante só os novos têm conteúdo. Excluir nulo, vazio e `0000`. Para presença, há 28.093.733 linhas com algum campo moderno preenchido, todas com o primeiro preenchido.
- Preenchimento não garante CID válido. As 1.909 ocorrências não vazias de `DIAGSEC9` são de uma letra, todas sem correspondência, em 2024–2025. Das 2.483.447 notificações preenchidas, uma não casa com o catálogo principal. Separar contagem de preenchimento da identificação de diagnóstico.

Ver [histórico mensal](altas_mensais.csv), [histórico anual](altas_anuais.csv) e [contraprovas](contraprovas.csv). Os indicadores anuais de diagnóstico contam conteúdo após excluir marcadores. As verificações de correspondência usam o catálogo indicado em cada linha.

## Residência e local do hospital

| Medida | Residência | Hospital |
|---|---:|---:|
| Altas perdidas por junção interna com municípios | 1.262.450 | 2.333.000 |
| Códigos municipais sem par | 18 | 13 |
| Período da perda | 2008–2017 | 2008–2025 |

Todas as perdas medidas são de códigos do DF. Na via hospitalar, atingem 23 CNES. Atribuir as regiões administrativas ao DF para totais estaduais. Para indicadores municipais do DF, compatibilizar com Brasília, código 530010. Manter os códigos originais se a unidade solicitada for o código bruto. Quando o caso exige apenas correspondências no cadastro, respeitar esse recorte.

Há 5.588 códigos de residência observados, 5.570 municípios após consolidação e 5.571 entradas no cadastro. Existem 232 nomes em mais de uma UF. Preferir o código ou o par nome e UF. Após tratamento do DF, os totais anuais por ambas as perspectivas fecham com a população. Há 2.690.649 internações interestaduais. As perdas das duas perspectivas podem se sobrepor.

Ver [perdas anuais](geografia.csv) e [486 combinações de UF e ano](uf_ano.csv). Entradas e saídas nessa última tabela são fluxos entre UFs de residência e de atendimento.

## Indicadores municipais

A chave é município e ano. São 77.965 combinações em 14 anos, com 5.570 municípios distintos. Faltam 2010, 2022, 2023 e 2025. A junção por residência e ano da alta encontra 159.884.818 internações com código bruto e 161.015.780 com o DF consolidado. Esta última cobre todas as altas dos anos com indicadores. A presença da linha não garante o preenchimento da medida.

- População preenchida e positiva em todas as linhas disponíveis. Usar o ano correto e agregar os denominadores uma vez por município e ano.
- Leitos SUS preenchidos em 49.268 linhas. Há 28.697 nulos e 373 zeros. Em 2021 são 3.440 valores informados em 5.570 municípios.
- Em 2024, todos os 5.570 registros têm nascidos vivos iguais a zero, taxa infantil e PIB per capita ausentes. Tratar como restrição de cobertura ao construir taxas.
- O indicador denominado PIB per capita tem mínimo de −19.046 em 2012 e máximo de 828.980.747 em 2021. São valores armazenados. A unidade e a escala exigem confirmação na fonte antes de interpretar economicamente os resultados.
- Há 123 ausências no número de médicos, 107 em enfermeiros e 101 em técnicos. Os indicadores de trânsito têm cobertura em todas as linhas disponíveis.

Ver [não nulos por indicador e ano](socioeconomico.csv) e [valores extremos](colunas.csv).

## Campos que exigem cautela

| Campo | Evidência | Uso recomendado |
|---|---|---|
| `UTI_INT_TO` | Entre internações com UTI há 14.325.768 zeros e 19 nulos. Há ainda 738.660 valores positivos sem marca de UTI. | Manter a recusa para diárias. O dicionário junta os 19 nulos aos zeros na contagem de 14.325.787. |
| `GESTRISCO` | Verdadeiro em 211.188.279 registros, inclusive 87.952.146 masculinos. | Manter a recusa para o indicador. |
| `VAL_UTI` | 14.890.642 valores positivos, 95.153 deles sem marca. Uma internação marcada tem custo zero. | Definir uso pela marca e custo positivo pelo valor quando explicitamente solicitado. |
| `SEXO`, `COD_IDADE` | Só há sexo 1 e 3. Há 15 linhas com unidade de idade zero. | Usar idade já convertida em anos. Distinguir idade zero da unidade original. |
| `RACA_COR`, `ETNIA` | Há 48.509.476 registros com raça 99. Só 258.591 etnias têm par no cadastro. | Preservar desconhecidos e delimitar população e período. |
| `CBOR`, `VINCPREV`, `INSTRU` | Ocupação e vínculo identificados nas mesmas 22.168 internações. Instrução casa com a dimensão em 2.496.985. | Explicitar a baixa cobertura e não extrair conclusões sobre toda a população. |
| Hospital | Gestão e natureza preenchidas. Natureza jurídica tem 5.572 nulos e 114 vazios. | Separar ausência e valor válido. Usar o cadastro disponível sem presumir histórico. |

[Distribuições](distribuicoes.csv) e [auditoria das perguntas](README.md). No perfil por coluna, mínimos e máximos textuais são lexicográficos. Identificadores individuais, data de nascimento e CEP não têm extremos exportados. Uma célula vazia também pode indicar medida inaplicável. Não foram exportados microdados.
