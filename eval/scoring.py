"""Contrato de avaliação do SIHRD9. Nenhuma função aqui chama o agente."""

from collections import Counter
from decimal import Decimal, ROUND_HALF_UP
import unicodedata


def normalize(text):
    return " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFKD", text.casefold())
            if not unicodedata.combining(c)
        ).split()
    )


def cell(value, places=None):
    # Não converter texto para número. CNES e procedimentos têm zeros significativos.
    # LIST e STRUCT do DuckDB também podem aparecer em colunas extras.
    if isinstance(value, (list, tuple)):
        return ("list", tuple(cell(v, places) for v in value))
    if isinstance(value, dict):
        return ("struct", frozenset((k, cell(v, places)) for k, v in value.items()))
    if isinstance(value, str):
        return ("text", normalize(value))
    if isinstance(value, bool):
        return ("bool", value)
    if isinstance(value, (int, float, Decimal)):
        number = Decimal(str(value))
        if not number.is_finite():
            raise ValueError("Número não finito")
        if places is not None:
            number = number.quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)
        return ("number", number)
    return (type(value).__name__, value)


def cells_equal(a, b, *, decimal_places=None):
    # A referência inteira exige igualdade exata, também em consultas com taxas.
    places = decimal_places if isinstance(a, (float, Decimal)) else None
    return cell(a, places) == cell(b, places)


def results_match(gold_rows, pred_rows, ordered, *, decimal_places=None):
    """Compara projeções completas, preservando associação e multiplicidade.

    Colunas extras são identificadas separadamente. As únicas permutações
    candidatas são as que já coincidem coluna a coluna.
    """
    if len(gold_rows) != len(pred_rows):
        return False, f"linhas {len(gold_rows)}≠{len(pred_rows)}"
    if not gold_rows:
        return False, "sem evidência"
    ng, np = len(gold_rows[0]), len(pred_rows[0])
    if (
        not ng
        or np < ng
        or any(len(r) != ng for r in gold_rows)
        or any(len(r) != np for r in pred_rows)
    ):
        return False, "colunas incompatíveis"

    def signature(rows):
        return rows if ordered else Counter(rows)

    gold, pred = list(zip(*gold_rows)), list(zip(*pred_rows))
    options = []
    target = []
    for col in gold:
        places = (
            decimal_places
            if any(isinstance(v, (float, Decimal)) for v in col)
            else None
        )
        expected = tuple(cell(v, places) for v in col)
        target.append(expected)
        wanted = signature(expected)
        matches = {}
        for j, candidate in enumerate(pred):
            values = tuple(cell(v, places) for v in candidate)
            if signature(values) == wanted:
                matches[j] = values
        if not matches:
            return False, "valores≠"
        options.append(matches)

    def align(i, used, columns):
        if i == ng:
            return signature(list(zip(*target))) == signature(list(zip(*columns)))
        return any(
            align(i + 1, used | {j}, columns + [values])
            for j, values in options[i].items()
            if j not in used
        )

    if not align(0, set(), []):
        return False, "associação≠"
    return True, "exato" if ng == np else "superset"


def expected_action(case):
    if case.get("clarify_geography"):
        return "esclarecer"
    return "sql" if case.get("answerable", True) else "recusar"


def score(case, rec, gold_rows=None, predicted=None):
    """Mesma função para uma execução nova e para a reavaliação offline."""
    action = expected_action(case)
    got = rec["action"]
    rec.update(
        expected_action=action,
        action_ok=action == got,
        sql_executed=predicted is not None,
        result_ok=None,
        correct=False,
    )
    if action == "sql":
        rec["result_ok"] = False
        rec["gold_n_rows"] = len(gold_rows)
    if got == "erro":
        rec["status"] = "EXCEÇÃO"
    elif got != action:
        rec["status"] = f"esperava {action}, recebeu {got}"
    elif action == "sql" and predicted is None:
        rec["status"] = "SQL FALHOU"
    elif action == "sql":
        rec["pred_n_rows"] = len(predicted)
        # Vocabulário fechado por caso, com igualdade integral da célula.
        compared = predicted
        if case.get("label_aliases"):
            aliases = {normalize(k): v for k, v in case["label_aliases"].items()}
            compared = [
                [aliases.get(normalize(v), v) if isinstance(v, str) else v for v in row]
                for row in predicted
            ]
        ok, mode = results_match(
            gold_rows,
            compared,
            case.get("ordered", False),
            decimal_places=case.get("decimal_places"),
        )
        rec.update(
            match_mode=mode,
            result_ok=ok,
            correct=ok,
            status="OK" if ok else "RESULTADO≠",
        )
        if not ok:
            rec["gold_sample"] = gold_rows[:3]
            rec["pred_sample"] = predicted[:3]
    else:
        rec.update(correct=True, status="OK")
    text = normalize(rec.get("answer") or "")
    missing = [
        alts
        for alts in case.get("answer_must_mention", [])
        if not any(normalize(alt) in text for alt in alts)
    ]
    rec["missing_caveats"] = missing
    if rec["correct"] and (missing or not text):
        rec.update(correct=False, status="SEM RESSALVA" if text else "SEM TEXTO")
    return rec


def validate_cases(cases):
    seen = set()
    for c in cases:
        key = c["id"]
        if not key or key in seen or not c["question"].strip() or not c["category"]:
            raise ValueError(f"ID duplicado ou caso incompleto: {key}")
        seen.add(key)
        if (expected_action(c) == "sql") != bool((c.get("gold_sql") or "").strip()):
            raise ValueError(f"Ação incompatível com SQL em {key}")
        if c.get("clarify_geography") and c.get("answerable") is False:
            raise ValueError(f"Recusa e esclarecimento simultâneos em {key}")
        if "decimal_places" in c and c["decimal_places"] not in range(0, 10):
            raise ValueError(f"Precisão inválida em {key}")
        aliases = c.get("label_aliases", {})
        if not isinstance(aliases, dict) or not all(
            isinstance(label, str)
            and label.strip()
            and ((isinstance(value, str) and value.strip()) or type(value) is int)
            for label, value in aliases.items()
        ):
            raise ValueError(f"Equivalências inválidas em {key}")
        for group in c.get("answer_must_mention", []):
            if (
                not isinstance(group, list)
                or not group
                or not all(isinstance(v, str) and v.strip() for v in group)
            ):
                raise ValueError(f"Ressalva inválida em {key}")


def references(db, cases):
    """Executa todas as referências antes de gastar com o modelo, sem LIMIT implícito."""
    validate_cases(cases)
    total = db.run("SELECT count(*) FROM internacao").rows[0][0]
    rows = {}
    for case in cases:
        if expected_action(case) != "sql":
            continue
        try:
            sql = case["gold_sql"]
            db.explain(sql)
            result = db.run(sql, add_limit=False)
            if not result.rows or not any(
                v is not None for r in result.rows for v in r
            ):
                raise ValueError("resultado vazio ou só com nulos")
            if case.get("count_total") and sum(r[1] for r in result.rows) != total:
                raise ValueError("grupos não recompõem a população")
            rows[case["id"]] = result.rows
        except Exception as exc:
            raise ValueError(f"Gabarito inválido em {case['id']}: {exc}") from exc
    return rows
