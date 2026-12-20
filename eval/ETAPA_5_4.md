# Etapa 5.4 · SIHRD9 v3.1

O [conjunto padrão](sihrd9_v31.yaml) tem **400 perguntas respondíveis por SQL**, com 100 por nível. Cada registro traz enunciado, ID, origem, nível, critério e SQL. O [arquivo de resultados](gold_v31.json) associa o mesmo ID às linhas esperadas. A [rubrica da etapa 5.3](ETAPA_5_3.md#critério-de-classificação) foi mantida.

| Dificuldade | SQL na v3.0 | Reserva | Inéditas | SQL na v3.1 |
|---|---:|---:|---:|---:|
| Fácil | 71 | 0 | 29 | 100 |
| Média | 106 | 6 | 0 | 100 |
| Difícil | 84 | 0 | 16 | 100 |
| Muito difícil | 46 | 0 | 54 | 100 |
| **Total** | **307** | **6** | **99** | **400** |

Os 301 casos mantidos preservam os IDs, níveis, enunciados, SQLs e contratos de correção. Os 99 novos têm `source: etapa_54`. As 29 fáceis incluem consultas diretas a cadastros e indicadores, como diárias de acompanhante. As 16 difíceis combinam filtros, medidas por grupo e tratamento de ausências. As 54 muito difíceis incluem janelas móveis, fluxos entre UFs, comparações de populações e contagem de procedimentos por AIH.

Por exemplo, `s54_x44` ordena diagnósticos com ao menos dez mil internações pela frequência de I10 secundário. A taxa nacional de referência usa também os diagnósticos abaixo do corte. Já `s54_x45` compara o mês de maior participação de DIAGSEC1 em 2014 com os outros 11 meses juntos. Em dezembro foram 71.831 de 158.301 altas com um dos dois campos preenchido, ou 45,38%, diferença de 43,00 pontos percentuais.

## Reserva e comportamento

Os seis IDs em `reserved` continuam com suas consultas e resultados na [v3.0](sihrd9_v3.yaml). O critério de seleção foi reduzir a exposição a exemplos e a repetição de tarefas ou valores. Esses casos já foram observados e servem para regressão.

| ID de dificuldade média | Motivo |
|---|---|
| `geo_custo_medio_uf_2023` | Mesmo cálculo por UF e ano de um exemplo do prompt |
| `gt_gt067` | Agrupamento por especialidade próximo do exemplo de 2024 |
| `gt_gt068` | Mesmo ranking de `proc_top5`, com dez posições |
| `trap_cnes_distintos` | CNES observados e cadastrados em `gt_gt005` coincidem em 7.071 |
| `gt_gt011` | Vínculo informado e ocupação em `gt_gt167` coincidem em 22.168 |
| `gt_gt166` | Ausência de código de procedimento acrescentava outro zero |

As 16 recusas e os sete esclarecimentos formam um recorte separado. Use `--comportamento` para avaliar as duas ações ou `--acao recusar` e `--acao esclarecer` para filtrar uma delas. A v3.0 completa permanece disponível com `--v3`. Somar a versão histórica à nova contaria novamente os casos preservados.

## Duplicidades e verificação no banco

- Há 400 IDs, 400 textos e 400 SQLs distintos. Para o texto, desconsideramos caixa, acentos, espaços e pontuação. Para os SQLs, desconsideramos caixa, espaços e ponto e vírgula final. Os [testes](testa_sihrd9_v31.py) cruzam as 99 novas com as 338 entradas históricas, a v3.0, os 90 cenários geográficos, as 228 entradas legadas e os cinco exemplos do prompt. Essas fontes se sobrepõem.
- Na revisão por vocabulário, 51 pares atingiram similaridade de Jaccard de pelo menos 0,55 entre palavras sem termos comuns. Todos eram herdados. Foram mantidos recortes diferentes de tempo, população, métrica ou agrupamento. Por exemplo, contar internações em 2015 e contar internações de 2015 a 2019 exigem filtros distintos.
- A comparação dos **79.800 pares** verificou as projeções completas, admitindo permutações de linhas e colunas. Nenhum par com pergunta nova tem o mesmo resultado. Seis pares herdados coincidem. Residências válidas, municípios com indicadores e municípios com coordenadas resultam em 5.570 cada. Idade mínima, quantidade de valores totais nulos e quantidade de altas com CID de morte sem óbito marcado em 2012–2013 resultam em zero. O teste exige revisão se outro par coincidir.
- No DuckDB local, com **211.824.495 internações**, as 400 consultas foram executadas sem limite implícito e reexecutadas contra o arquivo congelado, com 29.300 linhas de resultado. As [99 consultas alternativas](auditoria/contraprovas_54.sql) conferem os novos resultados conforme a precisão e a ordem exigidas. As duas formulações usam a mesma base e podem compartilhar interpretações incorretas.
- A única sobreposição literal com o prompt é `demo_mulheres_2019`, mantida da v3.0. Reporte também o resultado fora do prompt (399 perguntas). Este conjunto serve para desenvolvimento e regressão. Uma avaliação cega exige outras perguntas. A validação dos gabaritos não mede acurácia do agente.

## Reprodução local sem inferência

```bash
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py'
.venv/bin/python -m eval.run_eval --validar
.venv/bin/python -m eval.auditoria.validar_54
.venv/bin/python -m eval.run_eval --reserva --validar
.venv/bin/python -m eval.run_eval --comportamento --validar
```

O avaliador confere o SHA-256 da especificação, a população, os contratos e os resultados. Para comparar versões do agente, execute ambas sobre os mesmos IDs com a mesma versão de gabarito. A média histórica da v3.0 tem outra composição e outro denominador.
