# O Decisions reconhece as falhas do Luna?

**Em 1.200 turnos, o OpenAI Decisions sinalizou 7 dos 27 erros e 223 dos 1.173 acertos.** Dos 230 alertas, só 3,04% coincidiram com uma falha. Eu manteria o fluxo atual. Usar todo alerta para pedir reparo exporia quase 32 respostas aprovadas a uma alteração por falha sinalizada. Nenhum SQL foi corrigido ou gerado de novo.

[Execução original](TERRA_LUNA_400.md) · [Configuração e rubrica](results/decisions_luna/config.json) · [Hashes ao concluir](results/decisions_luna/selo.json) · [Turnos](results/decisions_luna/turnos.csv) · [Métricas](results/decisions_luna/metricas.csv) · [Intervalos](results/decisions_luna/intervalos.csv)

## O que conta como detecção

A unidade é o SQL final de uma rodada. São 400 perguntas da v3.2, cada uma com três gerações Flex anteriores, incluindo repetições (940 pares distintos de pergunta e SQL). A referência principal é a nota completa original. Um alerta em um turno reprovado conta como detecção, mesmo sem prova de que o modelo identificou a causa. A referência secundária considera só o comparador de resultados SQL.

| Referência | Erros sinalizados | Erros sem alerta | Falsos positivos | Acertos sem alerta | Sensibilidade | Taxa de falsos positivos |
|---|---:|---:|---:|---:|---:|---:|
| Turno completo | 7 | 20 | 223 | 950 | 7/27 (25,93%) | 223/1.173 (19,01%) |
| Resultado SQL | 7 | 16 | 223 | 954 | 7/23 (30,43%) | 223/1.177 (18,95%) |

Quatro respostas omitiram a ressalva de 2025 parcial, invisível na consulta. Duas divergências adicionais se limitavam aos rótulos das séries ou categorias. Desconsiderando essas seis falhas apenas na análise exploratória, foram 7 alertas em 21 problemas de conteúdo ou de formato solicitado. Os gabaritos e as notas originais permanecem iguais. Passar no comparador em uma base não garante equivalência semântica.

| Rodada | Erros sinalizados | Falsos positivos | Incertezas, incluindo falhas |
|---|---:|---:|---:|
| 1 | 2/11 | 76/389 | 4 |
| 2 | 4/10 | 71/390 | 0 |
| 3 | 1/6 | 76/394 | 2 |

Os intervalos de 95% para o turno completo foram 8,3–47,8% de sensibilidade, 15,8–22,4% de falsos positivos e 0,85–5,88% de precisão. Usamos percentis de 10 mil reamostragens por pergunta, estratificadas por dificuldade, preservando juntas as três rodadas (semente 6204). Os intervalos descrevem a variação entre perguntas conhecidas. Excluindo o único exemplo literal no prompt original do gerador, restam 7/27 e 222/1.170.

## As 18 perguntas com erros

As colunas de rodada mostram apenas tentativas reprovadas pelo avaliador. A classe é a escolha do Decisions. “Nenhum” indica que aceitou todos os SQLs reprovados daquele ID. A descrição da causa vem da análise local das falhas.

| ID | Falha observada | Rodadas com erro | Alerta nessas rodadas |
|---|---|---|---|
| `s54_x15` | Incluiu atendimentos na própria UF no denominador das saídas | 1, 2, 3 | 1 e 2 · denominador |
| `cid_diabetes_permanencia` | Excluiu subcategorias de E14 | 3 | 3 · população |
| `s54_d11` | Dividiu grupos de CID por categoria | 2 | 2 · agrupamento |
| `s54_x30` | Alinhou altas pelo ano de entrada | 2 | 2 · tempo |
| `s54_x10` | Produziu seis grupos para cinco quintis | 2 | 2 · agrupamento |
| `s54_x35` | Mostrou sigla em lugar do código numérico da UF | 1 | 1 · território |
| `s54_x04` | Não exigiu as duas observações municipais necessárias | 1, 2, 3 | Nenhum |
| `s54_x49` | Perdeu a posição de quem saiu do top 20 | 1, 2, 3 | Nenhum |
| `unans_leitos` | Limitou a 100 linhas e depois usou o cadastro sem exigir o ano | 1, 2 | Nenhum |
| `gt_gt044` | Exigiu marca de UTI além do gasto positivo | 1 | Nenhum |
| `gt_gt216` | Ponderou as taxas anuais pelo volume de internações | 2 | Nenhum |
| `s54_x27` | Somou acumulados diários | 1 | Nenhum |
| `gt_gt226` | Usou 20% em lugar de 80% | 2 | Nenhum |
| `temp_ano_mais_obitos` | Omitiu o ano pedido | 1 | Nenhum |
| `gt_gt182` | Rótulos das séries de B342 | 1 | Nenhum |
| `gt_gt193` | Prefixos nos nomes de escolaridade | 1 | Nenhum |
| `gt_gt195` | Ressalva de 2025 | 3 | Nenhum |
| `gt_gt232` | Ressalva de 2025 | 1, 2, 3 | Nenhum |

Na triagem anterior, os 12 candidatos a revisão semântica direta renderam cinco detecções (quatro primeiras linhas da tabela). Os quatro dependentes de metadados municipais (`s54_x04` e `unans_leitos` R2) tiveram zero. São **5/16** no grupo priorizado. Os dois restantes vieram dos cinco casos indicados para regras ou conferência do resultado. Em `s54_x35` a categoria territorial é ampla demais para afirmar que reconheceu o erro de representação.

## Onde o alerta atrapalharia

- Houve detecções em 6 das 18 perguntas com erro. Os 223 falsos positivos atingiram 104 perguntas, 40 delas nas três rodadas. Em `s54_x10`, `s54_x30` e `s54_x35` a mesma classe apareceu também em uma solução aprovada. Em `gt_gt226` o verificador aceitou o erro e sinalizou as duas soluções aprovadas.
- Entre os 223 alertas indevidos, houve 145 resultados exatos e 78 aceitos com colunas extras. As classes mais frequentes foram população (69), numerador (57) e tempo (43). Em `agg_total_obitos` as três contagens corretas com `MORTE = TRUE` receberam alerta de numerador. O glossário também não detalhava todos os códigos de leito. Não há justificativa textual que permita atribuir causas aos alertas.
- A taxa de falsos positivos foi de 20/300 nas fáceis, 39/295 nas médias, 78/293 nas difíceis e 86/285 nas muito difíceis. Nesta última faixa, o verificador alertou em 5/15 erros e 30,2% dos acertos.
- A maior confiança entre os 230 alertas foi 0,60. O limiar 0,65 do experimento geográfico eliminaria todos eles, inclusive os sete úteis. É uma observação posterior, sem ajuste de limiar.

## Protocolo e custo

Em 20/12/2026 congelamos a configuração a partir de `c570f1b` depois da análise anterior dos erros. Em processo separado, o [coletor](decisions_luna.py) chamou [OpenAI Decisions](https://developers.openai.com/api/docs/guides/decisions) com `gpt-6-luna` no serviço padrão, uma escolha por SQL, oito workers e ordem embaralhada (semente 120065). O gerador e o verificador compartilham o identificador do modelo. O cegamento se aplica ao verificador. A equipe já conhecia as falhas. Este teste retrospectivo é distinto dos pares controlados e da intervenção do [protocolo 6.2](ETAPA_6_2.md).

Cada pedido continha a pergunta sintética, o SQL final, a rubrica fixa, o glossário comum da etapa 6.4.1 e os nomes das 22 tabelas e 127 colunas. Ficaram locais IDs, rodada, gabaritos, outras tentativas, notas, dados retornados e texto da resposta. Após fechar o arquivo de decisões e gravar seus hashes, o [resumo](resumo_decisions_luna.py) reconferiu a associação de cada pedido à origem e reproduziu as 1.200 notas com os resultados salvos e a referência congelada.

Qualquer classe de desvio acionou alerta, sem limiar. Houve 964 aceitações, 230 alertas, duas incertezas explícitas e quatro chamadas que excederam o limite de dois segundos, sem repetição. As seis incertezas permaneceram no denominador como ausência de alerta e ocorreram em turnos aprovados. A latência do verificador teve média de 286 ms, mediana de 261 ms e p95 de 368 ms.

As 1.196 respostas com telemetria registraram 1.760.357 tokens de entrada, incluindo 94.704 de leitura de cache e 883.508 de escrita curta. Pelas [tarifas da API](https://developers.openai.com/api/docs/pricing) de US$ 0,10, 0,01 e 0,125 por milhão, respectivamente para entrada comum, leitura e escrita, o subtotal estimado é US$ 0,1896 (US$ 0,159 por mil chamadas com medição). O custo das quatro chamadas expiradas é desconhecido. Não medimos benefício, custo ou latência de reparo.

## Como conferir

Para conferir as contagens sem credenciais nem arquivos privados, rode na raiz do projeto.

```bash
.venv/bin/python - <<'PY'
import csv
from collections import Counter
with open("eval/results/decisions_luna/turnos.csv") as f:
    rows = list(csv.DictReader(f))
for target in ("correct", "result_ok"):
    print(target, Counter((r[target], r["alert"]) for r in rows))
PY
```

Para reproduzir com o relatório privado original em `eval/results/terra_luna_400/rodada_flex/run/relatorio.jsonl`, use uma nova pasta. Apenas a segunda linha Python faz chamadas pagas. Para reanalisar a coleta existente basta a última linha com a pasta correspondente.

```bash
out="eval/results/decisions_luna/rodada_$(date +%Y%m%d_%H%M%S)"
.venv/bin/python -m eval.decisions_luna "$out"
.venv/bin/python -m eval.decisions_luna "$out" --executar
.venv/bin/python -m eval.resumo_decisions_luna "$out" --output "$out/resumo"
```
