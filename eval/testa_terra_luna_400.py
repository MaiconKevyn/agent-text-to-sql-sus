"""Invariantes do teste completo, sem chamadas de rede."""

import unittest
from unittest.mock import Mock, patch

import httpx
import openai

from eval.terra_luna_400 import (
    LUNA,
    MODEL,
    RETRIES,
    TERRA,
    flex_price,
    flex_request,
    price,
    schedule,
)


class TestFlex(unittest.TestCase):
    def test_schedule(self):
        plan = list(schedule(range(400)))
        self.assertEqual(len(plan), 1200)
        for rnd in [1, 2, 3]:
            pairs = [(i, m) for r, i, m in plan if r == rnd]
            self.assertEqual({i for i, _ in pairs}, set(range(400)))
            self.assertEqual(sum(m[0] == LUNA for _, m in pairs), 200)
        for key in range(400):
            a, b, c = [m for _, i, m in plan if i == key]
            self.assertEqual(a, c)
            self.assertEqual(a, b[::-1])

    def test_prices(self):
        for model in (TERRA, LUNA):
            usage = (4000, 1000, 1000, 2000, 1000)
            self.assertEqual(
                flex_price(model, "flex", *usage), price(model, "standard", *usage) / 2
            )
            self.assertIsNone(flex_price(model, None, *usage))
            with self.assertRaises(ValueError):
                flex_price(model, "default", *usage)

    def test_retry(self):
        response = httpx.Response(
            429,
            headers={"retry-after-ms": "2500"},
            request=httpx.Request("POST", "https://example.com"),
        )
        error = openai.RateLimitError(
            "flex", response=response, body={"code": "flex_unavailable"}
        )
        create = Mock(side_effect=[error, "ok"])
        token = MODEL.set(TERRA)
        history = RETRIES.set([])
        try:
            with patch("eval.terra_luna_400.time.sleep") as sleep:
                self.assertEqual(
                    flex_request(create, model=LUNA, reasoning_effort="low"), "ok"
                )
                sleep.assert_called_once_with(2.5)
            self.assertEqual(RETRIES.get(), [["flex_unavailable", 2.5]])
            for call in create.call_args_list:
                self.assertEqual(call.kwargs["service_tier"], "flex")
                self.assertEqual(call.kwargs["model"], TERRA)
                self.assertEqual(call.kwargs["reasoning_effort"], "low")
            response.headers["x-should-retry"] = "false"
            with self.assertRaises(openai.RateLimitError):
                flex_request(Mock(side_effect=error))
        finally:
            MODEL.reset(token)
            RETRIES.reset(history)

    def test_paired_units(self):
        from eval.resumo_terra_luna_400 import compare, intervals

        rows = [
            {
                "id": "exemplo",
                "group": "facil",
                "side": side,
                "round": rnd,
                "correct": int(side == "B" and rnd > 1),
                "result_ok": int(side == "B"),
                "elapsed_s": 1 if side == "A" else 2,
                "cost_usd": 0.001 if side == "A" else 0.002,
            }
            for rnd in (1, 2, 3)
            for side in "AB"
        ]
        self.assertEqual(compare(rows)[0]["only_terra_correct"], 2)
        ci = {v["delta"]: v for v in intervals(rows, draws=50)}
        self.assertEqual(ci["result_pp"]["low"], 100)
        self.assertAlmostEqual(ci["accuracy_pp"]["low"], 200 / 3, places=5)
        self.assertEqual(ci["median_s"]["high"], 1)
        self.assertEqual(ci["usd_per_1000"]["low"], 1)
        rows[0]["cost_usd"] = None
        self.assertNotIn(
            "usd_per_1000", [v["delta"] for v in intervals(rows, draws=50)]
        )
