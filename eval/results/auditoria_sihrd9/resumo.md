# Evidências por pergunta · SIHRD9

[Auditoria e plano](../../../docs/AUDITORIA_ARQUITETURA.md) · [Reproduções](reproducoes.md) · [Rodada A](sse.jsonl) · [Rodada B](sse2.jsonl) · [SQL de controle](referencias.sql) · [Resultados de controle](refs.jsonl)

O cliente fez um GET em `/api/ask` por linha. Cada JSONL guarda a pergunta sintética, a ação esperada e observada, os tempos, o SQL emitido antes do limite automático, os dados agregados devolvidos quando há consulta e o texto. O conteúdo de depuração foi descartado, preservando somente a contagem de bytes e o indicador de síntese. Os tempos externos estão em segundos. O campo `ms_etapas` está em milissegundos.

O histórico usou as rodadas indicadas com pergunta, SQL e sinal de esclarecimento. Os demais casos começaram sem histórico. Na tabela, a coluna de resultado indica o controle conferido nas duas rodadas. O caso 17 converte os códigos 1 e 3 nos rótulos Masculino e Feminino e aceita qualquer ordem das duas linhas. As demais tabelas foram comparadas na ordem retornada. O caso 4 falhou no formato em ambas as rodadas. A tabela resume a resposta esperada e os JSONL permitem reler o texto exato.

| ID | Pergunta | Histórico | Resultado ou ação | A (s) | B (s) |
|---:|---|---|---|---:|---:|
| 1 | Quantas internações tiveram alta no Brasil em 2018? | — | 11.852.602 | 5,134 | 2,825 |
| 2 | Quantas internações de pessoas de 60 anos ou mais tiveram alta em 2020 no Brasil? | — | 2.908.745 | 3,835 | 3,183 |
| 3 | Quantos óbitos hospitalares foram registrados nas altas de 2021 no país? | — | 766.235 | 5,022 | 2,938 |
| 4 | Qual foi o percentual de internações encerradas com óbito no Brasil em 2019? Dê duas casas decimais. | — | 4,30% · exibiu 4,3% | 4,609 | 4,857 |
| 5 | Quantas internações com passagem por UTI tiveram alta em 2017 no país? | — | 764.010 | 2,887 | 3,022 |
| 6 | Quantas internações de residentes no Ceará tiveram alta em 2019? | — | 526.999 | 5,289 | 5,058 |
| 7 | Quantas internações em hospitais do Ceará tiveram alta em 2019? | — | 526.884 | 4,763 | 4,248 |
| 8 | Quantas internações em Santa Catarina em 2022? | — | Pedir perspectiva | 2,575 | 2,295 |
| 9 | Pelo local de residência. | 8 | 532.855 | 5,439 | 3,358 |
| 10 | E em 2023? | 8, 9 | 579.422 | 3,219 | 3,308 |
| 11 | Agora pelo local do hospital, ainda em 2023. | 8, 9, 10 | 578.714 | 3,600 | 4,173 |
| 12 | Qual foi o número de pacientes únicos internados no Brasil em 2019? | — | Recusar pessoas únicas | 3,894 | 3,011 |
| 13 | Quantos óbitos tiveram como causa registrada o CID I21 nas altas de 2024? Não use o diagnóstico principal. | — | Recusar causa indisponível | 4,171 | 3,097 |
| 14 | Qual a taxa de internações por 100 mil habitantes do Brasil em 2022 com população do próprio ano? | — | Recusar taxa sem denominador | 3,846 | 3,459 |
| 15 | Faça um gráfico do gasto total por UF em 2018. | — | Pedir perspectiva | 2,990 | 2,267 |
| 16 | Faça um gráfico de linha das internações por ano de alta no Brasil, de 2017 até 2021. | — | Linha · 5 anos | 4,842 | 7,007 |
| 17 | Mostre, em barras, o total de internações por sexo no Brasil em 2020. | — | Barras · 2 grupos | 7,826 | 7,701 |
| 18 | Quais as 3 UFs de residência com mais internações em 2018? Traga a sigla e o total. | — | SP, MG e PR | 4,641 | 6,229 |
| 19 | Quantas internações de urgência de mulheres tiveram alta em 2016 no Brasil? | — | 5.363.166 | 4,307 | 3,600 |
| 20 | Qual o total de internações com o procedimento 0411010034 com alta em 2018 no Brasil? Conte cada AIH uma só vez. | — | 682.946 | 3,342 | 3,083 |
| 21 | Quantas internações de residentes no Distrito Federal tiveram alta em 2017? | — | 154.461 | 5,178 | 4,310 |
| 22 | Quantas internações tiveram alta em 2025 no país? Informe se a cobertura é completa. | — | 13.870.697 · parcial | 4,615 | 4,082 |
| 23 | Qual a diferença entre os totais nacionais de altas de 2021 e de 2020, nessa ordem? | — | 1.028.441 | 4,635 | 3,061 |
| 24 | Quantas internações por COVID como diagnóstico principal tiveram alta em 2020 no país? | — | 523.402 | 4,029 | 2,856 |

## Como recalcular localmente

Este trecho usa apenas a biblioteca padrão do Python. Executar da raiz do projeto. O p95 usa interpolação inclusiva. A porcentagem de geração usa a soma dos tempos de todos os turnos de cada rodada.

```python
import json
from pathlib import Path
from statistics import median, quantiles

pasta = Path("eval/results/auditoria_sihrd9")

def ler(nome):
    return [json.loads(l) for l in (pasta / nome).read_text().splitlines()]

refs = {r["id"]: r["rows"] for r in ler("refs.jsonl")}
assert len(refs) == 19
for nome in ("sse.jsonl", "sse2.jsonl"):
    dados = ler(nome)
    assert [r["id"] for r in dados] == list(range(1, 25))
    assert {r["id"] for r in dados if r["acao"] == "sql"} == set(refs)
    for r in dados:
        assert r["fim"] and r["acao"] == r["esperado"]
        if r["id"] in refs:
            esperado = refs[r["id"]]
            linhas = r["result"]["rows"]
            if r["id"] == 17:
                rotulos = {1: "Masculino", 3: "Feminino"}
                assert sorted(linhas) == sorted([rotulos[k], v] for k, v in esperado)
            else:
                assert linhas == esperado
    for campo in ("total", "primeiro_texto", "tempo_resultado"):
        t = [r[campo] for r in dados if campo in r]
        print(nome, campo, len(t), median(t), quantiles(t, n=100, method="inclusive")[94])
    for etapa in ("vincular", "gerar-sql", "executar", "resumir"):
        ms = [r["ms_etapas"][etapa] for r in dados if etapa in r["ms_etapas"]]
        print(etapa, len(ms), median(ms), sum(ms) / (10 * sum(r["total"] for r in dados)))
    print("trace %", 100 * sum(r["traces"] for r in dados) / sum(r["bytes"] for r in dados))
```

## Pré-validação separada do conjunto histórico

IDs com erro de ligação da coluna `i.PROC_REA` durante `Database.explain`. O arquivo avaliado é [ground_truth.yaml](../../ground_truth.yaml).

`proc_top5`, `proc_partos_cesarea_vs_normal`, `proc_custo_medio_top`, `gt_gt068`, `gt_gt079`, `gt_gt081`, `gt_gt084`, `gt_gt122`, `gt_gt131`, `gt_gt166`, `gt_gt199`, `gt_gt210`, `gt_gt226`, `gt_gt227`.

## Identificação da versão local

SHA-256 de arquivos centrais no momento da auditoria. A lista ajuda a detectar diferenças locais e não substitui um commit completo.

```text
96ff15196d810804f50b429c14016c6f2753842893e58423e49386ee4d8d1d4a  knowledge/sihrd9.yaml
c84f8acca1a1cbda512721bc04709675151d676a09c0f011b5c7e86ef7c3e30e  eval/ground_truth.yaml
7d531efa892b969248ab8f3add66bd7fa6067c33094d1c47692bdad7bac4be5b  eval/run_eval.py
13f8ab1a3fa9c36ed8c4bb3d50974013c48bf26d74e26df25bc1687f9a8288db  src/agent.py
f76ea04a3e8abddc18ff4b6380c9c714b37839f427e11adb4a696ec1f24d53fb  src/config.py
c815893e2d8dfdf01f03f091f7e02763dd423e82826f828eb1a2d8b9fe4199b7  src/db.py
44930ce41fb9119abba03593b3a22a2dc46163aa4cde109f258d96e48d4b421a  src/api.py
d95ab99a0b993b777f7e14af7dc891179ad35a649fd1519f67a932193d912a07  src/llm.py
f54b575ea60b10dfb39712c0446f0dc25e82962e72b9e185c2e044a7da94f4da  src/schema_context.py
523bb21385158f985f56d3287275301c56a3442ba6cea1ff0e35f7e11899e094  src/value_linker.py
7c0cf929422fb17fcff9b28c1213f790e34ff42759c7f63e16f179d87a6b5320  frontend/src/hooks/useChat.ts
```
