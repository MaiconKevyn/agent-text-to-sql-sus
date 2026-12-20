# O que o Decisions acrescentou depois das regras?

**Nos mesmos 1.200 turnos do Luna, as regras detectaram um erro e geraram três falsos positivos. Consultar o Decisions apenas nos 529 turnos sem cobertura manteve uma detecção e elevou os falsos positivos para 57.** Esta configuração não justifica acionar reparos no chat.

[Regras](regras_semanticas.py) · [Reprodução](regras_luna.py) · [Configuração e hashes](results/regras_luna/config.json) · [Turnos](results/regras_luna/turnos.csv) · [Métricas por rodada e dificuldade](results/regras_luna/metricas.csv) · [Decisions sozinho](DECISIONS_LUNA.md) · [Objetivos do agente](OBJETIVOS_CBMS.md)

## Resultado em 20/12/2026

A unidade é uma tentativa. São os mesmos 400 IDs da v3.2, três rodadas Flex, 940 combinações distintas de pergunta e SQL final. Positivo significa alerta. A referência principal é a nota do turno completo. Incerteza final mantém o fluxo original e conta como ausência de alerta.

| Política | Detecções / 27 | Falsos positivos / 1.173 | Erros sem alerta | Acertos sem alerta | Precisão | Sensibilidade | Taxa de falsos positivos |
|---|---:|---:|---:|---:|---:|---:|---:|
| Regras | 1 | 3 | 26 | 1.170 | 25,00% | 3,70% | 0,26% |
| Decisions em todos | 7 | 223 | 20 | 950 | 3,04% | 25,93% | 19,01% |
| Regras e Decisions se inconclusivo | 1 | 57 | 26 | 1.116 | 1,72% | 3,70% | 4,86% |

Quatro reprovações foram omissões de uma ressalva no texto, invisível ao verificador. Considerando só o resultado SQL, o fluxo condicional sinalizou 1/23 divergências e 57/1.177 aprovações. Os 23 incluem dois casos de rótulos divergentes. Não alteramos as referências. Uma comparação em um único banco não garante equivalência semântica.

| Rodada | Erros | Encaminhados | Detecções do fluxo | Falsos positivos do fluxo |
|---|---:|---:|---:|---:|
| 1 | 11 | 177 | 0 | 19 |
| 2 | 10 | 177 | 0 | 18 |
| 3 | 6 | 175 | 1 | 20 |

## O que aconteceu em cada etapa

| Saída das regras | Turnos | Reprovados | Aprovados | Efeito |
|---|---:|---:|---:|---|
| Alerta | 4 | 1 | 3 | Mantém o alerta local |
| Aceite após uma ou mais verificações | 667 | 17 | 650 | Nenhum vai ao modelo |
| Sem regra aplicável | 529 | 9 | 520 | Decisions sinaliza 0/9 e 54/520 |

- **Uma detecção comum.** Em `cid_diabetes_permanencia` R3, o limite textual inclusivo até E14 exclui as subcategorias E14x. Ambos sinalizaram população.
- **Três alertas locais indevidos.** Nas três rodadas de `s54_f04`, a pergunta pedia a unidade original da idade. O SQL usou corretamente `COD_IDADE`. A regra procurou idade ou nascimento. Mantivemos o resultado da primeira versão.
- **Seis detecções perdidas.** Em `s54_x15` R1 e R2, residência, atendimento e alta estavam presentes, mas o denominador incluía a própria UF. Também ficaram de fora `s54_d11` R2 (agrupamento por posições), `s54_x10` R2 (quintis calculados manualmente), `s54_x30` R2 (ambas as datas presentes, alinhamento indevido) e `s54_x35` R1 (sigla em lugar do código). O alerta anterior neste último caso era territorial, sem confirmação da causa.
- **Nove falhas encaminhadas, em seis perguntas.** `s54_x04` R1–3, `unans_leitos` R1–2, `gt_gt226` R2, `temp_ano_mais_obitos` R1, `gt_gt182` R1 e `gt_gt195` R3. O Decisions aceitou as nove. As duas incertezas explícitas e os dois timeouts do subconjunto ocorreram em turnos aprovados.

Comparado ao Decisions sozinho, o fluxo suprimiu 169 falsos positivos, introduziu três e perdeu seis detecções. Os 57 falsos positivos restantes atingiram 26 perguntas distintas. Comparado às regras, o efeito incremental foi de **zero detecções e 54 falsos positivos adicionais**. As nove falhas encaminhadas são poucas e correlacionadas. A ausência de detecções aqui não estima uma taxa universal.

## Limite do encaminhamento

A política do [protocolo 6.2](ETAPA_6_2.md) considera suficiente haver alguma regra aplicável sem violação. Confirmar a presença de uma data, por exemplo, não avalia o denominador. Mesmo um especialista perfeito nos encaminhados alcançaria no máximo 10/27 nesta configuração (um alerta correto local e nove falhas disponíveis). Restringindo a divergências de SQL, o teto seria 9/23. São limites aritméticos, sem simular reparos.

A próxima comparação deve distinguir cobertura de uma propriedade e cobertura da intenção completa. Uma regra que verifica o ano pode emitir “data compatível” e deixar a população de referência pendente. A intervenção precisa dizer qual propriedade está sendo questionada e em qual expressão, antes de tentar um reparo. Essa é uma proposta posterior à análise e exige avaliação separada.

## Método e limites de reprodução

Em `366a717`, o agente já validava permissões, indicadores, arredondamento e plano. Os SQLs finais já tinham passado por essas proteções. O protocolo definia a política adicional, mas ainda faltava a implementação. Criamos uma versão experimental local após conhecer os resultados anteriores. Por isso, a avaliação é de desenvolvimento. A regra de idade confunde unidade e valor, a de grupo CID não resolve posições em GROUP BY e a de projeção de ano cobre uma única seleção. Não ajustamos as regras após ver a matriz.

As regras leem só a pergunta e a árvore produzida por `json_serialize_sql` do DuckDB em memória. Verificam indícios de população, território, numerador, denominador, tempo, unidade, agrupamento e ranking nessa ordem. A primeira violação gera alerta. Se houve alguma verificação e nenhuma violação, a saída é aceite. Sem cobertura, a escolha anterior da [API Decisions](https://developers.openai.com/api/docs/guides/decisions) para aquela tentativa define o resultado. Todos os 529 encaminhamentos ocorreram por falta de cobertura. Nenhum teve erro de análise sintática.

Conferimos os hashes dos pedidos, mapa e decisões, reproduzimos as 1.200 notas originais e repetimos as regras com as mesmas classificações. O script classifica os 1.200 pedidos antes de ler o mapa ou as decisões. Os resultados usam as escolhas cegas já armazenadas, sem ajuste de confiança. Não houve nova inferência, geração de SQL, reparo, recusa ou alteração no agente. A frequência de consultas ao modelo seria 44,08%. O teste não mede uma implantação nem a comparação ponta a ponta entre B3, B4 e B7.

Na primeira execução local, média, mediana e p95 das regras foram 0,534, 0,362 e 1,343 ms. Nas 529 chamadas históricas selecionadas, foram 287, 262 e 371 ms. Das 527 com telemetria, a soma foi 748.142 tokens de entrada, 30.759 de leitura e 263.684 de escrita de cache, custo estimado de US$ 0,07864 (US$ 0,149 por mil chamadas medidas). Dois custos são desconhecidos. A ordem e o cache de uma nova execução seriam diferentes. O custo adicional de API desta reanálise foi zero.

### Conferência local

Os CSVs públicos bastam para conferir as três matrizes na raiz do projeto.

```bash
.venv/bin/python - <<'PY'
from collections import Counter
import csv
with open("eval/results/regras_luna/turnos.csv") as f:
    rows = list(csv.DictReader(f))
for arm in ("rules", "decisions", "hybrid"):
    print(arm, Counter((r["correct"], r[arm] not in ("correto", "incerto")) for r in rows))
PY
```

Para aplicar novamente as regras aos pedidos privados da coleta anterior sem sobrescrever a primeira medição, rode na raiz.

```bash
.venv/bin/python -m eval.regras_luna --output "eval/results/regras_luna/rodada_$(date +%Y%m%d_%H%M%S)"
```
