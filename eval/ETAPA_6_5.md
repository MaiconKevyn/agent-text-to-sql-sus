# Etapa 6.5 · Revisão semântica dos 372 pares da v3.1

**Manter a revisão humana de todos os pares.** Helium e Sonnet 5.5 confirmaram integralmente 217/372 pares (58,33%). A meta de 80% exigia 298. Os 155 restantes incluem dúvidas, falhas técnicas e discordâncias. Não se pode concluir que sejam 155 erros no gabarito. A triagem mede concordância entre modelos, sem estimar acurácia do agente.

[Todos os pares](results/etapa_65/pares.csv) · [Casos sinalizados](results/etapa_65/divergencias.csv) · [Decisões e tentativas](results/etapa_65/pareceres.csv) · [Matriz](results/etapa_65/matriz.csv) · [Recortes](results/etapa_65/metricas.csv) · [Intervalos](results/etapa_65/intervalos.csv) · [Consumo](results/etapa_65/consumo.csv) · [Lotes](results/etapa_65/lotes.csv)

## Resultados antes da arbitragem

| Indicador | Contagem | Taxa (IC 95% por família) | κ de Cohen (IC 95%) | Meta pontual |
|---|---:|---:|---:|---|
| Duas avaliações válidas por SQL | 734/744 | 98,66% (97,8–99,5) | — | 100% · falhou |
| Acordo no veredito | 658/734 | 89,65% (87,4–91,8) | 0,816 (0,777–0,853) | ≥90% e κ ≥0,80 · falhou na taxa |
| Classe quando ambos apontam erro único | 317/347 | 91,35% (88,3–94,3) | 0,897 (0,860–0,932) | ≥80% e κ ≥0,70 · passou |
| Rótulo detalhado em todos os SQLs comparáveis | 628/734 | 85,56% (83,0–88,0) | 0,812 (0,780–0,843) | Descritivo |
| Ambos apontam erro único no alterado | 337/372 | 90,59% (87,5–93,5) | — | ≥80% · passou |
| Confirmação integral do par | 217/372 | 58,33% (53,2–63,4) | — | ≥80% · falhou |
| Reteste de Helium | 75/80 | 93,75% (88,4–98,6) | — | ≥90% · passou |
| Reteste de Sonnet 5.5 | 74/80 | 92,50% (86,7–97,6) | — | ≥90% · passou |

O veredito distingue correto, erro único, múltiplos erros e indeterminado. No rótulo detalhado, a classe substitui “erro único”. A análise de classe inclui as oito classes e “outra”, em 337 consultas alteradas e dez referências. κ é nominal, sem pesos. Os intervalos do veredito e da repetibilidade cruzam suas metas. Ausências saem apenas dos acordos que requerem decisões comparáveis. O [piloto 6.4.1](ETAPA_6_4_1.md) teve 30/32 confirmações com pares didáticos distintos. A diferença é descritiva, sem comparação pareada.

### Como se chega a 217

1. Ambos aceitaram 286 referências. Das 86 restantes, 50 tiveram vereditos diferentes, 20 receberam duas abstenções, dez foram questionadas por ambos e seis ficaram incompletas.
2. Entre os 286, ambos também identificaram a classe original no alterado em 231. Nos outros 55 houve 18 divergências de veredito, 29 de classe e oito consensos contrários ao rótulo.
3. Desses 231, faltou plausibilidade conjunta em 14. Restaram 217. Um deles (`gt_gt231`) teve reteste ausente e segue sinalizado. A estabilidade é uma medida separada.

| Sobre os 372 pares | Helium | Sonnet 5.5 |
|---|---:|---:|
| Aceitou a referência | 319 | 301 |
| Viu erro único no alterado | 362 | 341 |
| Identificou a classe proposta | 340 | 310 |
| Indeterminado nos 744 SQLs | 33 (4,44%) | 67 (9,01%) |
| Múltiplos erros nos 744 SQLs | 5 (0,67%) | 0 |

A confirmação variou de 14/31 em denominador e 49/98 em população a 27/31 em território. Por dificuldade, foram 36/82 fáceis, 59/99 médias, 60/97 difíceis e 62/94 muito difíceis. Excluir a pergunta presente no prompt resultou em 217/371. Excluir também as 20 idênticas às de 2026 presentes nos pares resultou em 203/351 (57,83%). Os [recortes por origem e classe](results/etapa_65/metricas.csv) são exploratórios.

## Divergências e prioridades

**106 SQLs em 102 pares** tiveram decisões detalhadas diferentes. Foram 50 discordâncias de veredito na referência e 26 no alterado, com quatro pares em comum. Em 54 das 76, um dos juízes se absteve. Em outros 30 SQLs alterados os juízes viram um único erro e divergiram na classe, incluindo nove classificações de população por Helium e numerador por Sonnet.

O [CSV de alertas](results/etapa_65/divergencias.csv) tem 156 IDs distintos. Filtrar `divergencia_juizes=1` recupera os 102. Os 54 restantes têm outros alertas, inclusive reteste e plausibilidade. O campo `revisar` admite múltiplos motivos. O [SQL alterado](pares_63.yaml) pode ser vinculado por ID à [referência e à pergunta](sihrd9_v31.yaml). Exemplos reexecutados no DuckDB seguem a ordem referência → alterado.

| ID | Diferença observada | Helium / Sonnet no alterado |
|---|---|---|
| `temp_marco_2021` | Alta → admissão em março de 2021, 984.045 → 1.000.513 | Tempo / correto |
| `agg_media_permanencia` | Excluir duração zero da média, 4,9199 → 5,2771 dias | Denominador / população |
| `gt_gt153` | CID de morte preenchido → não nulo, 2.843.719 → 211.824.495 | Correto / correto |
| `gt_gt167` | Ocupação informada → não nula, 22.168 → 211.824.495 | Correto / correto |
| `c24_cid_discordante` | CID de morte preenchido sem óbito marcado em 2012–2013 → não nulo, 0 → 21.414.574 | Correto / correto |

**Risco compartilhado.** Em 13 alterados, os juízes concordaram fora da classe proposta. Oito receberam outra classe, dois ficaram indeterminados e os três últimos exemplos acima foram aceitos. O [dicionário local](../knowledge/sihrd9.yaml) e o [perfil](auditoria/PERFIL.md) documentam códigos de ausência como `000000` em CBOR e vazio ou `0000` em CID_MORTE. O glossário comum omitiu essas convenções. Isso sugere um problema de contexto que precisa de um teste separado. Por exemplo, em `demo_mulheres_2019`, ambos também citaram a falta de códigos de sexo ao se absterem na referência.

**Próximo passo do [protocolo](ETAPA_6_2.md).** Dois revisores independentes, um com experiência em SIH/SUS ou epidemiologia, examinam todos os 372 pares sem acesso a estes diagnósticos nem aos rótulos anteriores. Um terceiro arbitra após o registro inicial. Comparar concordância humana e automatizada separadamente e repetir a auditoria de qualquer par corrigido antes de congelar a versão adjudicada. Reservar esta lista para análise posterior à avaliação cega.

## Tentativas, tempo e custo

Foram 1.488 pareceres principais planejados, 160 de estabilidade e 31 novas tentativas técnicas. Os sete lotes retornaram todas as 1.679 solicitações. A primeira passagem teve 24 truncamentos de Helium, dois trechos ausentes e cinco incompatibilidades de plausibilidade de Sonnet. Persistiram 14 falhas após a tentativa adicional.

- Principal de Helium, seis referências truncadas — `c24_media_acompanhante`, `gt_gt128`, `gt_gt114`, `gt_gt202`, `gt_gt225`, `c32_sec`.
- Principal de Sonnet, quatro alterados com plausibilidade incompatível — `c32_parto`, `c24_mediana_uti`, `c24_variacao_cirurgia`, `s54_d01`.
- Reteste de Helium, quatro referências truncadas — `gt_gt128`, `gt_gt225`, `gt_gt231`, `c24_variacao_cirurgia`. Em outra referência o parecer mudou de indeterminado para correto. Sonnet mudou três vereditos em referências, duas classes em alterados e teve uma repetição sem parecer principal válido.

| Modelo | Tentativas | Entrada | Saída com raciocínio | Principal USD | Estabilidade USD | Total USD |
|---|---:|---:|---:|---:|---:|---:|
| Gemini Helium | 849 | 1.059.029 | 988.908 | 4,0135 | 0,4892 | 4,5027 |
| Claude Sonnet 5.5 | 830 | 1.614.449 | 187.056 | 2,2997 | 0,2500 | 2,5497 |
| Total | 1.679 | 2.673.478 | 1.175.964 | 6,3132 | 0,7392 | **7,0524** |

Consumo reportado em todas as tentativas, sem cache contabilizado. As novas tentativas custaram US$ 0,2100 já incluídos. Estimativa bruta de inferência Batch por milhão de tokens de entrada/saída em USD conforme [Google Cloud](https://cloud.google.com/model-garden/pricing) (0,75/3,75) e [Anthropic](https://platform.claude.com/docs/en/about-claude/pricing) (1/5). Exclui pilotos anteriores, armazenamento, tributos e possíveis créditos. O abatimento do GCP não foi confirmado. Da criação ao término, os lotes principais levaram 251 s e 146 s, respectivamente. Foram 8 min 49 s do início do primeiro lote ao término do último, incluindo filas, conferências e tentativas adicionais. O tempo de lote não mede latência do agente.

## O que ficou congelado

Em 20/12/2026, reexecutamos a [auditoria 6.3](ETAPA_6_3.md) no DuckDB e reproduzimos o CSV anterior, inclusive as 28 exclusões. Mantivemos os 372 pares de desenvolvimento da v3.1. Os dois pilotos de 32 pares, a v3.2 e o futuro controle cego ficaram fora. Os juízes trabalham apenas na revisão do material experimental. Nenhuma alteração no chat, nos gabaritos ou nos verificadores B4–B7.

- Antes do envio, fixamos a [rubrica e o glossário da 6.4.1](rubrica_641.txt), o [plano por ID](results/etapa_65/plano.csv) e o [manifesto](results/etapa_65/config.json) com SHA-256 dos dados e dos quatro lotes. Esforço médio e limite de 2.048 tokens. Os identificadores retornados coincidiram com os solicitados, sem garantia de imutabilidade futura dos aliases.
- Uma pergunta e um SQL por solicitação independente, sem o outro candidato, rótulo, origem, ID do caso, resultado do banco, exemplos resolvidos ou parecer alheio. Dois blocos embaralhados por juiz, com 186 referências no primeiro bloco e designação complementar. A ordem de envio não garante a ordem de processamento em lote.
- Cada modelo recebeu 744 candidatos e repetiu 80 em outro lote, com blocos invertidos. Sorteamos antes do envio cinco pares por classe. Usamos o primeiro parecer válido, com uma única nova tentativa por falha técnica. A repetição de estabilidade não substitui um parecer principal. Incerteza é decisão válida. Os dados brutos ficaram em arquivos locais privados.
- Os intervalos percentis de 95% usam 10.000 reamostragens de 362 grupos, mantendo juntos candidatos, juízes e repetições. O agrupamento por estrutura do SQL de referência normaliza literais, aliases e espaços e reúne também o par inverso J18/J18.9. É uma aproximação de família de intenção, sujeita a separar perguntas relacionadas. Publicamos também o cálculo por ID. Os intervalos descrevem a variação nesta coleção de desenvolvimento.
- O glossário curto do piloto não cobre todos os campos, códigos e valores ausentes do SIHRD9. A concordância pode refletir lacunas comuns. Para preservar a comparabilidade, nenhuma definição foi ajustada após o envio.

## Reprodução sem nova cobrança

Na raiz do repositório, os dois primeiros comandos recriam as entradas privadas e conferem os hashes. Os demais recalculam os resultados usando as decisões publicadas.

```bash
dados="$(mktemp -d)"
.venv/bin/python -m eval.revisao_65 "$dados"
cmp "$dados/config.json" eval/results/etapa_65/config.json
.venv/bin/python -m eval.resumo_65 --intervalos
.venv/bin/python -m unittest eval.testa_revisao_65
```

Para replicar a coleta paga, enviar os JSONL do Helium em [lotes do Vertex AI](https://docs.cloud.google.com/gemini/platform/models/consumption-options/batch-inference) e as linhas de cada JSONL do Sonnet como array `requests` na [Messages Batches API](https://platform.claude.com/docs/en/build-with-claude/batch-processing). Salvar o retorno JSONL de cada lote com o mesmo nome e extensão `.results` na pasta privada. Conciliar com `.venv/bin/python -m eval.coleta_65 "$dados" "$dados/resumo"`. A correspondência usa a mensagem integral no Vertex e o identificador opaco na Anthropic. Enviar uma única vez apenas os arquivos `*-retry.jsonl` gerados para falhas técnicas, salvar os retornos e repetir a conciliação. Recontar com `.venv/bin/python -m eval.resumo_65 --pasta "$dados/resumo" --intervalos`. Não misturar coletas. Os scripts de reprodução não enviam requisições.
