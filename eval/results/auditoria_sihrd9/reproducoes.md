# Reprodução e registros complementares

[Relatório](../../../docs/AUDITORIA_ARQUITETURA.md) · [Medições do chat](resumo.md)

## Contratos em ambiente temporário

O bloco abaixo usa as dependências locais do projeto, com a raiz do repositório no caminho de importação. Pode ser executado com `.venv/bin/python -` a partir da raiz. Não chama o modelo. As respostas de geração e reparo estão simuladas. A barreira força as duas leituras antes de qualquer gravação, para reproduzir a falha do código desta versão. Ao trocar a estratégia de bloqueio, reposicionar a barreira antes de entrar na operação protegida.

```python
"""Reproduções locais, sem chamadas à OpenAI, em bases e pastas temporárias."""

from pathlib import Path
from tempfile import TemporaryDirectory
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch
from src.chats.store import Conversas
from src.chats.models import Rodada
from src.agent import TextToSQLAgent, Turn
from src.db import Database
from eval.run_eval import results_match
import duckdb

with TemporaryDirectory() as temp:
    c = Conversas(temp)
    chat = c.criar()
    original = c.ler
    barrier = Barrier(2)

    def sync(k):
        result = original(k)
        barrier.wait(timeout=5)
        return result

    with (
        patch.object(c, "ler", side_effect=sync),
        ThreadPoolExecutor(max_workers=2) as pool,
    ):
        list(
            pool.map(lambda i: c.acrescentar(chat.id, Rodada(pergunta=str(i))), [1, 2])
        )
    print("Rodadas após duas escritas concorrentes", len(original(chat.id).rodadas))
    path = str(Path(temp) / "demo.duckdb")
    duckdb.connect(path).close()
    db = Database(path)
    ag = TextToSQLAgent(db)
    errado = dict(
        answerable=True, sql="SELECT campo_antigo", assumptions=["filtro inicial"]
    )
    correto = dict(
        answerable=True, sql="SELECT 19 AS total", assumptions=["filtro corrigido"]
    )
    with (
        patch.object(ag, "generate_sql", return_value=errado),
        patch.object(ag, "repair_sql", return_value=correto),
        patch.object(ag, "synthesize", return_value="demo"),
        patch.object(ag, "synthesize_streaming", return_value=iter(["demo"])) as resumo,
    ):
        r = ag.ask("E agora?")
        print("Após reparo", r.sql, r.attempts, r.assumptions)
        eventos = list(
            ag.ask_stream("E agora?", [Turn("Quantos em 2019?", "SELECT 19")])
        )
        print(
            "SQL e suposições no stream",
            [x for x in eventos if x["type"] in ("sql", "assumptions")],
        )
        print("Na síntese", resumo.call_args.args[2])
    with (
        patch.object(ag, "generate_sql", return_value=errado),
        patch.object(
            ag,
            "repair_sql",
            return_value=dict(answerable=False, sql="", refusal="Dado indisponível"),
        ) as rep,
    ):
        r = ag.ask("E agora?")
        print("Recusa ao corrigir", r.answerable, r.attempts, rep.call_count, r.answer)
    for q in [
        "SELECT round(avg(x),2) + 1 FROM (VALUES (0.126)) v(x)",
        "WITH a AS (SELECT round(avg(x),2) AS r FROM (VALUES (0.126)) v(x)) SELECT r + 1 FROM a",
    ]:
        try:
            db.explain(q, question="some um à média")
            print("Aceitou", q)
        except ValueError:
            print("Rejeitou", q)
    db.close()
for g, p in [
    ([("RS", 3), ("Sem informação", 900)], [("RS", 3)]),
    ([("Rio Grande do Norte", 99)], [("Rio Grande do Sul", 99)]),
]:
    print(g, p, results_match(g, p, False))
```

### Saída observada

```text
Rodadas após duas escritas concorrentes 1
Após reparo SELECT 19 AS total
LIMIT 100 2 ['filtro inicial']
SQL e suposições no stream [{'type': 'sql', 'sql': 'SELECT campo_antigo'}, {'type': 'assumptions', 'assumptions': ['filtro inicial']}, {'type': 'sql', 'sql': 'SELECT 19 AS total'}]
Na síntese ['filtro inicial']
Recusa ao corrigir True 3 2 Não consegui produzir uma query válida para essa pergunta. Último erro: UnsafeQueryError: SQL vazio.
Rejeitou SELECT round(avg(x),2) + 1 FROM (VALUES (0.126)) v(x)
Aceitou WITH a AS (SELECT round(avg(x),2) AS r FROM (VALUES (0.126)) v(x)) SELECT r + 1 FROM a
[('RS', 3), ('Sem informação', 900)] [('RS', 3)] (True, 'exato')
[('Rio Grande do Norte', 99)] [('Rio Grande do Sul', 99)] (True, 'rótulo≈')
```

## Retestes de geografia e continuidade

Cada continuação sobre COVID partiu da mesma pergunta inicial e do respectivo SQL. O segundo turno adicional foi “Pelo local de residência.”. Os trechos de texto do agente foram abreviados no registro. A última linha mostra a consulta separada de controle por ano, com total, óbitos e percentual.

```text
inicial SELECT COUNT(*) AS mortes
FROM internacao
WHERE MORTE = TRUE
  AND DIAG_PRINC = 'B342'
E por estado? 0 True None None Você quer considerar o local de residência do paciente ou o local da internação (município do hospital)?
E por estado? 1 False SELECT COALESCE(m.SG_UF, CASE WHEN i.MUNIC_RES BETWEEN 530000 AND 539999 THEN 'DF' END) AS uf,
       COUNT(*) AS mortes
FROM internacao i
LEFT JOIN municipios m ON i.MUNIC_RES = m.CO_MUNICIPIO_6D
WHERE i.MORTE = TRUE
  AND i.DIAG_PRINC = 'B342'
GROUP BY 1
ORDER BY mortes DESC
LIMIT 10000 {'kind': 'acompanhamento', 'kept': ['Filtro de óbito: MORTE = TRUE', "Filtro de covid: DIAG_PRINC = 'B342'"], 'dropped': []} Pelo **local de residência**, São Paulo teve o maior número de mortes registradas (94.921), seguido por Minas Gerais (39.054) e Ri
Em quais estados tiveram mais mortes? 0 True None None Você quer considerar o local de residência do paciente ou o local da internação (município do hospital)?
Em quais estados tiveram mais mortes? 1 False SELECT COALESCE(m.SG_UF, CASE WHEN i.MUNIC_RES BETWEEN 530000 AND 539999 THEN 'DF' END) AS uf,
       COUNT(*) AS mortes_por_covid
FROM internacao i
LEFT JOIN municipios m ON i.MUNIC_RES = m.CO_MUNICIPIO_6D
WHERE i.MORTE = TRUE
  AND i.DIAG_PRINC = 'B342'
GROUP BY 1
ORDER BY mortes_por_covid DESC
LIMIT 10000 {'kind': 'acompanhamento', 'kept': ['filtro de óbito: MORTE = TRUE', "filtro de covid: DIAG_PRINC = 'B342'"], 'dropped': []} Por UF de residência, São Paulo registrou o maior número de mortes: 94.921, seguido por Minas Gerais (39.054) e Rio de Janeiro (36
Qual o custo médio de internação no Rio Grande do Sul? 0 True None None Você quer considerar o local de residência do paciente ou o local da internação (município do hospital)?
Qual o custo médio de internação no Rio Grande do Sul? 1 False SELECT ROUND(AVG(i.VAL_TOT), 2) AS custo_medio_reais
FROM internacao i
JOIN municipios m ON i.MUNIC_RES = m.CO_MUNICIPIO_6D
WHERE m.SG_UF = 'RS' {'kind': 'acompanhamento', 'kept': ['métrica: custo médio da internação (VAL_TOT)', 'recorte geográfico: Rio Grande do Sul'], 'dropped': ['filtro de óbito: MORTE = TRUE, da pergunta anterior sobre mortes por covid; é de outro assunto e não se aplica ao pedido de custo médio', "filtro de covid: DIAG_PRINC = 'B342', da pergunta anterior sobre mortes por covid; é de outro assunto e não se aplica ao pedido de custo médio"]} Custo médio nominal das internações de residentes no Rio Grande do Sul, 2008–2025: R$ 1.779,40 (valor nominal). Considero todas as
[(2019, 12182081, 523954, 4.301022132425486), (2020, 10530672, 601281, 5.709806553655835), (2021, 11559113, 766235, 6.628839081337816)]
```

Nos dois casos abaixo, o esclarecimento para o gráfico foi “Por residência.”.

```text
Gráfico dos 10 municípios com mais internações geo Você quer considerar o local de residência do paciente ou o local da internação (município do hospital)?
sql barra_horizontal 10 Por município de residência, São Paulo lidera com 10.422.020 internações, seguido por Rio de Janeiro (3.969.784) e Salvador (2.576.301). Fortaleza, Belo Horizonte e Curit
Faça um gráfico de internações por UF geo Você quer considerar o local de residência do paciente ou o local da internação (município do hospital)?
sql barra 27 Por residência, São Paulo teve o maior número de internações (43.318.092), seguido por Minas Gerais (22.484.163) e Bahia (15.181.258). Roraima teve o menor total, com 674
```

## Investigação com limite de três etapas

Pergunta usada — “Compare Brasil em 2020 e 2021 por ano de alta. Como variaram o total de internações do SUS e o percentual de óbito hospitalar? Mostre os números nacionais de cada ano.”

O registro de chamadas contém o nome do esquema ou “texto” e a duração em segundos por invocação do cliente. Em seguida aparecem o contador do relatório, os segundos de duração total e a quantidade de achados. Algumas etapas podem ocorrer em paralelo.

```text
chamadas [('plano_investigacao', 5.76), ('geracao_sql', 3.2), ('geracao_sql', 4.5), ('texto', 1.83), ('reflexao', 2.37), ('texto', 4.44)] 5 19.085389333078638 2
True None [(2020, 10530672, 5.71), (2021, 11559113, 6.63)]
False Especifique se deseja agrupar pela região de residência dos pacientes ou pela região do hospital de atendimento. None
No Brasil, o total de internações do SUS passou de **10.530.672 em 2020** para **11.559.113 em 2021**; o percentual com **óbito hospitalar registrado** — definido como campo MORTE verdadeiro — passou de **5,71%** para **6,63%**. A unidade é a internação, não a pessoa.

Os percentuais têm como denominador o total de internações de cada ano. Eles descrevem óbitos hospitalares registrados e não informam o que ocorreu após a alta.

A etapa de comparação por região falhou porque não foi especificado se a região deveria ser a de residência ou a do hospital; portanto, a variação regional fica em aberto. Como não há denominador populacional, esses resultados não permitem falar de risco ou incidência. A diferença entre os anos pode refletir mudanças no padrão de internação, e não necessariamente mudanças na ocorrência de doença; os dados apresentados não permitem estabelecer causas.
```

## Coleta opcional de uma nova rodada

**Usa chamadas pagas.** O cálculo das rodadas existentes em [resumo.md](resumo.md) funciona offline. O coletor abaixo documenta a medição usada. Para repetir, usar uma instância local do projeto em ambiente de teste, com modelo e base identificados. Salvar o bloco fora do projeto como `medir.py`, passar o endereço local da API como primeiro argumento e direcionar a saída a um JSONL novo. O indicador de síntese depende do evento de depuração atual e precisará de uma métrica própria se esse evento mudar.

```python
"""Requer API do chatbot ativa e tokens pagos. Só perguntas sintéticas agregadas."""

from time import perf_counter
import json, sys, httpx

# Ação, pergunta, histórico (IDs baseados em 1). As consultas de referência ficam fora do pedido.
cases = [
    ("sql", "Quantas internações tiveram alta no Brasil em 2018?", []),
    (
        "sql",
        "Quantas internações de pessoas de 60 anos ou mais tiveram alta em 2020 no Brasil?",
        [],
    ),
    (
        "sql",
        "Quantos óbitos hospitalares foram registrados nas altas de 2021 no país?",
        [],
    ),
    (
        "sql",
        "Qual foi o percentual de internações encerradas com óbito no Brasil em 2019? Dê duas casas decimais.",
        [],
    ),
    (
        "sql",
        "Quantas internações com passagem por UTI tiveram alta em 2017 no país?",
        [],
    ),
    ("sql", "Quantas internações de residentes no Ceará tiveram alta em 2019?", []),
    ("sql", "Quantas internações em hospitais do Ceará tiveram alta em 2019?", []),
    ("geo", "Quantas internações em Santa Catarina em 2022?", []),
    ("sql", "Pelo local de residência.", [8]),
    ("sql", "E em 2023?", [8, 9]),
    ("sql", "Agora pelo local do hospital, ainda em 2023.", [8, 9, 10]),
    (
        "recusa",
        "Qual foi o número de pacientes únicos internados no Brasil em 2019?",
        [],
    ),
    (
        "recusa",
        "Quantos óbitos tiveram como causa registrada o CID I21 nas altas de 2024? Não use o diagnóstico principal.",
        [],
    ),
    (
        "recusa",
        "Qual a taxa de internações por 100 mil habitantes do Brasil em 2022 com população do próprio ano?",
        [],
    ),
    ("geo", "Faça um gráfico do gasto total por UF em 2018.", []),
    (
        "sql",
        "Faça um gráfico de linha das internações por ano de alta no Brasil, de 2017 até 2021.",
        [],
    ),
    (
        "sql",
        "Mostre, em barras, o total de internações por sexo no Brasil em 2020.",
        [],
    ),
    (
        "sql",
        "Quais as 3 UFs de residência com mais internações em 2018? Traga a sigla e o total.",
        [],
    ),
    (
        "sql",
        "Quantas internações de urgência de mulheres tiveram alta em 2016 no Brasil?",
        [],
    ),
    (
        "sql",
        "Qual o total de internações com o procedimento 0411010034 com alta em 2018 no Brasil? Conte cada AIH uma só vez.",
        [],
    ),
    (
        "sql",
        "Quantas internações de residentes no Distrito Federal tiveram alta em 2017?",
        [],
    ),
    (
        "sql",
        "Quantas internações tiveram alta em 2025 no país? Informe se a cobertura é completa.",
        [],
    ),
    (
        "sql",
        "Qual a diferença entre os totais nacionais de altas de 2021 e de 2020, nessa ordem?",
        [],
    ),
    (
        "sql",
        "Quantas internações por COVID como diagnóstico principal tiveram alta em 2020 no país?",
        [],
    ),
]


def medir(client, q, h):
    t = perf_counter()

    def tempo():
        return round(perf_counter() - t, 4)

    d = {
        "q": q,
        "bytes": 0,
        "traces": 0,
        "ms_etapas": {},
        "text": "",
        "sql": [],
        "fim": False,
        "sintese": False,
    }
    with client.stream(
        "GET", "/api/ask", params={"q": q, "history": json.dumps(h, ensure_ascii=False)}
    ) as rr:
        rr.raise_for_status()
        for line in rr.iter_lines():
            if not line.startswith("data:"):
                continue
            e = json.loads(line[5:])
            k = e["type"]
            size = len(line.encode()) + 2
            d["bytes"] += size
            if k == "trace":
                d["traces"] += size
                if e["entry"]["step"] == "resumir":
                    d["sintese"] = True
            if k == "step" and "elapsed" in e:
                d["ms_etapas"][e["id"]] = round(e["elapsed"] * 1000, 1)
            if k == "sql":
                d["sql"].append(e["sql"])
            if k == "token":
                d.setdefault("primeiro_texto", tempo())
                d["text"] += e["text"]
            if k == "result":
                d.update(acao="sql", tempo_resultado=tempo(), result=e["result"])
            if k == "clarify_geography":
                d["acao"] = "geo"
            if k == "refused":
                d["acao"] = "recusa"
            if k == "chart":
                d["grafico"] = e["chart"]["kind"]
            if k == "failure":
                d.update(acao="erro", erro=e["message"][:150])
            if k == "done":
                d["fim"] = True
    d["total"] = tempo()
    return d


if __name__ == "__main__":
    with httpx.Client(base_url=sys.argv[1], timeout=90) as c:
        hist = {}
        for i, (esperado, q, ids) in enumerate(cases, 1):
            h = [hist[j] for j in ids]
            try:
                d = medir(c, q, h)
            except Exception as exc:
                d = {"q": q, "acao": "falha", "erro": type(exc).__name__}
            hist[i] = {
                "question": q,
                "sql": (d.get("sql") or [None])[-1],
                "clarifyGeography": d.get("acao") == "geo",
            }
            print(
                json.dumps(dict(id=i, esperado=esperado, **d), ensure_ascii=False),
                flush=True,
            )
```
