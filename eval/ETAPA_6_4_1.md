# Etapa 6.4.1 · Calibração da revisão semântica do SIHRD9

Em 20/12/2026, Helium e Sonnet 5.5 aceitaram as 32 referências provisórias e identificaram os 32 SQLs alterados em sessões isoladas. **30 dos 32 pares (93,75%) tiveram confirmação integral**, ante 25/32 no piloto anterior. O custo bruto estimado subiu 33,94%. A calibração atende às metas de triagem. Ainda falta revisão humana independente antes de considerar os rótulos validados.

[32 pares novos](pares_641.yaml) · [Rubrica](rubrica_641.txt) · [Configuração](results/etapa_641/config.json) · [Decisões](results/etapa_641/candidatos.csv) · [Consumo](results/etapa_641/consumo.csv) · [Dados do piloto anterior](results/etapa_641/anterior/)

## Desenho e correções

O protocolo de referência é o da [etapa 6.2](ETAPA_6_2.md). Os 372 pares da [etapa 6.3](ETAPA_6_3.md) e as 180 famílias reservadas para o controle independente ficaram fora do piloto. Os dois pilotos usaram, cada um, 32 pares didáticos, quatro por classe, com 64 candidatos por avaliador e mais 32 apresentações de estabilidade. Essa calibração ampliada substitui a ideia inicial de testar apenas 16 candidatos.

1. **Plausibilidade.** Primeiro decidir se o SQL satisfaz a pergunta. Em caso de erro, avaliar separadamente se um gerador poderia cometer aquela confusão, mesmo que o efeito seja óbvio. Exigir justificativa da plausibilidade e permitir incerteza. A rubrica também distingue o filtro de uma coorte do evento contado dentro dela.
2. **Formato e coerência.** Um único campo de decisão codifica o veredito e, para erro único, a classe. Os dois provedores recebem o mesmo esquema JSON. Exigir intenção, efeito e recorte literal do SQL. Conferir localmente o trecho, os valores permitidos e se a plausibilidade se aplica. O esquema impede combinações de campos incompatíveis. A interpretação do texto livre ainda exige auditoria.
3. **Saída.** Elevar o limite do Helium de 1.152 para 2.048 tokens, conservando o esforço médio e o limite do Sonnet. Oito das 96 respostas do Helium passaram de 1.152 tokens de saída incluindo raciocínio, três delas na coleta principal. O máximo foi 1.454. Nenhuma foi truncada.

O SIHRD9 local contém 211.824.495 internações. Antes da inferência, os SQLs passaram pelas proteções do agente, por EXPLAIN e pela execução no DuckDB 1.5.5 em modo somente leitura. Todos os pares retornaram resultados não vazios de mesma largura e divergentes no comparador. Em 27 pares a quantidade de linhas coincidiu. Em cinco ela mudou. Em N21, o recorte preliminar não diferenciava contagens de procedimentos e de AIHs. O recorte foi revisto e os 32 pares foram revalidados e congelados antes de qualquer chamada. Não alteramos os gabaritos após os pareceres.

A comparação textual normalizada excluiu repetições de perguntas e SQLs do piloto anterior e dos gabaritos v3.1 e v3.2, além de SQLs alterados da 6.3. Há famílias de intenção semelhantes. Estes são exemplos sintéticos de desenvolvimento sem adjudicação independente. A nova amostra e as três mudanças simultâneas impedem atribuir a diferença observada a uma correção específica. Não se trata de um teste pareado de superioridade entre versões.

## Coleta

Cada requisição recebeu a rubrica com glossário, uma pergunta e apenas um SQL. Nenhum rótulo, ID, parceiro, resultado do banco, parecer prévio ou microdado foi enviado. As referências ocuparam 16 posições no primeiro bloco de cada juiz e os lados se inverteram entre juízes. Os blocos foram embaralhados, com sementes fixas. A repetição usou dois pares por classe, com blocos invertidos. Só uma falha técnica permite uma segunda tentativa. Nenhum resultado da estabilidade preenche lacunas da primeira apresentação.

Modelos retornados pelo Vertex AI global e pela Anthropic direta, respectivamente, `gemini-helium` e `claude-sonnet-5-5`. O piloto usou chamadas individuais com até cinco em paralelo por provedor. Nesta rodada os dois provedores também executaram simultaneamente. A latência HTTP inclui conexão. A carga, o cliente HTTP, os candidatos, o tamanho do contexto e as condições de rede podem afetar a comparação. Os hashes da coleta e do script publicado constam no manifesto. Após a coleta, somente a sintaxe de dois dicionários e a captura explícita de duas variáveis de laço mudaram no executor.

## Métricas

| Indicador | 6.4 | 6.4.1 |
|---|---:|---:|
| Completude conjunta | 63/64 | 64/64 |
| Concordância no veredito entre comparáveis | 62/63 (98,41%) | 64/64 (100%) |
| Kappa de Cohen no veredito | 0,968 | 1,000 |
| Concordância de classe entre erros únicos de ambos | 29/31 (93,55%) | 31/32 (96,88%) |
| Kappa de Cohen na classe | 0,926 | 0,964 |
| Concordância no rótulo detalhado | 60/63 | 63/64 |
| Ambos aceitam a referência e identificam a classe esperada | 29/32 | 30/32 |
| Também consideram o erro plausível | 25/32 (78,13%) | 30/32 (93,75%) |
| Tentativas com falha técnica, incluindo estabilidade | 5/196 | 0/192 |

Para o veredito, cada classe de erro único conta como uma categoria comum. Correto, múltiplos e indeterminado permanecem distintos. O kappa nominal usa as marginais dos pareceres válidos. Na nova rodada a matriz de vereditos tem 32 aceitações e 32 erros únicos em acordo, sem discordâncias. Entre as 32 alterações, ambos marcaram plausibilidade positiva. A capacidade de rejeitar uma alteração artificial continua sem teste específico.

| Modelo e rodada | Referências aceitas | Alterações detectadas | Classe esperada | Rótulos estáveis entre comparáveis |
|---|---:|---:|---:|---:|
| Helium 6.4 | 32/32 | 31/32 | 30/32 | 31/31 |
| Helium 6.4.1 | 32/32 | 32/32 | 31/32 | 31/32 |
| Sonnet 6.4 | 31/32 | 32/32 | 31/32 | 32/32 |
| Sonnet 6.4.1 | 32/32 | 32/32 | 30/32 | 31/32 |

A completude atingiu 100%. Detecção, aceitação e acordo de veredito superaram 90%. As classes e a confirmação integral ultrapassaram 80%. Os kappas excederam 0,80 no veredito e 0,70 na classe. A estabilidade de 96,88% por juiz passou pelo critério de 95% do piloto.

### Revisão dirigida

- **N04, população.** Ambos identificaram a troca de ao menos uma diária de acompanhante por exatamente uma. Ambos classificaram o filtro como numerador. Em uma contagem simples, é preciso arbitrar a fronteira entre população e evento.
- **N19, tempo.** Ambos identificaram a troca do trimestre de alta pelo trimestre de admissão. Helium registrou tempo e Sonnet registrou agrupamento. A referência classifica pela data de origem.
- **Estabilidade.** O Helium passou de agrupamento para tempo em N25, ao trocar mês por ano. O Sonnet passou de população para numerador em N01, ao trocar o limite inclusivo de internação de sete dias por um limite estrito. Os vereditos permaneceram iguais.

Nos demais seis estratos houve confirmação integral nos quatro pares de cada classe. Revisar as quatro fronteiras acima com especialistas. Não interpretar unanimidade como garantia de acurácia.

## Tempo e custo

| Modelo e rodada | Média HTTP principal | Mediana | p95 | Tokens entrada / saída com estabilidade | USD principal | USD com estabilidade |
|---|---:|---:|---:|---:|---:|---:|
| Helium 6.4 | 5,21 s | 5,16 s | 7,00 s | 71.852 / 69.511 | 0,4186 | 0,6291 |
| Helium 6.4.1 | 6,35 s | 6,30 s | 7,97 s | 115.184 / 90.007 | 0,5561 | 0,8478 |
| Sonnet 6.4 | 1,95 s | 1,94 s | 2,36 s | 115.565 / 19.607 | 0,2743 | 0,4272 |
| Sonnet 6.4.1 | 2,61 s | 2,56 s | 3,36 s | 179.226 / 20.851 | 0,3777 | 0,5670 |

As duas rodadas incluem as tentativas técnicas e excluem a chamada avulsa de conectividade. O custo total estimado de US$ 1,0563 passou para US$ 1,4148. Preços por milhão de tokens de entrada e saída em USD conforme [Google Cloud](https://cloud.google.com/model-garden/pricing) (1,50 e 7,50) e [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing) (2 e 10). Não há descontos nessa estimativa. O relatório por SKU ainda não exibia a inferência na conferência de 20/12. O [Google informa defasagem de faturamento](https://docs.cloud.google.com/billing/docs/how-to/reports). Não atribuímos abatimento à promoção.

Mantendo o consumo médio principal em mais 744 candidatos e 80 repetições por avaliador, a projeção bruta seria US$ 7,16 no Google e US$ 4,86 na Anthropic. A complexidade dos SQLs e o uso de processamento em lote podem alterar o orçamento. Não iniciamos essa coleta.

## Reprodução

Na raiz, sem inferência paga, conferir os resultados agregados salvos e reproduzir a validação local com o banco configurado.

```bash
.venv/bin/python -m eval.resumo_641
.venv/bin/python -m unittest eval.testa_piloto_641
.venv/bin/python -m eval.piloto_641
```

Para uma nova execução paga, autenticar o gcloud no projeto do Vertex AI e configurar ANTHROPIC_API_KEY no ambiente ou no arquivo local .env. Usar uma pasta privada nova. Somente os CSVs sem respostas brutas podem ser publicados. Os identificadores locais de faturamento ficam fora do repositório.

```bash
dados="$(mktemp -d)"
.venv/bin/python -m eval.piloto_641 --executar "$dados" --projeto "$GOOGLE_CLOUD_PROJECT"
.venv/bin/python -m eval.resumo_641 --exportar "$dados" --destino "$dados/resumo"
```
