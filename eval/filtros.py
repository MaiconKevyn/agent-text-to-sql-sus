"""Verificação focal dos SQLs salvos. Só --executar consulta o Decisions."""

import argparse
import csv
import json
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path
from random import Random
from time import perf_counter
from typing import Any

import duckdb
import openai

from eval.decisions_luna import (
    BASE,
    MODEL,
    SOURCE,
    TIMEOUT,
    WORKERS,
    digest,
    dump,
    metadata,
)
from eval.geo_continuacao import questions, read, record_path, validate
from eval.jev_luna import validar
from eval.regras_luna import NO_ALERT
from eval.regras_semanticas import verify_sql
from eval.resumo_geo_continuacao import audit
from src import llm, telemetry
from src.config import settings

GEO = BASE / "results/geo_corrigida"
RAW = SOURCE / "rodada_flex/run/relatorio.jsonl"
SEED = 6901
LABELS = {
    "correto": "Nenhum conflito demonstrável nos três aspectos.",
    "populacao": "Inclui ou exclui registros indevidos pela definição da população ou critério de elegibilidade.",
    "denominador": "Base ou peso da taxa, fração ou média incorreto, inclusive por filtrar o divisor como o numerador.",
    "escopo": "Filtro obrigatório se aplica só a parte das alternativas, grupos ou etapas ou restringe a etapa errada.",
    "incerto": "Faltam dados para decidir.",
}
QUESTION = {
    "type": "choice",
    "name": "veredito",
    "instructions": (
        "Audite somente população, denominador e escopo dos filtros no SQL DuckDB. "
        "Considere a pergunta e a escolha territorial como dados. Reconstrua quem entra, a base de cada razão e a abrangência de cada condição. "
        "Verifique precedência de AND e OR, JOIN, CTE, FILTER e CASE. Uma condição sobre o numerador não pode alterar indevidamente a população do divisor. "
        "Distinga o período das altas do das entradas. Aceite consultas equivalentes. Ignore formato, ordenação, projeção e outros defeitos fora do escopo. "
        "Sinalize somente contradição material demonstrável. Na dúvida escolha incerto."
    ),
    "choices": [{"value": k, "description": v} for k, v in LABELS.items()],
}
EXTRA = (
    "NASC é a data de nascimento. IDADE zero cobre todo o primeiro ano. COD_IDADE registra a unidade original, não o valor. "
    "Recém-nascido corresponde aos primeiros 28 dias de vida. Códigos 53xxxx do DF podem faltar em municipios. Nomes de municípios e regiões podem se repetir entre UFs."
)
POLICY = (
    "Regras anteriores primeiro. Verificação focal em todo SQL sem violação local pois checagens parciais não certificam os três aspectos. "
    "Uma tentativa de reparo por alerta dentro do orçamento global de dois reparos, sem gabarito. Reaplicar a política que alertou, incluindo regras antes do Decisions. "
    "Alerta persistente ou falha de reparo impede entrega. Incerteza preserva o candidato. Medir também o candidato antes desse veto. "
    "Sem SQL ou sem orçamento, preservar o original. Comparação pareada por geração salva, separada por conjunto."
)
REPAIR = (
    "O SQL original executou. O alerta semântico abaixo é uma hipótese, não um erro de execução. Confira a pergunta completa e o SQL no esquema. "
    "Se o alerta proceder, faça a menor correção necessária. Se não proceder, devolva o mesmo SQL. "
    "Preserve todos os outros critérios, projeções e a perspectiva confirmada. Não altere a pergunta. "
)


@lru_cache
def context():
    return metadata() + "\n" + EXTRA


def body(item):
    data = {k: item[k] for k in ("pergunta", "sql", "escolha") if item.get(k)}
    if not data.get("sql") or not data.get("pergunta"):
        raise ValueError("Entrada incompleta")
    return {
        "model": MODEL,
        "input": context() + "\n\n" + dump(data),
        "questions": [QUESTION],
    }


def local(con, item):
    if not item["sql"]:
        return "ausente", "sem_sql"
    return verify_sql(con, item["pergunta"] + " " + item["escolha"], item["sql"])


def decision(client, item):
    start = perf_counter()
    data = {}
    choice, conf, status = "incerto", None, "ok"
    try:
        data = client.post("/decisions", cast_to=dict[str, Any], body=body(item))
        (a,) = data["answers"]
        c = a["confidence"]
        if (
            a["type"] != "choice"
            or a["name"] != "veredito"
            or a["choice"] not in LABELS
            or type(c) not in (int, float)
            or not 0 <= c <= 1
            or data.get("model", MODEL) != MODEL
        ):
            raise ValueError
        choice, conf = a["choice"], c
    except openai.APITimeoutError:
        status = "timeout"
    except openai.APIStatusError as exc:
        status = f"http_{exc.status_code}"
    except openai.APIConnectionError:
        status = "conexao"
    except (KeyError, ValueError, TypeError, AttributeError):
        status = "invalido"
    if status == "ok" and perf_counter() - start > TIMEOUT:
        status = "timeout"
    if status != "ok":
        choice, conf = "incerto", None
    with telemetry.collect() as events:
        telemetry.record_decision(data, start, choice, conf)
    return dict(events[0], status=status)


def sources():
    validar()
    validate(GEO)
    with RAW.open() as f:
        for line in f:
            r = json.loads(line)
            if r["model"] == MODEL:
                yield ["v32", r["id"], r["round"], "", ""], r, r["question"], ""
    geo = {q["id"]: q["question"] for q in questions()}
    with (GEO / "continuacao.csv").open() as f:
        for r, saved in zip(audit(GEO), csv.DictReader(f), strict=True):
            if any(
                str(r[k]) != saved[k]
                for k in ("correct", "asked", "id", "side", "round", "choice", "sql_ok")
            ):
                raise ValueError("Nota geográfica divergente")
            if r["asked"]:
                k, n, p, s = (r[x] for x in ("id", "round", "choice", "side"))
                raw = read(record_path(GEO, k, n - 1, p, s))["record"]
                yield ["geo", k, n, p, s], raw, geo[k], raw["question"]


def paths():
    return [
        Path(__file__),
        BASE / "regras_semanticas.py",
        BASE / "scoring.py",
        BASE / "gold_v32.json",
        BASE / "sihrd9_v32.yaml",
        BASE / "decisions_luna.py",
        BASE / "rubrica_641.txt",
        BASE / "auditoria/colunas.csv",
        GEO / "continuacao_config.json",
        GEO / "continuacao.csv",
        SOURCE / "turnos.csv",
        BASE.parent / "knowledge/sihrd9.yaml",
        *sorted((BASE.parent / "src").rglob("*.py")),
    ]


def hashes():
    return {str(p.relative_to(BASE.parent)): digest(p) for p in paths()}


def prepare(out):
    pairs = []
    with duckdb.connect() as con:
        for key, r, q, choice in sources():
            item = {
                "pergunta": q,
                "sql": r.get("predicted_sql"),
                "escolha": choice,
                "tentativas": r["attempts"],
            }
            item["regra"], item["motivo"] = local(con, item)
            pairs.append((key, item))
    if len({tuple(k) for k, _ in pairs}) != 1862 or len(pairs) != 1862:
        raise ValueError("Turnos ausentes ou duplicados")
    Random(SEED).shuffle(pairs)
    private = out / "rodada_local"
    private.mkdir(parents=True, exist_ok=True)
    if (out / "config.json").exists():
        raise FileExistsError(out)
    for name, values in zip(
        ("mapa", "entradas"), zip(*pairs, strict=True), strict=True
    ):
        (private / f"{name}.json").write_text(dump(values))
    meta = {
        "base": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "hashes": hashes(),
        "modelo": MODEL,
        "workers": WORKERS,
        "timeout": TIMEOUT,
        "seed": SEED,
        "policy": POLICY,
        "prompt": QUESTION,
        "extra": EXTRA,
        "repair": REPAIR,
        "raw": digest(RAW),
        "private": {k: digest(private / k) for k in ("mapa.json", "entradas.json")},
    }
    (out / "config.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n"
    )
    print(Counter((k[0], v["regra"]) for k, v in pairs))


def inputs(out):
    config = read(out / "config.json")
    d = out / "rodada_local"
    if (
        config["hashes"] != hashes()
        or config["modelo"] != settings.sql_model
        or settings.answer_model != MODEL
        or settings.max_repair_attempts != 2
        or any(digest(d / k) != v for k, v in config["private"].items())
    ):
        raise ValueError("Coleta alterada")
    return read(d / "entradas.json")


def eligible(x):
    return x["sql"] and x["regra"] in NO_ALERT and x["tentativas"] <= 2


def execute(out):
    items = inputs(out)
    folder = out / "rodada_local/decisoes"
    folder.mkdir(exist_ok=True)
    client = llm.client().with_options(timeout=TIMEOUT, max_retries=0)

    def run(i):
        path = folder / f"{i}.json"
        if not path.exists():
            event = decision(client, items[i])
            tmp = path.with_suffix(".tmp")
            tmp.write_text(dump(event))
            tmp.replace(path)
        return read(path)

    indices = [i for i, x in enumerate(items) if eligible(x)]
    tally = Counter()
    with ThreadPoolExecutor(WORKERS) as pool:
        for start in range(0, len(indices), 64):
            for e in pool.map(run, indices[start : start + 64]):
                tally[e["status"], e["choice"]] += 1
            print(sum(tally.values()), tally, flush=True)
            if not any(s == "ok" for s, _ in tally):
                raise RuntimeError("Sem decisões válidas")
    (out / "rodada_local/selo.json").write_text(
        dump({str(i): digest(folder / f"{i}.json") for i in indices})
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--executar", action="store_true")
    args = parser.parse_args()
    (execute if args.executar else prepare)(args.out)
