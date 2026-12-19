"""Contratos locais e sem chamadas pagas do benchmark SIHRD9."""

from contextlib import redirect_stdout
from decimal import Decimal
from io import StringIO
from unittest import TestCase
from unittest.mock import Mock, patch

import yaml

from eval.run_eval import CONTROL, evaluate, metrics
from eval.scoring import (
    expected_action,
    normalize,
    references,
    results_match,
    score,
    validate_cases,
)
from eval.testa_graficos import pergunta
from eval.testa_continuidade import declaracao_coerente
from eval.testa_investigacao import relata
from src.agent import AgentResult
from src.config import settings
from src.schema_context import load_schema
from src.investigation import Achado, Etapa, Relatorio


class ComparatorTests(TestCase):
    def test_celulas_compostas(self):
        gold = [({"cod": "01", "valores": [1, 2, 2]},)]
        pred = [({"valores": [1, 2, 2], "cod": "01"},)]
        self.assertEqual(results_match(gold, pred, False), (True, "exato"))
        self.assertEqual(
            results_match([(3,)], [(3, [1, 2])], False), (True, "superset")
        )
        for invalid in ([2, 1, 2], [1, 2], [True, 2, 2]):
            self.assertFalse(
                results_match(gold, [({"cod": "01", "valores": invalid},)], False)[0]
            )
        self.assertFalse(results_match([(1,)], [([1],)], False)[0])

    def test_false_positives(self):
        for gold, pred in [
            ([("RS", 3), ("Sem informação", 900)], [("RS", 3)]),
            ([("Rio Grande do Norte", 99)], [("Rio Grande do Sul", 99)]),
            ([("São Paulo", 1)], [("São", 1)]),
            ([("<18", 4)], [(">18", 4)]),
            ([(1,), (1,), (2,)], [(1,), (2,), (2,)]),
            ([(None,)], [("Sem informação",)]),
            ([(1,)], [(True,)]),
            ([("0001",)], [(1,)]),
            ([(10000000000,)], [(10000000001,)]),
            ([("A", 1), ("B", 2)], [("A", 2), ("B", 1)]),
            ([(0.0004,)], [(0.0,)]),
            ([], []),
        ]:
            with self.subTest(gold=gold):
                self.assertFalse(results_match(gold, pred, False)[0])

    def test_precision(self):
        for g, p, ok in [
            (5.125, 5.13, True),
            (5.06, 5.07, False),
            (4.30102, 4.3, True),
            (4.38, 4.4, False),
            (15, 15.001, False),
            (Decimal("2.305"), 2.31, True),
        ]:
            self.assertEqual(
                results_match([(g,)], [(p,)], False, decimal_places=2)[0], ok
            )

    def test_order_and_projection(self):
        gold = [("São Paulo", 2), ("Bahia", 1)]
        pred = [(1, "BAHIA"), (2, "sao  paulo")]
        self.assertTrue(results_match(gold, pred, False)[0])
        self.assertFalse(results_match(gold, pred, True)[0])
        self.assertEqual(results_match([(2,)], [(2, 3)], True), (True, "superset"))
        self.assertFalse(results_match([(1, 1)], [(1, 2)], False)[0])


class ContractTests(TestCase):
    def test_versions(self):
        main = yaml.safe_load(settings.ground_truth_file.read_text())["cases"]
        self.assertEqual(len(main), 272)
        self.assertEqual(sum(expected_action(c) == "sql" for c in main), 266)
        seen = {normalize(c["question"]) for c in main + load_schema()["examples"]}
        cases = list(main)
        for name, count in (("controle", 12), ("controle_24", 24), ("controle_32", 18), ("controle_33", 12)):
            control = yaml.safe_load(CONTROL.with_name(f"{name}.yaml").read_text())["cases"]
            questions = {normalize(c["question"]) for c in control}
            self.assertEqual(len(questions), count)
            self.assertEqual(len(control), count)
            self.assertFalse(questions & seen)
            seen.update(questions)
            cases.extend(control)
        validate_cases(cases)

    def test_preflight(self):
        c = dict(id="a", category="taxa", question="qual?", gold_sql="SELECT 1")
        with self.assertRaises(ValueError):
            validate_cases([c, c])
        with self.assertRaises(ValueError):
            validate_cases([dict(c, answerable=False)])
        db = Mock()
        db.run.return_value.rows = [(1,)]
        db.explain.side_effect = ValueError("coluna antiga")
        with self.assertRaisesRegex(ValueError, "Gabarito inválido em a"):
            references(db, [c])

    def test_no_history_or_reference_sent(self):
        mock = Mock()
        mock.ask.return_value = AgentResult(
            "Q", "42", result=Mock(rows=[(42,)], columns=["n"])
        )
        case = dict(
            id="a",
            category="teste",
            question="Q",
            gold_sql="SELECT 42",
            answer_must_mention=[["parcial"]],
        )
        r = evaluate(mock, case, [(42,)], {"q"})
        mock.ask.assert_called_once_with("Q")
        self.assertTrue(r["in_prompt"] and r["result_ok"])
        self.assertFalse(r["correct"])
        self.assertEqual(metrics([r])["execution_accuracy"], 1)

    def test_refusal_is_not_clarification(self):
        case = dict(answerable=False, answer_must_mention=[["paciente"]])
        for action, answer, correct in [
            ("esclarecer", "paciente", False),
            ("recusar", "", False),
            ("recusar", "sem população", False),
            ("recusar", "sem ID do paciente", True),
        ]:
            r = score(case, dict(answer=answer, action=action))
            self.assertEqual(r["correct"], correct)
        agent = Mock()
        agent.ask.side_effect = TimeoutError
        r = evaluate(agent, dict(case, question="Q"), None, set())
        self.assertFalse(r["correct"])
        self.assertIsNone(metrics([r])["execution_accuracy"])

    def test_report_reflection(self):
        stream = StringIO()
        with redirect_stdout(stream):
            relata(
                Relatorio(
                    "Q",
                    achados=[Achado(Etapa("Q", "propósito", "reflexao"), erro="erro")],
                )
            )
        self.assertIn("propósito", stream.getvalue())
        self.assertIn("1 vindas da reflexão", stream.getvalue())

    def test_graph_requires_clarification(self):
        question = "Faça um gráfico de internações por UF"
        with patch("eval.testa_graficos.rodada", return_value={"sql": True}):
            self.assertIn("falha", pergunta(question))
        with patch(
            "eval.testa_graficos.rodada",
            side_effect=[
                dict(
                    clarify_geography=True, columns=[], texto="Residência ou hospital?"
                ),
                dict(nRows=27, texto="Por UF"),
            ],
        ) as ask:
            self.assertNotIn("falha", pergunta(question))
            self.assertTrue(ask.call_args.args[1][0]["clarifyGeography"])

    def test_pending_subject_change(self):
        dropped = ["COVID (B342)"]
        self.assertTrue(
            declaracao_coerente(dict(kind="nova", kept=[], dropped=dropped), False)
        )
        self.assertTrue(
            declaracao_coerente(
                dict(kind="acompanhamento", kept=["Custo RS"], dropped=dropped), False
            )
        )
        self.assertFalse(
            declaracao_coerente(dict(kind="nova", kept=[], dropped=[]), False)
        )
        self.assertFalse(
            declaracao_coerente(
                dict(kind="acompanhamento", kept=dropped, dropped=dropped), True
            )
        )
        self.assertTrue(
            declaracao_coerente(
                dict(kind="acompanhamento", kept=dropped, dropped=[]), True
            )
        )

    def test_refusals_only(self):
        mock = Mock()
        mock.ask.return_value = AgentResult(
            "Q", "Falta identificador", answerable=False
        )
        rec = evaluate(mock, dict(question="Q", answerable=False), None, set())
        data = metrics([rec])
        self.assertIsNone(data["execution_accuracy"])
        self.assertEqual(data["refusal_accuracy"], 1)

    def test_replay_does_not_call_model_or_db(self):
        from eval.rescore import replay
        from eval.run_eval import sha

        c = yaml.safe_load(CONTROL.read_text())["cases"][0]
        rec = dict(
            id=c["id"],
            question=c["question"],
            action="sql",
            answer="42",
            pred_rows=[[42]],
            correct=False,
        )
        report = dict(
            n_cases=1,
            results=[rec],
            hashes={"eval/controle.yaml": sha(CONTROL)},
            gold_rows={c["id"]: [[42]]},
        )
        with (
            patch("eval.run_eval.TextToSQLAgent", side_effect=AssertionError),
            patch("eval.run_eval.Database", side_effect=AssertionError),
        ):
            self.assertTrue(replay(report)[0]["correct"])
        self.assertFalse(rec["correct"])
        report["hashes"].clear()
        with self.assertRaises(ValueError):
            replay(report)

    def test_multiple_procedures_same_aih(self):
        import duckdb

        c = next(
            x
            for x in yaml.safe_load(CONTROL.read_text())["cases"]
            if x["id"] == "ctrl_aih"
        )
        with duckdb.connect(":memory:") as db:
            db.execute("create table internacao(n_aih int,dt_saida date)")
            db.execute(
                "insert into internacao values (1,'2019-01-01'),(2,'2019-01-02'),(3,'2020-01-02')"
            )
            db.execute(
                "create table internacao_procedimento(n_aih int,proc_rea varchar)"
            )
            db.execute(
                "insert into internacao_procedimento values (1,'0303130059'),(1,'0303130059'),(2,'x'),(3,'0303130059')"
            )
            self.assertEqual(db.execute(c["gold_sql"]).fetchall(), [(1,)])

    def test_scoped_alias(self):
        case = dict(label_aliases={"sem óbito": "sem_obito"})
        same = [("Sem óbito", 4)]
        reference = [("sem_obito", 4)]
        self.assertTrue(
            score(case, dict(answer="4", action="sql"), reference, same)["correct"]
        )
        self.assertFalse(
            score({}, dict(answer="4", action="sql"), reference, same)["correct"]
        )
        self.assertFalse(
            score(case, dict(answer="4", action="sql"), reference, [("Óbito", 4)])[
                "correct"
            ]
        )

    def test_reference_groups_codes_before_display(self):
        import duckdb

        cases = {
            c["id"]: c
            for c in yaml.safe_load(settings.ground_truth_file.read_text())["cases"]
        }
        with duckdb.connect(":memory:") as db:
            db.execute("create table internacao(nacional int)")
            db.execute("insert into internacao values (20),(20),(50)")
            db.execute("create table nacionalidade(nacional int,descricao varchar)")
            db.execute(
                "insert into nacionalidade values (20,'Reservado'),(50,'Reservado')"
            )
            self.assertEqual(
                db.execute(cases["gt_gt191"]["gold_sql"]).fetchall(),
                [("Reservado", 2), ("Reservado", 1)],
            )

    def test_secondary_diagnosis_transition(self):
        import duckdb

        cases = {
            c["id"]: c
            for c in yaml.safe_load(settings.ground_truth_file.read_text())["cases"]
        }
        with duckdb.connect(":memory:") as db:
            db.execute(
                "CREATE TABLE internacao(dt_saida date,diag_princ varchar,diag_secun varchar,"
                + ",".join(f"diagsec{i} varchar" for i in range(1, 10))
                + ")"
            )
            db.execute("""INSERT INTO internacao(dt_saida,diag_princ,diag_secun,diagsec1) VALUES
            ('2014-12-01','J189','','I210'), ('2014-11-10','I210','J189',NULL),
            ('2015-01-01','I210','0000',''), ('2015-01-01','I210','0000','J189')""")
            self.assertEqual(
                db.execute(cases["gt_gt043"]["gold_sql"]).fetchall(), [(3,)]
            )

    def test_tie_is_repeatable(self):
        import duckdb

        c = next(
            c
            for c in yaml.safe_load(settings.ground_truth_file.read_text())["cases"]
            if c["id"] == "gt_gt115"
        )
        with duckdb.connect(":memory:") as db:
            db.execute("""CREATE TABLE internacao AS SELECT 87 AS espec,
                    CASE WHEN i<501 THEN '0000009' ELSE '0000003' END AS cnes, 0.0 AS val_tot
                    FROM range(1002) t(i)""")
            self.assertEqual(
                db.execute(c["gold_sql"]).fetchall(), [(87, "0000003", Decimal("0.00"))]
            )

    def test_genuine_age_bands(self):
        c = next(
            c
            for c in yaml.safe_load(settings.ground_truth_file.read_text())["cases"]
            if c["id"] == "gt_gt044"
        )
        ref = [("Adulto", 10.0)]
        for label, ok in [
            ("Adulto", True),
            ("Adulto (18 a 59)", True),
            ("Adulto (18 a 64)", False),
            ("Adulto jovem", False),
        ]:
            self.assertEqual(
                score(c, dict(action="sql", answer="10"), ref, [(label, 10.0)])[
                    "correct"
                ],
                ok,
            )
