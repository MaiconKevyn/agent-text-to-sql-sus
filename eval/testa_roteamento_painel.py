"""Contrato do roteador de painéis, sem rede ou dados reais."""

from dataclasses import replace
import json
from runpy import run_path
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from eval.painel_31 import casos
from eval.piloto_decisions import PAINEL
from eval.scoring import normalize
from src import api, config, llm, telemetry
from src.paineis import rotear, routes


def resposta(alvo, confianca=0.9):
    return {
        "answers": [
            dict(name="alvo", type="choice", choice=alvo, confidence=confianca)
        ],
        "usage": dict(
            input_tokens=120,
            output_tokens=0,
            input_tokens_details=dict(cached_tokens=20, cache_write_tokens=0),
        ),
    }


class RoteamentoPainel(TestCase):
    def setUp(self):
        self.cliente = self.enterContext(patch.object(llm, "client"))
        self.post = self.cliente.return_value.with_options.return_value.post
        self.chat = self.enterContext(
            patch.object(
                rotear,
                "complete",
                return_value={"alvo": "widget", "motivo": "Um gráfico"},
            )
        )

    def test_padrao_e_desativacao_por_configuracao(self):
        # Settings lê o ambiente na importação. Isole o .env local do teste.
        with patch.dict("os.environ", clear=True) as env, patch("dotenv.load_dotenv"):
            padrao = run_path(config.__file__)["settings"]
            env["DASHBOARD_DECISIONS"] = "0"
            desligado = run_path(config.__file__)["settings"]

        self.post.return_value = resposta("filtro")
        with patch.object(rotear, "settings", padrao):
            self.assertEqual(rotear.rotear("Filtrar por sexo")[0], "filtro")
            self.chat.assert_not_called()
            self.post.side_effect = TimeoutError()
            self.assertEqual(rotear.rotear("Uma série"), ("widget", "Um gráfico"))
            self.chat.assert_called_once()
        self.cliente.reset_mock()
        with patch.object(rotear, "settings", desligado):
            self.assertEqual(rotear.rotear("Uma série"), ("widget", "Um gráfico"))
            self.cliente.assert_not_called()

    def test_desligado_preserva_gerador(self):
        self.assertEqual(
            rotear.rotear("Uma série", usar_decisions=False), ("widget", "Um gráfico")
        )
        self.cliente.assert_not_called()

    def test_confianca_no_limiar_e_custo_sem_conteudo(self):
        self.post.return_value = resposta("filtro", rotear.CONFIANCA_MINIMA)
        with telemetry.collect() as eventos:
            alvo, motivo = rotear.rotear("Pedido privado", usar_decisions=True)
        self.assertEqual(alvo, "filtro")
        self.assertTrue(motivo)
        self.chat.assert_not_called()
        self.cliente.return_value.with_options.assert_called_once_with(
            timeout=2.0, max_retries=0
        )
        self.assertEqual(self.post.call_args.kwargs["body"]["input"], "Pedido privado")
        self.assertEqual(len(eventos), 1)
        self.assertAlmostEqual(eventos[0]["cost_usd"], 10.2 / 1e6, places=10)
        self.assertNotIn("Pedido privado", repr(eventos))

    def test_retorna_ao_chat_com_pedido_original(self):
        for dado in (
            None,
            {},
            {"answers": []},
            {"answers": [dict(name="alvo", type="refusal")]},
            resposta("analise", 0.64),
            resposta("analise", True),
            resposta("outro"),
            resposta("analise", float("nan")),
            resposta("analise", "0.99"),
        ):
            with self.subTest(dado=dado):
                self.post.return_value = dado
                self.chat.reset_mock()
                with telemetry.collect():
                    self.assertEqual(
                        rotear.rotear("Meu pedido", usar_decisions=True),
                        ("widget", "Um gráfico"),
                    )
                self.chat.assert_called_once()
                self.assertEqual(
                    self.chat.call_args.kwargs["messages"][0]["content"], "Meu pedido"
                )

    def test_timeout_e_falha_dupla(self):
        self.post.side_effect = TimeoutError()
        self.chat.side_effect = TimeoutError()
        with telemetry.collect() as eventos:
            self.assertEqual(
                rotear.rotear("Teste", usar_decisions=True), ("widget", "")
            )
        self.assertIsNone(eventos[0]["cost_usd"])

    def test_post_e_stream_despacham_a_mesma_acao(self):
        with (
            patch.object(
                rotear, "settings", replace(rotear.settings, dashboard_decisions=True)
            ),
            patch.object(routes, "paineis") as paineis,
            patch.object(routes, "agente"),
            patch.object(
                routes.gerar_widget,
                "gerar",
                return_value=SimpleNamespace(widget=None, recusa="teste"),
            ) as widget,
            patch.object(
                routes.gerar_filtro,
                "gerar",
                return_value=SimpleNamespace(filtro=None, recusa="teste"),
            ) as filtro,
            patch.object(routes.planejar_painel, "planejar") as analise,
            TestClient(api.app) as client,
        ):
            paineis.ler.return_value.widgets = []
            analise.return_value.para_json.return_value = {"items": []}
            url = "/api/dashboards/teste/ask"
            pedido = {"request": "Pedido de teste"}
            for alvo, funcao in (
                ("widget", widget),
                ("filtro", filtro),
                ("analise", analise),
            ):
                self.post.return_value = resposta(alvo)
                primeiro = client.post(url, json=pedido).json()
                stream = client.get(url + "/stream", params=pedido)
                ultimo = [
                    json.loads(l[5:])
                    for l in stream.text.splitlines()
                    if l.startswith("data:")
                ][-1]
                self.assertEqual(ultimo.pop("type"), "done")
                self.assertEqual(primeiro, ultimo)
                self.assertEqual(primeiro["kind"], alvo)
                self.assertTrue(primeiro["reason"])
                self.assertEqual(funcao.call_count, 2)
        self.chat.assert_not_called()

    def test_lote_nao_repete_piloto(self):
        pedidos = {normalize(c["pedido"]) for c in casos()}
        self.assertTrue(pedidos.isdisjoint(normalize(q) for q, _ in PAINEL))
