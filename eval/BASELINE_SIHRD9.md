# Linha de base do agente · SIHRD9 v2.2

18 de dezembro de 2026 · `feature/decision_engine` · DuckDB 1.5.5 · 211.824.495 internações · `gpt-6-luna` em geração e resposta

**260 de 272 casos passaram nos critérios automáticos (95,6%).** A execução com modelo obteve 249/272 antes da revisão dos gabaritos. Foram reavaliadas as mesmas respostas após examinar as divergências. Os dois resultados estão preservados. Esta pontuação serve para acompanhar regressões no conjunto de desenvolvimento. A generalização para perguntas de usuários continua em aberto.

[Resultado final](results/eval_009/resumo.md) · [CSV por pergunta](results/eval_009/casos.csv) · [Primeira medição](results/eval_007/resumo.md) · [Controle separado](results/eval_006/resumo.md) · [Histórico](results/indice.md)

| Medida | Resultado |
|---|---:|
| Ação correta no conjunto principal | 272/272 |
| SQL executado com sucesso | 266/266 |
| Mesmas linhas e mesma largura, permitida permutação de colunas | 178/266 |
| Todas as colunas exigidas presentes, com colunas adicionais | 76/266 |
| Total de resultados equivalentes nas colunas exigidas | **254/266 (95,5%)** |
| Recusas com justificativa compatível na revisão dos seis textos | 6/6 |
| Pontuação sem a pergunta também presente no prompt | 259/271 (95,6%) |
| Controle adicional, na primeira execução | 12/12 |
| Mediana e p95 por pergunta sob concorrência | 7,87 s e 19,98 s |
| Duração do lote após cálculo das referências | 314,71 s |

**Como ler os tempos.** O lote principal teve até oito solicitações simultâneas, uma conexão compartilhada pelo agente e algumas verificações locais concorrentes durante a coleta. O relógio cobre `ask` até a resposta inteira, incluindo espera pela conexão. O controle usou quatro solicitações paralelas. Não comparar estes tempos ao primeiro texto de uma sessão interativa ou à mediana de uma rodada sequencial. Para medir ganhos de tempo, repetir sob carga controlada.

**Comparação de avaliadores.** Nas mesmas 266 predições e referências v2.2, o comparador do commit `186f11b` teria aprovado 257. Sete aprovações antigas viraram falhas e quatro reprovações viraram acertos. O saldo esconde diferenças importantes, como a sexta linha de raça/cor que antes era descartada. A última coluna do CSV registra a decisão do comparador legado sobre as linhas, sem os critérios de texto.

## Onde estão as diferenças

| Casos | Evidência da revisão |
|---|---|
| `agg_valor_total`, `gt_gt053`, `gt_gt099`, `gt_gt110`, `gt_gt187`, `gt_gt198` | Seis somas monetárias. Os valores foram acumulados pelo agente em ponto flutuante. No total nacional a referência em decimal e a soma em centavos inteiros concordam em R$ 339.253.324.658,65. O agente informou R$ 339.253.324.656,15. Outras três execuções locais da soma em ponto flutuante variaram entre finais de R$ 656,12 e R$ 656,13. A diferença financeira é pequena na escala do total e permanece como falha no critério de centavos. |
| `gt_gt039` | O SQL usou a causa preenchida sem exigir o indicador de morte. Para J960 retornou 119.398 em vez de 119.388 entre as mulheres no período pedido. |
| `gt_gt141` | A pergunta genérica sobre diabetes foi interpretada incluindo a categoria O24. A referência limita-se às categorias E10 a E14. O texto declarou a escolha. Há ambiguidade de definição a revisar com o domínio. |
| `gt_gt179` | A referência pede raça/cor identificada. A consulta incluiu uma sexta linha sem informação. O avaliador legado apagava essa diferença. |
| `gt_gt220` | O gabarito agrega os 12 meses do calendário em dois grupos por mês, com categoria J. A resposta separou 216 meses cronológicos e incluiu U049. A pergunta mensal admite mais de uma interpretação. |
| `gt_gt222` | A consulta adicionou um mínimo de mil internações ausente do pedido. Esse corte mudou o primeiro município do ranking. |
| `gt_gt231` | O corte rígido na troca de campos perdeu registros de 2014. Nos óbitos, a referência encontrou 96.813 internações com diagnóstico secundário e a resposta 87.324. |

As diferenças são de natureza distinta. Nenhuma foi removida do denominador. Recomenda-se revisar primeiro os filtros clínicos, o denominador e os critérios de inclusão. Uma opção para reduzir os erros de soma é testar agregação em centavos no agente em uma etapa posterior.

### Por que houve revisão após a primeira medição

A [execução 7](results/eval_007/resumo.md) registrou **249/272**. Os resultados foram inspecionados e congelados. O [primeiro recálculo](results/eval_008/resumo.md) registrou **258/272**. A revisão final corrigiu o desempate dos hospitais e a equivalência das faixas etárias. Ela reutilizou os mesmos 272 enunciados, SQLs previstos, linhas, respostas e tempos. Os pontos recuperados são correções da medição, sem melhoria do agente. A revisão foi informada pelas divergências observadas e por isso esta é uma linha de base de desenvolvimento.

| IDs que mudaram | Justificativa |
|---|---|
| `gt_gt043` | Em 2014 houve 111.798 registros com DIAGSEC1 preenchido, sem DIAG_SECUN preenchido na mesma linha. A união dos campos recupera esses casos. O mesmo critério foi aplicado à série por desfecho. |
| `gt_gt078`, `gt_gt090`, `gt_gt191`, `gt_gt208` | O cadastro possui 293 descrições de CID associadas a múltiplos códigos e quatro códigos de nacionalidade com a descrição “Reservado”. Agrupar pela chave da dimensão preserva as entidades. A revisão incluiu os demais agrupamentos equivalentes. |
| `gt_gt083`, `gt_gt124` | A consulta por instrução não pedia ranking. A média móvel tinha sido arredondada a inteiro, embora o pedido não limitasse a precisão. |
| `gt_gt203`, `gt_gt230`, `gt_gt044` | Equivalências fechadas por caso, como “Fora do inverno” e `fora_inverno`, ou “Adulto (18 a 59)” e “Adulto” na faixa explicitada. Os testes rejeitam “Adulto (18 a 64)” nesse caso. |
| `gt_gt115` | Vários hospitais elegíveis na especialidade 87 empataram em R$ 0,00. A referência passou a usar o menor CNES como desempate determinístico, seguindo a convenção das demais consultas de hospitais. |

**Verificações independentes.** O procedimento 0303130059 em 2019 tem 22.274 registros para 4.196 AIHs. A contagem distinta coincidiu com uma consulta por existência. A contagem por códigos de hospital confirmou 208.325 altas no DF em 2020. O total de 48.509.476 internações de raça/cor sem informação foi conferido diretamente no fato.

**Validações adicionais.** A descoberta local passou em 23 testes. A suíte de gráficos passou em 7/7 com esclarecimento quando necessário. A continuidade passou em 3/3 ao confirmar a perspectiva e conferir filtros. As investigações reais concluíram 3/3 e 4/4 etapas respectivamente. Os testes de integração usam o agente atual e não entram no percentual do benchmark.

## O que mudou no benchmark

O [conjunto principal](ground_truth.yaml) é de desenvolvimento. A passagem para a SIHRD9 manteve os 272 IDs, inclusive nomes legados como `unans_nome_hospital`. Use o campo de ação para interpretar cada ID. A versão anterior está no histórico Git em `186f11b:eval/ground_truth.yaml`. Houve revisão do enunciado em 156 casos, inclusive para explicitar a perspectiva geográfica, as colunas pedidas, o período de análise e a unidade de contagem. Essa mudança pode facilitar algumas perguntas. A série v2 começa nesta execução e não permite atribuir uma diferença frente ao índice antigo a uma melhoria do agente.

| Ação anterior | Agora com SQL | Agora com recusa |
|---|---:|---:|
| 237 com SQL | 236 | 1 |
| 35 com recusa | 30 | 5 |

- Os cadastros de hospitais e indicadores socioeconômicos permitem responder a 30 perguntas antes marcadas como indisponíveis. Nas taxas por população, o ano do denominador e a perspectiva foram explicitados.
- A base começa em 2008. A pergunta sobre 2007 passou a exigir explicação de cobertura. As outras cinco recusas cobrem diárias de UTI inconsistentes, dois pedidos sobre gestação de risco, prescrição de medicamentos e reinternação individual.
- As 14 referências quebradas de procedimento passaram a usar a relação por AIH. O conjunto diferencia contagem de registros de realização e internações distintas. O caso de três procedimentos por faixa etária agora classifica dentro de cada faixa.
- Foram revisadas as especialidades do leito, os códigos de residência do DF, as dimensões complementares, os marcadores vazios de causa de morte e as colunas de diagnóstico secundário antes e depois de 2015. Os gabaritos de COVID adotam a convenção de codificação da base. A série anual pede aviso sobre 2025.
- Nas somas monetárias de grande volume, a referência soma valores em decimal com dois dígitos de centavos. O SQL gerado continua sujeito à própria escolha de tipo numérico.
- [Doze perguntas adicionais](controle.yaml) foram definidas antes das chamadas. Elas cobrem seis consultas, quatro recusas e dois esclarecimentos. Formam um controle pequeno, separado e construído no projeto. Após a primeira leitura de resultados, devem ser tratadas como casos de regressão conhecidos.

## Como interpretar os resultados

1. A pré-validação exige IDs únicos, ação compatível com o gabarito, referências executáveis, resultados com dados e recomposição do total de internações em 13 distribuições completas. Um erro bloqueia a inferência. O [snapshot](gold_snapshot.json) guarda os resultados de referência com o hash do conjunto.
2. Cada chamada síncrona a `ask` recebe apenas a pergunta, sem histórico, respostas ou SQL de referência. O relatório separa ação, execução bem-sucedida, correspondência de linhas e requisitos textuais. Os testes de diálogos rodam à parte.
3. O [comparador](scoring.py) preserva linhas duplicadas, nulos, categorias sem informação e a associação entre rótulo e valor. Permite permutar colunas, e linhas apenas quando o caso admite. A normalização de texto considera caixa, acentuação e espaços. Código em texto preserva zeros iniciais. Prefixos e semelhança lexical não concedem acerto.
4. Contagens inteiras são exatas. Para números contínuos, `decimal_places` define a precisão antes da execução. O arredondamento usa metade para longe de zero, normalmente duas casas e cinco nas coordenadas. Trazer colunas adicionais é permitido quando há uma projeção que reproduz integralmente o gabarito. A coluna `modo` dos CSVs distingue esses casos. O conteúdo extra não é certificado.
5. O critério automático completo exige resposta não vazia, ação correta, resultados esperados para consultas e termos obrigatórios onde especificados. A busca de termos não entende negações. Uma coincidência numérica nesta base não demonstra equivalência lógica do SQL nem a qualidade integral do texto. Os testes de investigação são verificações funcionais, sem julgamento científico do relatório.

## Reprodução

A execução usa o ambiente local da branch `feature/decision_engine` baseado em `186f11b`, com modificações anteriores no agente e o arquivo `knowledge/sihrd9.yaml` local. O SHA do Git sozinho não recompõe esse ambiente. O avaliador grava SHA-256 dos arquivos Python de `src`, esquema, avaliador e conjunto. Para repetir o experimento, use o mesmo banco nacional, o mesmo modelo em geração e resposta e o mesmo número de trabalhadores. Os relatórios JSON completos, com perguntas, respostas e linhas, seguem a política local do projeto e ficam fora do Git.

```bash
# Verificação local sem inferência
.venv/bin/python -m unittest discover -s eval -p 'testa_*.py' -v
.venv/bin/python -m eval.run_eval --validar
.venv/bin/python -m eval.run_eval --controle --validar

# Replay local das medições e revisões disponíveis nesta máquina
.venv/bin/python -m eval.rescore eval/results/eval_006/relatorio.json
.venv/bin/python -m eval.rescore eval/results/eval_007/relatorio.json
.venv/bin/python -m eval.rescore eval/results/eval_008/relatorio.json
.venv/bin/python -m eval.rescore eval/results/eval_009/relatorio.json

# Nova medição com chamadas pagas
.venv/bin/python -m eval.run_eval --workers 8 --nota "SIHRD9 v2.2"
.venv/bin/python -m eval.run_eval --controle --workers 4
```

O comando da medição retorna 1 se algum caso falhou, mesmo quando concluiu e gravou todos os resultados. O replay retorna 1 se a classificação mudou. Para atualizar a referência depois de uma revisão deliberada, use `python -m eval.build_gold`. Os scripts de migração antigos não aplicam alterações sobre um conjunto versionado.

Em comparações futuras, mantenha fixos enunciados, referências, comparador e recorte. Analise por ID quais casos foram perdidos e quais foram recuperados. Repita medições pareadas antes de atribuir diferenças pequenas à arquitetura.
