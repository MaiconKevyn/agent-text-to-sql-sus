"""Triagem da etapa 2.3. Executar antes da confirmação completa, com chamadas pagas."""

from concurrent.futures import ThreadPoolExecutor
import json
from random import Random
import sys

import yaml

from eval.paired import REFERENCE, baseline, order
from eval.run_eval import encode, evaluate, sha
from eval.scoring import normalize, validate_cases
from eval.summarize_pairs import measure, read, save, summarize, verify
from src.config import ROOT, settings
from src.db import Database

RESULTS = ROOT / "eval/results"
OUT = RESULTS / "etapa_23"
OLD = RESULTS / "etapa_22/snapshot_21"
NEW = OUT / "snapshot_22"
FACTORS = (
    "regras",
    "sintese",
    "contexto",
    "instrucao_sql",
    "contrato",
    "declaracao",
    "formatador",
)
IDS = """agg_total_internacoes agg_valor_total temp_ano_completo_menor_volume
demo_por_sexo demo_faixa_etaria demo_idade_media_por_sexo proc_partos_cesarea_vs_normal
geo_top10_municipios dq_diarias_uti dq_gestacao_risco unans_populacao unans_leitos
unans_nome_hospital trap_municipios_validos multi_mortalidade_faixa_sexo
gt_gt028 gt_gt039 gt_gt043 gt_gt044 gt_gt050 gt_gt072 gt_gt114 gt_gt124 gt_gt153
gt_gt161 gt_gt187 gt_gt200 gt_gt213 gt_gt220 gt_gt230 gt_gt231 gt_gt234""".split()

LIST_DESCRIPTION = (
    "Para um número ou até cinco categorias textuais com uma medida numérica, "
    "declare a coluna da medida, unidade e rótulo curto com recortes, período e "
    "perspectiva geográfica. Nunca antecipe valores. Ressalvas em assumptions. "
    "Use null para gráficos, explicações, análises ou pedidos compostos."
)


def variant(name, agent, newer):
    # Cada variante carrega seu próprio pacote. O agente A nunca é modificado.
    mod = sys.modules[type(agent).__module__]
    new = sys.modules[type(newer).__module__]
    if name == "regras":
        context = sys.modules[mod.__package__ + ".schema_context"]
        dictionary = yaml.safe_load(settings.schema_file.read_text())
        context.load_schema = lambda: dictionary
        context.build_schema_prompt.cache_clear()
        return type(agent)(agent.db)
    if name == "contexto":
        # Só muda a renderização. Mesmas regras e exemplos da 2.1.
        render = sys.modules[new.__package__ + ".schema_context"]
        render.load_schema = sys.modules[
            mod.__package__ + ".schema_context"
        ].load_schema
        render.build_schema_prompt.cache_clear()
        agent._system = mod.SQL_SYSTEM_PROMPT.format(
            schema=render.build_schema_prompt(), capabilities=mod.capability_notes()
        )
    elif name == "instrucao_sql":
        # Trocar apenas a instrução geral. Preservar gráfico, esquema e dicionário.
        agent._system = (
            new.SQL_SYSTEM_PROMPT.split("Para uma medida isolada")[0]
            + "## GRÁFICO"
            + agent._system.split("## GRÁFICO", 1)[1]
        )
    elif name == "contrato":
        mod.SQL_SCHEMA["properties"]["chart"] = new.SQL_SCHEMA["properties"]["chart"]
        agent._system = agent._system.replace(
            "Use `nenhum` quando:", "Use null quando:"
        )
    elif name == "sintese":
        mod.ANSWER_SYSTEM_PROMPT = new.ANSWER_SYSTEM_PROMPT
    elif name in ("declaracao", "formatador"):
        mod.SQL_SCHEMA["properties"]["escalar"]["description"] = LIST_DESCRIPTION
        if name == "formatador":
            mod._resposta_escalar = new._resposta_escalar
    else:
        raise ValueError(name)
    return agent


def summarize_trials():
    gold = read(REFERENCE)["gold_rows"]
    cases = {
        c["id"]: c
        for c in yaml.safe_load(settings.ground_truth_file.read_text())["cases"]
    }
    rows, totals = [], []
    for name in FACTORS:
        pairs = [read(OUT / "isolados" / name / (key + ".json")) for key in IDS]
        if sum(p["order"] == "AB" for p in pairs) != len(IDS) // 2:
            raise ValueError("Pares desequilibrados")
        for side in "AB":
            group = []
            for key, pair in zip(IDS, pairs):
                record = pair[side]
                verify(cases[key], record, gold, {}, {})
                stages = record["stages"]
                direct = record["sql_executed"] and not any(
                    e["stage"] == "sintese" for e in stages
                )
                group.append(
                    dict(
                        factor=name,
                        side=side,
                        id=key,
                        order=pair["order"],
                        correct=int(record["correct"]),
                        action_ok=int(record["action_ok"]),
                        direct=int(direct),
                        lists=int(direct and len(record["pred_columns"]) == 2),
                        elapsed_s=record["elapsed_s"],
                        **measure(stages),
                    )
                )
            rows.extend(group)
            counts = {
                k: sum(r[k] for r in group)
                for k in ("correct", "action_ok", "direct", "lists")
            }
            totals.append(dict(factor=name, side=side, **counts, **summarize(group)))
    save(OUT / "variaveis.csv", totals)
    save(OUT / "triagem.csv", rows)


def main():
    base = read(REFERENCE)
    prior = read(RESULTS / "etapa_21/config.json")
    other = read(RESULTS / "etapa_22/config.json")
    for key in ("eval/ground_truth.yaml", "eval/scoring.py"):
        if not sha(ROOT / key) == prior["hashes"][key] == base["hashes"][key]:
            raise ValueError(key)
    cases = yaml.safe_load(settings.ground_truth_file.read_text())["cases"]
    validate_cases(cases)
    selected = [c for c in cases if c["id"] in IDS]
    if len(selected) != 32 or len(set(IDS)) != 32:
        raise ValueError("Amostra divergente")
    examples = {
        normalize(e["question"])
        for e in yaml.safe_load(settings.schema_file.read_text())["examples"]
    }
    if any(normalize(c["question"]) in examples for c in selected):
        raise ValueError("Exemplo literal")
    Random(23).shuffle(selected)
    db = Database()
    try:
        if (
            list(
                map(
                    str,
                    db.run(
                        "SELECT count(*),min(dt_saida),max(dt_saida) FROM internacao"
                    ).rows[0],
                )
            )
            != prior["base"]
        ):
            raise ValueError("Base divergente")
        ref = baseline(OLD, prior, db)
        newer = baseline(NEW, other, db, namespace="candidate22")
        agents = {
            k: variant(k, baseline(OLD, prior, db, namespace="trial_" + k), newer)
            for k in FACTORS
        }
        with ThreadPoolExecutor(8) as pool:
            for n, name in enumerate(FACTORS):
                folder = OUT / "isolados" / name
                folder.mkdir(exist_ok=True, parents=True)
                # Mesmo contrato para observar o efeito exclusivo da formatação.
                left = agents["declaracao"] if name == "formatador" else ref
                versions = {"A": left, "B": agents[name]}

                def pair(item):
                    i, case = item
                    key = case["id"]
                    path = folder / (key + ".json")
                    if path.exists():
                        return read(path)
                    record = dict(id=key, order=order(i, n))
                    for side in record["order"]:
                        record[side] = evaluate(
                            versions[side], case, base["gold_rows"].get(key), examples
                        )
                    tmp = path.with_suffix(".tmp")
                    tmp.write_text(
                        json.dumps(record, default=encode, ensure_ascii=False)
                    )
                    tmp.replace(path)
                    return record

                records = list(pool.map(pair, enumerate(selected)))
                print(
                    name,
                    *(sum(r[s]["correct"] for r in records) for s in "AB"),
                    flush=True,
                )
    finally:
        db.close()
    summarize_trials()


if __name__ == "__main__":
    main()
