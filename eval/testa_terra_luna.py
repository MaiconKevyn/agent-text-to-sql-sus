"""Testes sem rede do piloto pareado."""

import csv
import hashlib
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from eval.terra_luna import (
    LIMIT,
    LUNA,
    MODEL,
    SAMPLE,
    TERRA,
    Budget,
    llm,
    price,
    telemetry,
)


class TestPilot(unittest.TestCase):
    def test_selection(self):
        history = {}
        for path in ("etapa_56/turnos.csv", "etapa_58/alteracoes.csv"):
            with (SAMPLE.parents[1] / path).open() as f:
                for row in csv.DictReader(f):
                    if row["side"] == "B":
                        history[row["id"], row["round"]] = int(row["correct"])
        self.assertEqual((len(history), sum(history.values())), (1200, 1178))
        ids = {i for i, _ in history}
        errors = {i for (i, _), ok in history.items() if not ok}
        controls = sorted(
            ids - errors,
            key=lambda i: hashlib.sha256(("terra-luna-v32:" + i).encode()).hexdigest(),
        )[:23]
        sample = list(csv.DictReader(SAMPLE.read_text().splitlines()))
        self.assertEqual({r["id"] for r in sample if r["grupo"] == "erro"}, errors)
        self.assertEqual(
            {r["id"] for r in sample if r["grupo"] == "controle"}, set(controls)
        )
        for row in sample:
            self.assertEqual(
                int(row["acertos_58"]), sum(history[row["id"], n] for n in "123")
            )

    def test_prices(self):
        for model, expected in [(LUNA, 0.000985), (TERRA, 0.0098)]:
            self.assertAlmostEqual(
                price(model, "default", 4000, 1000, 1000, 2000, 1000), expected
            )
        for field in (None, 5000):
            with self.assertRaises(ValueError):
                price(TERRA, "default", 4000, 1000, field, 0)

    def test_same_parameters_and_limit(self):
        budget = Budget()
        seen = []

        def fake(**kwargs):
            seen.append(kwargs)
            return SimpleNamespace(
                model=kwargs["model"],
                service_tier="default",
                usage=SimpleNamespace(
                    prompt_tokens=100,
                    completion_tokens=50,
                    prompt_tokens_details=SimpleNamespace(cached_tokens=0),
                ),
                choices=[SimpleNamespace(message=SimpleNamespace(content="{}"))],
            )

        client = Mock()
        client.chat.completions.create.side_effect = fake
        with (
            patch.object(llm, "client", return_value=client),
            patch.object(telemetry, "measured_create", budget.call),
            patch.object(telemetry, "cost", price),
            telemetry.collect() as events,
        ):
            for model in (LUNA, TERRA):
                token = MODEL.set(model)
                try:
                    llm.complete(
                        model=LUNA,
                        system="teste",
                        messages=[],
                        schema={},
                        schema_name="geracao_sql",
                        reasoning_effort="low",
                    )
                finally:
                    MODEL.reset(token)
        self.assertEqual([s["model"] for s in seen], [LUNA, TERRA])
        self.assertEqual(seen[0] | {"model": TERRA}, seen[1])
        self.assertEqual(seen[1]["reasoning_effort"], "low")
        self.assertAlmostEqual(budget.committed, sum(e["cost_usd"] for e in events))
        budget.committed = LIMIT
        token = MODEL.set(TERRA)
        try:
            with self.assertRaises(RuntimeError):
                budget.call(fake)
            self.assertEqual(len(seen), 2)
        finally:
            MODEL.reset(token)
