# Etapa 6.6 · Revisão dos mesmos 372 pares após ampliar o glossário

**A confirmação integral subiu de 217 para 283 pares** (58,33% → 76,08%). Foram 94 ganhos e 28 perdas. O saldo foi de +17,74 pontos percentuais (IC 95% pareado de +12,14 a +23,36). A meta pontual de 80% exigia 298 pares. O IC marginal da taxa atual (71,59%–80,27%) inclui essa meta. A completude também ficou abaixo do alvo. Manter a revisão humana dos 372 pares antes de usar os rótulos para selecionar um verificador.

[Comparação](results/etapa_66/comparacao.csv) · [Transições por ID](results/etapa_66/transicoes.csv) · [89 pares sinalizados](results/etapa_66/divergencias.csv) · [Todos os pares](results/etapa_66/pares.csv) · [Matriz de vereditos](results/etapa_66/matriz.csv) · [Recortes](results/etapa_66/metricas.csv) · [Decisões e falhas](results/etapa_66/pareceres.csv) · [Custos](results/etapa_66/consumo.csv) · [Lotes](results/etapa_66/lotes.csv)

## O que mudou nos julgamentos

Os modelos concordaram mais sobre o veredito nos mesmos SQLs. Para a concordância de classe, o intervalo da diferença ainda inclui zero. Em 350 pares com os quatro pareceres principais válidos nas duas versões, a confirmação passou de 212 para 276 (87 ganhos e 23 perdas). Ao excluir o exemplo do prompt e as 20 perguntas repetidas de 2026, houve 266 confirmações em 351 pares na 6.6.

- **Valores ausentes.** Os dois juízes aceitaram três SQLs alterados na 6.5. Na 6.6 os dois apontaram erro em todos os três. Em `gt_gt153` e `c24_cid_discordante` houve confirmação integral. Em `gt_gt167`, testar apenas `CBOR IS NOT NULL` inclui 211.824.495 internações em vez de 22.168. Ambos identificaram o efeito do marcador `000000` e classificaram o desvio como numerador. A 6.3 propôs população. Mantivemos o conflito.
- **Tempo e médias.** Em `temp_marco_2021`, ambos passaram a identificar a troca de alta por admissão. Em `agg_media_permanencia`, ambos classificaram como denominador a exclusão dos zeros válidos da média.
- **Regressões.** Em `agg_total_obitos`, ambos perceberam que exigir um CID de morte preenchido exclui óbitos. Helium escolheu numerador e Sonnet população. Em `uti_total`, a restrição a um único tipo de UTI provocou a mesma divisão. Em `s54_x40`, trocar AIHs distintas por linhas de realização gerou conflito entre unidade e numerador. A fronteira entre evento medido e coorte permanece uma fonte de incerteza.
- **Abstenção.** Os pareceres principais indeterminados passaram de 33 para dois em Helium e de 67 para seis em Sonnet. A aceitação conjunta das referências passou de 286 para 334. Menos dúvidas também podem refletir excesso de confiança. Não há decisão humana para distinguir as causas.

Na 6.6, 51 pares tiveram divergência de decisão entre os juízes, contra 102 na 6.5. Houve 32 SQLs com diferença de veredito e 21 com divergência apenas de classe. Dois pares tiveram divergência nos dois lados. Os outros 38 alertas incluem discordância com o rótulo inicial, falhas e plausibilidade. Os motivos no CSV podem se sobrepor. Dos 334 pares com referência aceita por ambos, 299 também tiveram a classe proposta no alterado e 283 satisfizeram a exigência adicional de plausibilidade conjunta.

Para a adjudicação, manter os diagnósticos ocultos dos dois revisores humanos até o registro dos julgamentos independentes. Incluir conhecimento de SIH/SUS ou epidemiologia, arbitragem por terceiro e nova conferência no DuckDB se houver correções. Ver [protocolo 6.2](ETAPA_6_2.md).

## Concordância entre modelos

| Medida | 6.5 | 6.6 | Critério pontual |
|---|---:|---:|---|
| Duas avaliações válidas | 734/744 (98,66%) | 731/744 (98,25%) | 100% |
| Veredito | 658/734 (89,65%) · κ 0,8155 | 699/731 (95,62%) · κ 0,9132 | ≥90% e κ ≥0,80 |
| Classe dado erro único | 317/347 (91,35%) · κ 0,8967 | 343/364 (94,23%) · κ 0,9309 | ≥80% e κ ≥0,70 |
| Rótulo detalhado | 628/734 (85,56%) · κ 0,8123 | 678/731 (92,75%) · κ 0,9005 | Descritivo |
| Ambos detectam um erro único no alterado | 337/372 (90,59%) | 363/372 (97,58%) | ≥80% |
| Confirmação integral | 217/372 (58,33%) | 283/372 (76,08%) | ≥80% |
| Estabilidade de Helium | 75/80 (93,75%) | 75/80 (93,75%) | ≥90% |
| Estabilidade de Sonnet | 74/80 (92,50%) | 74/80 (92,50%) | ≥90% |

O veredito distingue correto, erro único, múltiplos erros e indeterminado. Para o rótulo detalhado substituímos erro único pela respectiva classe. Usamos κ nominal de Cohen. A confirmação integral exige que ambos aceitem a referência, atribuam a classe original ao alterado e julguem o desvio plausível.

### Diferenças nos mesmos itens

| Medida | Base comum | 6.5 → 6.6 | Ganhos | Perdas | Δ em p.p. (IC 95%) |
|---|---:|---:|---:|---:|---:|
| Integral | 372 pares | 217 → 283 | 94 | 28 | 17,74 (12,14 a 23,36) |
| Veredito | 722 SQLs | 647 → 691 | 68 | 24 | 6,09 (3,48 a 8,78) |
| Detalhado | 722 SQLs | 619 → 670 | 84 | 33 | 7,06 (4,23 a 9,97) |
| Classe | 331 SQLs | 303 → 313 | 19 | 9 | 3,02 (-0,30 a 6,33) |

Um ganho indica que a condição passou a ser satisfeita. Na concordância isso inclui consensos incorretos. A base comum evita atribuir à nova rubrica uma diferença causada apenas pela mudança de casos elegíveis.

### Confirmação integral por classe provisória

| Classe | 6.5 | 6.6 | Ganhos | Perdas |
|---|---:|---:|---:|---:|
| Agrupamento | 14/27 (51,85%) | 18/27 (66,67%) | 7 | 3 |
| Denominador | 14/31 (45,16%) | 20/31 (64,52%) | 8 | 2 |
| Numerador | 16/30 (53,33%) | 22/30 (73,33%) | 9 | 3 |
| Populacao | 49/98 (50,00%) | 77/98 (78,57%) | 35 | 7 |
| Ranking | 35/46 (76,09%) | 36/46 (78,26%) | 8 | 7 |
| Tempo | 46/85 (54,12%) | 66/85 (77,65%) | 23 | 3 |
| Territorio | 27/31 (87,10%) | 27/31 (87,10%) | 1 | 1 |
| Unidade | 16/24 (66,67%) | 17/24 (70,83%) | 3 | 2 |

## Custo bruto de inferência

| Modelo | Lotes 6.6 | Tentativas | Entrada | Saída | USD 6.5 | USD 6.6 |
|---|---:|---:|---:|---:|---:|---:|
| Helium | 4 | 843 | 1661659 | 947726 | 4,5027 | 4,8002 |
| Sonnet | 3 | 838 | 2555503 | 192805 | 2,5497 | 3,5195 |
| Total | 7 | 1681 | 4217162 | 1140531 | 7,0524 | 8,3197 |

Aumento estimado de US$ 1,2673 (+17,97%). Dos US$ 8,3197, US$ 7,4685 correspondem à revisão principal e US$ 0,8513 aos retestes, com arredondamento independente. Os US$ 0,2291 das tentativas adicionais já estão incluídos. Estimativa pelo consumo de todas as respostas, sem cache reportado. Por milhão de tokens de entrada/saída, aplicamos US$ 0,75/3,75 para [Helium](https://cloud.google.com/model-garden/pricing) com o [desconto de lote](https://docs.cloud.google.com/gemini/platform/models/consumption-options/batch-inference) e US$ 1/5 para [Sonnet 5.5 em lote](https://platform.claude.com/docs/en/about-claude/pricing). Não inclui impostos, armazenamento, outros estudos ou créditos promocionais. O desconto de créditos GCP não foi confirmado.

Os lotes principais de Helium e Sonnet levaram 215 e 97 segundos, ante 251 e 146 na 6.5. Os inícios foram escalonados. Tempo de fila e processamento assíncrono não estima latência de chat.

**Falhas.** Das 1.648 solicitações iniciais, 19 de Helium e 14 de Sonnet precisaram de nova tentativa. Persistiram oito truncamentos de Helium e cinco respostas inválidas de Sonnet na revisão principal (quatro evidências vazias e um trecho ausente), além de dois truncamentos de Helium na estabilidade. Os 13 SQLs incompletos da revisão principal pertencem a 13 pares. As taxas de estabilidade ficaram iguais às da 6.5, contando resposta ausente como falha.

## Desenho e interpretação

Em 20/12/2026, congelamos a [nova rubrica](rubrica_66.txt) antes de enviar os lotes. O [manifesto](results/etapa_66/config.json) registra SHA-256 dos arquivos, modelos e sementes. Reexecutamos a [auditoria no DuckDB](ETAPA_6_3.md) e reproduzimos o CSV da etapa 6.3. A comparação usa as 372 perguntas de desenvolvimento da v3.1, duas consultas por ID. Os 28 casos excluídos, os pilotos e o futuro controle cego continuam de fora.

- **Glossário.** Conferimos o [dicionário](../knowledge/sihrd9.yaml), o [perfil do banco](auditoria/PERFIL.md) e as dimensões do DuckDB. Incluímos marcadores de ausência, sexo e raça/cor, especialidade do leito, catálogos complementares, indicadores municipais, grão de AIH e realização, períodos e convenções geográficas. Alta continua a data padrão. Avisos narrativos sobre cobertura parcial pertencem ao chat.
- **Critérios de classe.** A decisão que muda o significado prevalece sobre a cláusula SQL. Data e território têm prioridade sobre efeitos indiretos. Ranking trata do corte e da ordem, agrupamento da dimensão apresentada e unidade da entidade contada. População delimita elegibilidade, numerador define o evento ou componente dentro da coorte e denominador define a base da taxa ou média. A rubrica explicita o desempate para médias que ignoram zeros válidos e para contagens de preenchimento. Os rótulos da 6.3 permanecem provisórios e podem entrar em conflito com essas fronteiras.
- **Controle.** O [plano](results/etapa_66/plano.csv) é idêntico ao da 6.5. Conferimos as 1.648 entradas antes do envio, preservando pergunta, SQL, ordem de apresentação, esquema de resposta, esforço médio, limite de 2.048 tokens e juízes. Cada consulta foi apresentada isoladamente, sem o outro SQL, rótulo, resultado, microdados ou diagnóstico anterior. A API não garante ordem de execução. Enviamos lotes separados para os 744 candidatos principais e os 80 de estabilidade por juiz, com os mesmos cinco pares por classe. A primeira decisão válida prevalece. Uma resposta indeterminada é válida. Só falhas técnicas admitem uma tentativa adicional, sempre em lote.
- **Análise.** Mantivemos as fórmulas, limites e denominadores da [6.5](ETAPA_6_5.md). Na [comparação pareada](results/etapa_66/comparacao.csv), cada SQL precisa ser elegível nas duas rodadas para comparar concordância. Na comparação de classe, ambos os modelos precisam apontar um erro único nas duas rodadas. A confirmação integral mantém todos os 372 pares, contando ausência como não confirmação. Para cada diferença de taxas usamos 10.000 reamostragens com reposição das famílias elegíveis, semente 6601, percentis 2,5 e 97,5. Os 362 grupos aproximam famílias por estrutura de SQL. [Intervalos marginais](results/etapa_66/intervalos.csv) reproduzem o método anterior por família e por ID.
- **Limites.** As duas alterações de instrução ocorreram juntas, após inspecionar falhas dos mesmos casos. Uma execução sequencial por rubrica também está sujeita a variação do serviço e dos modelos. Os intervalos refletem a variação entre grupos neste conjunto, sem medir incerteza por atualização de modelos. Trata-se de uma análise exploratória de desenvolvimento. Não mede ganho de acurácia do agente nem validação humana. Nenhum SQL ou gabarito foi modificado e nenhum verificador foi implementado nesta etapa.

## Reprodução local

Os comandos abaixo não chamam provedores. Eles recriam as entradas privadas, verificam o congelamento, recontam os pareceres publicados e calculam as diferenças pareadas.

```bash
dados="$(mktemp -d)"
.venv/bin/python -m eval.revisao_65 "$dados" --versao 6.6
cmp "$dados/config.json" eval/results/etapa_66/config.json
cmp "$dados/plano.csv" eval/results/etapa_65/plano.csv
.venv/bin/python -m eval.resumo_65 --pasta eval/results/etapa_66 --intervalos
.venv/bin/python -m eval.compara_66
.venv/bin/python -m unittest eval.testa_revisao_65 eval.testa_revisao_66
```

Para uma replicação paga, siga o [procedimento de envio da 6.5](ETAPA_6_5.md#reprodução-sem-nova-cobrança) usando exclusivamente os pedidos recriados para a 6.6. Para conciliar retornos use `.venv/bin/python -m eval.coleta_65 "$dados" "$dados/resumo" --versao 6.6`. Nunca use os resultados do reteste de estabilidade em substituição aos principais. Preserve os arquivos privados fora do Git e use diretório novo para cada coleta.

## Artigo e bibliografia

O [manuscrito](../paper/main.tex) usa a [bibliografia BibTeX](../paper/references.bib). O relato separa o estudo de interrupções, o [replay com Luna](DECISIONS_LUNA.md), esta revisão automatizada e as futuras comparações do verificador. O material enviado aos juízes não continha o artigo.

- Conferimos os dados de publicação do [CBMS 2026](https://doi.org/10.1109/CBMS69103.2026.00015) no Crossref e a ligação com o [arquivo de avaliação](https://github.com/DAVINTLAB/datasus-conversational-agent). A página de [morbidade do DATASUS](https://datasus.saude.gov.br/acesso-a-informacao/morbidade-hospitalar-do-sus-sih-sus/) documenta os dois recortes territoriais. O título de [Oliveira et al.](https://doi.org/10.1590/S0102-311X2004000200006) segue o original em português.
- Para as sete publicações da ACL Anthology, usamos metadados da editora. Para [Yao et al.](https://aclanthology.org/D19-1547.pdf), a paginação do PDF (5447–5458) prevaleceu sobre a divergência de uma página do Crossref.
- Usamos a versão publicada do [SCARE](https://proceedings.mlr.press/v297/lee26b.html) e incluímos [Kim et al.](https://proceedings.mlr.press/v267/kim25e.html) para contextualizar erros compartilhados entre modelos. [Sentinel](https://arxiv.org/abs/2610.04156) está citado como preprint. A publicação da [ClickHouse sobre Jev](https://clickhouse.com/blog/agentic-analytics-benchmark-jev) e o [guia da API Decisions](https://developers.openai.com/api/docs/guides/decisions) são fontes técnicas. A verificação bibliográfica incluiu metadados e trechos ou resumos pertinentes, sem replicação externa dos trabalhos.
