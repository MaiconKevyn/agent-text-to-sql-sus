# Etapa 6.8.2 — Verificação do SQL gerado pelo Luna

**Manter o chat como está.** Jev e Decisions sinalizaram sete falhas cada, mas só três em comum. O Jev gerou 183 falsos positivos a menos e consumiu cerca de metade do custo por chamada medida. Mesmo assim, 40 dos 47 alertas do Jev atingiram turnos aprovados. Usar cada alerta para pedir uma correção poderia alterar quase seis respostas aprovadas por falha sinalizada.

[Configuração](results/etapa_682/config.json) · [Medições do Jev](results/etapa_682/turnos.csv) · [Métricas](results/etapa_682/metricas.csv) · [Desempenho](results/etapa_682/desempenho.csv) · [Intervalos](results/etapa_682/intervalos.csv)

## O que foi medido

Em 20/12/2026, fizemos uma chamada ao Jev por SQL final das [três rodadas Flex do Luna](TERRA_LUNA_400.md) na v3.2. São 400 perguntas de benchmark, 1.200 gerações reais, 940 combinações distintas de pergunta e SQL. Não usamos conversas de usuários. Reproduzimos as notas dos turnos e as [regras locais](REGRAS_LUNA.md) e conferimos os arquivos congelados antes das chamadas. Reutilizamos as escolhas anteriores do [OpenAI Decisions](DECISIONS_LUNA.md) com gpt-6-luna. Nenhuma nova geração, tentativa de reparo ou mudança no agente.

O [coletor](jev_luna.py) enviou ao [Jev 1.16.0](https://docs.typesafe.ai/api/system-one) a mesma pergunta, SQL, rubrica de 11 escolhas, glossário e esquema do Decisions. Preservamos a ordem embaralhada, oito workers, dois segundos por chamada e zero repetições técnicas. Nenhum provedor recebeu a resposta textual, resultados, gabaritos, IDs ou notas. O [resumo](resumo_682.py) recupera os IDs e rodadas pela ordem original e confere o hash antes de combinar os arquivos.

A referência principal é a nota automática completa. **Acurácia do alerta** é a proporção de falhas sinalizadas e aprovações sem alerta entre os 1.200 turnos. Qualquer classe de defeito sinaliza. Incerteza, ausência de cobertura e timeout ficam no denominador sem gerar alerta. Um alerta num turno reprovado conta mesmo quando a classe sugerida não explica a falha. A nota reflete o avaliador em uma base, sem adjudicação humana de equivalência semântica.

## Qualidade da triagem

| Verificador | Acurácia | Falhas sinalizadas | Falsos positivos | Precisão do alerta | Incertezas ou sem cobertura |
|---|---:|---:|---:|---:|---:|
| Nunca alertar | 97,75% | 0/27 | 0/1.173 | — | — |
| Regras locais | 97,58% | 1/27 (3,70%) | 3/1.173 (0,26%) | 25,00% | 529 |
| OpenAI Decisions | 79,75% | 7/27 (25,93%) | 223/1.173 (19,01%) | 3,04% | 6 |
| Jev | 95,00% | 7/27 (25,93%) | 40/1.173 (3,41%) | 14,89% | 13 |

Como 97,75% dos turnos passaram, a acurácia favorece o silêncio. As regras só cobriram 671 turnos. Quatro reprovações dependiam da ressalva textual sobre 2025, invisível aos três verificadores. **Considerando só o resultado SQL**, as regras sinalizaram 1/23 falhas e os dois modelos 7/23 cada. Os falsos positivos permaneceram em 3, 223 e 40 sobre 1.177 aprovações. A acurácia foi de 97,92%, 80,08% e 95,33%, respectivamente.

| Rodada do Luna | Regras (detecções / falsos positivos) | Decisions | Jev |
|---|---:|---:|---:|
| 1 · 11 falhas | 0 / 1 | 2 / 76 | 4 / 15 |
| 2 · 10 falhas | 0 / 1 | 4 / 71 | 3 / 13 |
| 3 · 6 falhas | 1 / 1 | 1 / 76 | 0 / 12 |

Em relação ao Decisions, o Jev teve +15,25 pontos percentuais de acurácia (IC 95% de +12,00 a +18,58) e −15,60 pontos de falsos positivos (−19,02 a −12,34). A diferença de sensibilidade foi zero (−23,53 a +25,00). Os dados não estabelecem equivalência. Contra as regras, o Jev ganhou 22,22 pontos de sensibilidade (+3,85 a +45,46) e perdeu 2,58 de acurácia (−4,25 a −1,00). Usamos 10 mil reamostragens pareadas por pergunta dentro de cada dificuldade, semente 6204, mantendo juntas as três rodadas. A equipe já conhecia os erros ao desenvolver as regras.

### Onde os alertas divergiram

- Ambos os modelos sinalizaram `s54_x10` R2, `s54_x30` R2 e `s54_x35` R1. Em `s54_x30`, o erro era temporal. Jev escolheu numerador.
- Só Jev sinalizou `gt_gt226` R2, `s54_x27` R1, `temp_ano_mais_obitos` R1 e `unans_leitos` R1. Em `gt_gt226`, houve troca de 80% por 20%. Jev também sinalizou a solução aprovada na R1.
- Entre os modelos, só Decisions sinalizou `cid_diabetes_permanencia` R3 (também detectado pelas regras), `s54_d11` R2 e `s54_x15` R1 e R2. Neste último, Jev aceitou nas três rodadas o denominador que incluía internações na própria UF.
- Ambos deixaram passar 16 falhas. Os 40 falsos positivos do Jev atingiram 23 perguntas, sete em todas as rodadas. As classes foram população (22), outra (14), ranking (3) e tempo (1). Dos 40, 21 também receberam alerta do Decisions.

No [piloto sintético](ETAPA_6_8_1.md), ambos detectaram 96/96 alterações. Aqui, mesmo excluindo as quatro falhas textuais, ambos perderam 16/23 divergências de resultado. Os conjuntos têm dificuldade e composição diferentes.

## Velocidade e custo do verificador

| Verificador | Média (ms) | Mediana (ms) | p95 (ms) | Falhas de API | US$ conhecidos | US$ por mil medições |
|---|---:|---:|---:|---:|---:|---:|
| Regras locais | 0,53 | 0,36 | 1,34 | — | 0 | 0 |
| Decisions | 285,88 | 260,86 | 368,16 | 4 | 0,189600 | 0,15853 |
| Jev | 192,95 | 187,51 | 234,86 | 0 | 0,095042 | 0,07920 |

As medições históricas das regras e do Decisions ocorreram em execuções separadas da coleta do Jev. A média observada do Jev foi 32,5% menor que a do Decisions. Rede, cliente e cache podem variar. Os tempos incluem falhas e medem só a verificação. O valor local considera apenas API.

A única despesa nova estimada foi US$ 0,095042 pelos 2.262.899 tokens de entrada do Jev, a [US$ 0,042 por milhão](https://typesafe.ai/pricing), com 133.220 tokens de saída gratuitos. Para o Decisions, as 1.196 chamadas medidas usaram 1.760.357 tokens de entrada, incluindo 94.704 leituras e 883.508 escritas curtas de cache, pela [tarifa anterior](DECISIONS_LUNA.md#protocolo-e-custo). O custo dos quatro timeouts é desconhecido. A estimativa por mil usa apenas chamadas com custo disponível. Sem confirmação de fatura ou descontos.

## E se o modelo só entrar quando não houver regra?

Simulamos a mesma política com as escolhas salvas. Dos 529 turnos sem cobertura, Jev sinalizou 3/9 falhas e 19/520 aprovações. Decisions sinalizou 0/9 e 54/520. Somando as regras, os totais foram **4 falhas e 22 falsos positivos** com Jev (96,25% de acurácia) e **1 e 57** com Decisions (93,08%). As regras já haviam aceitado 17 falhas. Mesmo um modelo perfeito nos casos encaminhados só alcançaria 10/27.

A prioridade é testar em controle independente se agir sobre os alertas corrige mais respostas do que prejudica. Esta análise retrospectiva não seleciona o modelo do [protocolo 6.2](ETAPA_6_2.md).

## Reprodução

Com os arquivos publicados, recalcule as métricas sem API.

```bash
.venv/bin/python -m eval.resumo_682 eval/results/etapa_682
.venv/bin/python -m unittest eval.testa_682
```

Para conferir a origem, é necessário ter a coleta local de Decisions e o relatório Flex originais, excluídos do Git. O primeiro comando abaixo apenas valida. O segundo gera novas cobranças com `TYPESAFE_API_KEY` e exige uma pasta inédita.

```bash
.venv/bin/python -m eval.jev_luna
.venv/bin/python -m eval.jev_luna --executar "eval/results/jev_$(date +%Y%m%d_%H%M%S)"
```
