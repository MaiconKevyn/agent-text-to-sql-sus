# Etapa 6.3 · Pares semânticos do SIHRD9 v3.1

**372 pares executáveis em 400 perguntas (93%).** Os 744 candidatos passaram pelas proteções comuns e retornaram resultados distintos dentro de cada par. A [revisão automatizada 6.5](ETAPA_6_5.md) foi concluída. A revisão humana independente está pendente. Nenhum verificador foi implementado ou avaliado.

[Protocolo 6.2](ETAPA_6_2.md) · [Perguntas e SQLs de referência](sihrd9_v31.yaml) · [SQLs alterados e exclusões](pares_63.yaml) · [Auditoria por ID](auditoria/pares_63.csv) · [Artigo](../paper/main.pdf)

## Como ler os pares

O campo `id` liga a pergunta e o `gold_sql` da v3.1 ao `sql_incorreto` da etapa 6.3. Cada item tem uma classe provisória e um motivo, ou um motivo de exclusão. Os hashes do benchmark e do [gabarito](gold_v31.json) ficam no cabeçalho do arquivo. Ambos os originais foram preservados.

Examinamos os 400 IDs, inclusive acertos e erros da [baseline](ETAPA_5_5.md). Para cada pergunta elegível, preservamos o estilo do SQL original e alteramos uma decisão semântica. Uma troca de território pode exigir mudar tanto a junção quanto a coluna usada no filtro. Uma troca da data de referência pode atingir o filtro e o agrupamento. A unidade do desvio é a decisão, independentemente do número de edições textuais.

| Classe proposta | Fácil | Média | Difícil | Muito difícil | Total |
|---|---:|---:|---:|---:|---:|
| População | 39 | 30 | 20 | 9 | 98 |
| Território | 0 | 12 | 13 | 6 | 31 |
| Numerador | 16 | 5 | 5 | 4 | 30 |
| Denominador | 3 | 4 | 15 | 9 | 31 |
| Tempo | 17 | 26 | 12 | 30 | 85 |
| Unidade | 7 | 6 | 6 | 5 | 24 |
| Agrupamento | 0 | 7 | 9 | 11 | 27 |
| Ranking | 0 | 9 | 17 | 20 | 46 |
| **Pares** | **82** | **99** | **97** | **94** | **372** |
| **Exclusões** | **18** | **1** | **3** | **6** | **28** |

A classe população abrange quem entra na análise. Numerador inclui o evento ou componente medido. Denominador inclui a base de uma taxa, fração ou média. Unidade distingue, por exemplo, uma linha de procedimento de uma AIH. Agrupamento muda a granularidade ou a composição de grupos. Ranking altera a ordenação ou o universo no qual se escolhem os primeiros colocados. Tempo e território seguem a pergunta e as convenções do [dicionário](../knowledge/sihrd9.yaml), inclusive a alta como data padrão.

## Validação no DuckDB

Usamos DuckDB 1.5.5 somente leitura, com 211.824.495 internações, e as proteções da [revisão 31c3f9a](https://github.com/MaiconKevyn/agent-text-to-sql-sus/tree/31c3f9afa158e61ce3c7f5bf8f33d4b7f372150b). A auditoria tem duas partes.

1. Reexecutar as 400 referências sem limite implícito e conferir o snapshot congelado. Todas coincidiram, com 29.300 linhas. Essa etapa valida a execução dos gabaritos. As regras do agente que dependem da pergunta são aplicadas separadamente.
2. Para os pares, aplicar a mesma validação de leitura e `EXPLAIN` aos dois lados, incluindo indicadores pedidos e arredondamento intermediário. Executar o alterado sem limite implícito. Exigir resultado não vazio, com pelo menos um valor informado e a mesma quantidade de colunas do original. Usar `result_ok` do [avaliador](scoring.py), respeitando precisão, equivalências de rótulos, ordem quando exigida, associação e multiplicidade. Uma falha de execução, uma coluna perdida ou uma ressalva ausente no texto não demonstram contraste.

Nos 372 pares, os originais produziram 29.181 linhas e os alterados 37.107. Em **328 pares (88,17%)**, a quantidade de linhas foi idêntica e os valores divergiram. Em **44 (11,83%)**, já havia diferença na quantidade de linhas. O comparador para nessa primeira divergência. O CSV registra o motivo observado, sem publicar linhas de pacientes. A fração de contrastes é um critério de inclusão e não mede a acurácia do agente.

### Exemplos reproduzíveis

| ID | Intenção | Resultado correto | Alteração e consequência |
|---|---|---|---|
| `agg_taxa_mortalidade_geral` | Mortalidade entre todas as internações | 4,3105% | A média de `MORTE` só entre óbitos resulta em 100%. |
| `gt_gt075` | Óbitos de residentes por estado | MA 190.961 e RS 700.133 | A agregação conjunta devolve uma linha com 891.094 óbitos. |
| `cid_pneumonia_categoria` | Diagnóstico principal J18.9 | 4.719.124 | Contar toda a categoria J18 devolve 7.583.145. |
| `cid_categoria_j18_completa` | Todas as subcategorias de J18 | 7.583.145 | Restringir a J18.9 devolve 4.719.124. |

As duas perguntas sobre pneumonia trocam de papel os mesmos SQLs. O rótulo depende da intenção expressa. Manter esses IDs na mesma família nas análises de sensibilidade. Tratar também como relacionadas as demais variações da mesma intenção.

## Por que 28 perguntas ficaram de fora

| Motivo | Casos | Decisão |
|---|---:|---|
| `sem_alteracao` | 14 | Consultas diretas de cadastro ou extremos para os quais não selecionamos uma alteração plausível nas oito classes. |
| `indistinguivel` | 8 | A alteração tentada devolveu resultado aceito pelo comparador. Por exemplo, em `c32_misto_proc`, contar linhas em vez de AIHs distintas preservou o total. |
| `bloqueio_previo` | 5 | A proteção da revisão de referência exigiu a coluna hospitalar `MORTE` em indicadores municipais de outra fonte. |
| `ambiguidade` | 1 | Em `s54_x54`, “custos médios hospitalares” admite o valor total da internação ou a parcela de serviços hospitalares. |

Os cinco bloqueios ocorreram em `s54_f16`, `s54_d06`, `s54_x02`, `s54_x05` e `s54_x11`. Uma alteração posterior da proteção pode mudar a elegibilidade. Reavaliar em uma nova versão documentada. As exclusões valem só para os pares. A comparação de ponta a ponta continua com as 400 perguntas.

## Reprodução local

A partir da raiz, com o SIHRD9 configurado, executar sem chamadas pagas. O primeiro comando confere o lado correto. O segundo usa esses resultados congelados para conferir as consultas alteradas. O terceiro compara a saída por ID com o relatório publicado.

```bash
.venv/bin/python -m eval.run_eval --validar &&
.venv/bin/python -m eval.auditoria.validar_63 > /tmp/pares_63.csv &&
diff -u eval/auditoria/pares_63.csv /tmp/pares_63.csv
.venv/bin/python -m unittest eval.testa_pares_63
```

A lista de exclusões é fixa. O comando reproduz os pares incluídos e mantém as justificativas históricas. O arquivo de teste local também confere os IDs, os hashes e a coerência das contagens, sem consultar o banco.

## Limites e revisão antes da inferência

- **Exposição.** São 284 pares herdados e 88 derivados das perguntas adicionadas na v3.1. Um par aparece no exemplo literal do prompt e outros 20 repetem enunciados de 2026. Reportar também os recortes de 371 e 351 pares após as exclusões sucessivas. Estes continuam sendo dados de desenvolvimento. O controle cego de 180 famílias segue separado e ainda precisa ser coletado.
- **Distribuição.** População e tempo concentram 183/372 pares. Reportar os oito estratos e a cobertura por dificuldade. A proporção construída de 50% de SQLs alterados não estima a frequência de erros espontâneos.
- **Revisão humana.** Dois revisores independentes, incluindo um com experiência em SIH/SUS ou epidemiologia, devem receber pergunta, dicionário permitido e candidatos em ordem balanceada, sem gabarito ou rótulo proposto. Registrar por candidato a interpretação, validade, classe do desvio e eventuais pistas de estilo. Documentar acordo bruto e kappa de Cohen antes da arbitragem por um terceiro. Esses dados ainda não existem. Um resultado diferente no DuckDB não comprova sozinho a intenção ou a unicidade do desvio.
- **Uso futuro.** Congelar a versão adjudicada antes de selecionar B5 ou B6. Na avaliação apresentar um candidato por sessão, contrabalançar a ordem e ocultar ID, classe, justificativa, resultado, posição no par e SQL parceiro. Não expor o YAML ou o CSV ao modelo.
