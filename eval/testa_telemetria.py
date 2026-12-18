"""Testes sem API e sem SIHRD9."""

from concurrent.futures import ThreadPoolExecutor
from types import SimpleNamespace as Obj
from unittest import TestCase
from unittest.mock import patch

import yaml

from eval.paired import order
from eval.scoring import score
from src import llm, telemetry
from src.config import ROOT

MODEL = "gpt-6-luna"


class TelemetryTest(TestCase):
    def test_price_includes_cache_only_once(self):
        # 600 normais, 300 leituras, 80 gravações curtas e 20 longas.
        self.assertAlmostEqual(
            telemetry.cost(MODEL, "default", 1000, 10, 300, 100, 20),
            (60 + 3 + 10 + 5 + 5) / 1e6,
        )
        self.assertAlmostEqual(
            telemetry.cost(MODEL, "default", 272001, 0, 0, 0), 0.0544002
        )
        self.assertIsNone(telemetry.cost(MODEL, "default", 1, 1, 2, 0))
        self.assertIsNone(telemetry.cost(MODEL, "priority", 1000, 1, 2, 0))
        self.assertIsNone(telemetry.cost("other", "default", 1000, 1, 2, 0))
        self.assertIsNone(telemetry.cost(MODEL, "default", None, 1, 2, 0))

    def test_workers_and_nested_database_time(self):
        @telemetry.timed("execucao")
        def query():
            return 1

        @telemetry.timed("vinculo")
        def link():
            return query()

        def run(i):
            with telemetry.collect() as events:
                for _ in range(i):
                    self.assertEqual(link(), 1)
            self.assertFalse(telemetry.collecting())
            return [e["stage"] for e in events]

        with ThreadPoolExecutor(4) as pool:
            self.assertEqual(
                list(pool.map(run, range(10))), [["vinculo"] * i for i in range(10)]
            )

    def test_missing_usage_on_exception(self):
        def fail(**kwargs):
            raise TimeoutError("private")

        with telemetry.collect() as events, self.assertRaises(TimeoutError):
            telemetry.measured_create(
                fail,
                model=MODEL,
                messages=["private"],
                response_format={"json_schema": {"name": "correcao_sql"}},
            )
        self.assertEqual(events[0]["stage"], "reparo")
        self.assertIsNone(events[0]["cost_usd"])
        self.assertNotIn("private", repr(events))
        self.assertFalse(telemetry.collecting())

    @patch("src.llm.client")
    def test_stream_consumes_final_usage_without_changing_text(self, client):
        create = client.return_value.chat.completions.create
        text = Obj(choices=[Obj(delta=Obj(content="resposta"))])
        usage = Obj(
            prompt_tokens=40,
            completion_tokens=10,
            prompt_tokens_details=Obj(cached_tokens=20, cache_write_tokens=10),
            completion_tokens_details=Obj(reasoning_tokens=2),
        )
        create.return_value = [
            text,
            Obj(choices=[], usage=usage, model=MODEL, service_tier="default"),
        ]

        def stream():
            return llm.complete_streaming(model=MODEL, system="teste", messages=[])

        self.assertEqual(list(stream()), ["resposta"])
        self.assertNotIn("stream_options", create.call_args.kwargs)
        with telemetry.collect() as events:
            self.assertEqual(list(stream()), ["resposta"])
            self.assertTrue(create.call_args.kwargs["stream_options"]["include_usage"])
            self.assertAlmostEqual(events[0]["cost_usd"], 7.45 / 1e6)
            self.assertEqual(events[0]["stage"], "sintese")
            unfinished = stream()
            next(unfinished)
            unfinished.close()
            self.assertIsNone(events[1]["cost_usd"])


class PairedTest(TestCase):
    def test_every_question_switches_order(self):
        for n in range(3):
            self.assertEqual(sum(order(i, n) == "AB" for i in range(272)), 136)
            self.assertTrue(all(order(i, n) != order(i, n + 1) for i in range(272)))

    def test_review_checks_values_and_full_labels(self):
        review = yaml.safe_load((ROOT / "eval/revisao_21.yaml").read_text())
        rec = dict(action="sql", answer="texto")
        for label, total, ok in [
            ("Maranhão", 10, True),
            ("Maranhão", 9, False),
            ("Maranhão e RS", 10, False),
        ]:
            pred = [[label, total]]
            self.assertFalse(score({}, rec.copy(), [["MA", 10]], pred)["correct"])
            self.assertEqual(
                score(review["gt_gt072"], rec.copy(), [["MA", 10]], pred)["correct"], ok
            )
