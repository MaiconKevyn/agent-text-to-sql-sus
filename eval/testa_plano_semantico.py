"""Contratos do planejamento semântico e da comparação pareada, sem rede."""

from unittest import TestCase
from unittest.mock import Mock, patch

from eval.terra_luna_400 import PLAN_ARMS, schedule
from src import llm
from src.agent import PLAN_INSTRUCTIONS, TextToSQLAgent, Turn


class TestPlano(TestCase):
    def setUp(self):
        self.db = Mock()
        self.base = TextToSQLAgent(self.db, semantic_planning=False)
        self.variant = TextToSQLAgent(self.db, semantic_planning=True)

    @patch("src.agent.complete")
    def test_plano_antes_do_sql_sem_alterar_controle(self, complete):
        for history, schema in [
            (None, llm.SQL_SCHEMA),
            ([Turn("Altas em 2021?", "select 1")], llm.SQL_SCHEMA_COM_HISTORICO),
        ]:
            for agent in (self.base, self.variant, self.base):
                agent.generate_sql("Altas em 2020?", "Valores", history)
            a, b, again = [call.kwargs for call in complete.call_args_list[-3:]]
            self.assertEqual(a, again)
            self.assertIs(a["schema"], schema)
            self.assertNotIn("plano_semantico", schema["properties"])
            self.assertEqual(b["system"], a["system"] + PLAN_INSTRUCTIONS)
            self.assertEqual(b["messages"], a["messages"])
            self.assertEqual(b["reasoning_effort"], "low")
            fields = b["schema"]["properties"]
            self.assertLess(
                list(fields).index("plano_semantico"), list(fields).index("sql")
            )
            self.assertEqual(set(b["schema"]["required"]), set(fields))
            self.assertEqual(
                fields.keys() - schema["properties"].keys(), {"plano_semantico"}
            )
            plan = fields["plano_semantico"]
            self.assertEqual(set(plan["required"]), set(llm.PLAN_FIELDS))
            self.assertFalse(plan["additionalProperties"])
        self.assertEqual(complete.call_count, 6)

    @patch("src.agent.complete")
    def test_reparo_preserva_plano_inicial_e_contrato_original(self, complete):
        plan = {"medida": "contagem"}
        self.db.explain.side_effect = [ValueError("inválido"), None]
        self.db.run.return_value = Mock(sql="select 1")
        complete.return_value = {"sql": "select 1"}
        with (
            patch("src.agent._resposta_escalar", return_value="ok"),
            patch("src.agent._valida_chart", return_value=(None, "")),
        ):
            out = self.variant.execute_plan(
                "Total?", {"sql": "select bad", "plano_semantico": plan}, ""
            )
        self.assertEqual(out.initial_plan, plan)
        self.assertEqual(out.attempts, 2)
        self.assertIs(complete.call_args.kwargs["schema"], llm.SQL_SCHEMA)
        self.assertEqual(complete.call_args.kwargs["system"], self.base._system)
        self.db.run.assert_called_once_with("select 1")

    def test_sem_sql(self):
        for clarify in (True, False):
            out = self.variant.execute_plan(
                "Pergunta",
                {
                    "plano_semantico": None,
                    "answerable": False,
                    "esclarecer_geografia": clarify,
                },
                "",
            )
            self.assertEqual(out.clarify_geography, clarify)
            self.assertFalse(out.answerable)
            self.assertIsNone(out.initial_plan)
        self.db.run.assert_not_called()

    def test_ordem(self):
        order = list(schedule(range(400), PLAN_ARMS))
        self.assertEqual(len(order), 1200)
        first = {}
        for rnd, i, arms in order:
            self.assertEqual(set(arms), set(PLAN_ARMS))
            first.setdefault(i, arms)
            self.assertEqual(arms, first[i][::-1] if rnd == 2 else first[i])
        self.assertEqual(sum(pair[0] == "plano" for pair in first.values()), 200)

    def test_resumo_usa_taxas_das_tres_rodadas(self):
        from eval.resumo_terra_luna_400 import rates

        rounds = [
            {
                "group": "total",
                "round": rnd,
                "side": "B",
                "n": n,
                "correct": count,
                "result_ok": count,
            }
            for rnd, n, count in [
                (0, 1200, 1164),
                (1, 400, 384),
                (2, 400, 388),
                (3, 400, 392),
            ]
        ]
        (row,) = rates(rounds)
        self.assertEqual((row["n"], row["K"]), (400, 3))
        self.assertEqual(row["correct_mean_pct"], 97)
        self.assertEqual(row["correct_sd_pp"], 1)
        with self.assertRaises(ValueError):
            list(rates(rounds[:-1]))

    def test_retomada_preserva_inclusive_excecao(self):
        import json
        from pathlib import Path
        from tempfile import TemporaryDirectory

        from eval.terra_luna_400 import LUNA, completed

        cases = {"id": {"question": "Total?"}}
        rnd, key, arms = next(schedule(cases, PLAN_ARMS))
        rec = {
            "question": "Total?",
            "id": key,
            "round": rnd,
            "position": 1,
            "arm": arms[0],
            "model": LUNA,
            "status": "EXCEÇÃO",
            "stages": [{"model": LUNA, "cost_usd": None}],
            "retries": [],
        }
        config = {"hashes": {"agent": "abc"}, "commit": "origem"}
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            (folder / "config.json").write_text(json.dumps(config))
            path = folder / "relatorio.jsonl"
            line = json.dumps(rec) + "\n"
            path.write_text(line)
            done, totals = completed(folder, config, cases)
            self.assertEqual(done, {(1, key, arms[0])})
            self.assertEqual(totals["missing"], 1)
            with self.assertRaises(ValueError):
                completed(folder, {**config, "hashes": {}}, cases)
            for bad in (
                line * 2,
                line.strip(),
                json.dumps({**rec, "position": 2}) + "\n",
            ):
                path.write_text(bad)
                with self.assertRaises(ValueError):
                    completed(folder, config, cases)
