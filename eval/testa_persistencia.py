"""Concorrência e compatibilidade sem acessar a pasta do usuário."""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest import TestCase
from unittest.mock import patch

from fastapi.testclient import TestClient

from src import api
from src.chats import ChatInexistente, Conversas, Rodada, routes as chat_routes
from src.paineis import Filtro, Paineis, Widget
from src.themes import Armazem, Bloco


class PersistenciaTest(TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.raiz = Path(pasta.name)
        self.chats = Conversas(self.raiz)
        self.temas = Armazem(self.raiz)
        self.paineis = Paineis(self.raiz)

    def test_inclusoes_concorrentes(self):
        def par(operacao):
            barreira = Barrier(2, timeout=10)

            def incluir(indice):
                barreira.wait()
                operacao(str(indice))

            list(pool.map(incluir, range(2)))

        with ThreadPoolExecutor(2) as pool:
            for _ in range(100):
                chat = self.chats.criar()
                par(lambda i: self.chats.acrescentar(chat.id, Rodada(i)))
                self.assertCountEqual(
                    [r.pergunta for r in self.chats.ler(chat.id).rodadas], ["0", "1"]
                )

                tema = self.temas.criar()
                par(lambda i: self.temas.fixar(tema.id, Bloco(titulo=i)))
                self.assertCountEqual(
                    [b.titulo for b in self.temas.ler(tema.id).blocos], ["0", "1"]
                )

                painel = self.paineis.criar()
                par(lambda i: self.paineis.acrescentar(painel.id, Widget(titulo=i)))
                self.assertCountEqual(
                    [w.titulo for w in self.paineis.ler(painel.id).widgets], ["0", "1"]
                )

    def test_repetir_post_e_abrir_legado(self):
        chat = self.chats.criar()
        caminho = self.raiz / f"{chat.id}.json"
        dados = chat.para_json()
        dados["turns"] = [{"question": "Antes", "text": "10", "sql": "select 10"}]
        caminho.write_text(json.dumps(dados), encoding="utf-8")
        rodada = dict(
            id="nova",
            question="E no Sul?",
            text="12",
            sql="select 12",
            continuity={"kind": "acompanhamento", "kept": ["UF"], "dropped": []},
            result={"columns": ["total"], "rows": [[12]]},
            chart={"kind": "barra"},
            assumptions=["UF de residência"],
        )
        url = f"/api/chats/{chat.id}"
        with patch.object(chat_routes, "conversas", self.chats), TestClient(api.app) as client:
            for _ in range(2):
                resposta = client.post(url + "/turns", json=rodada)
                self.assertEqual(resposta.status_code, 201)
                self.assertEqual(resposta.json()["turnCount"], 2)
            client.post(
                url + "/turns",
                json={"question": "Qual estado?", "clarifyGeography": True},
            )
            velha, nova, pendente = client.get(url).json()["turns"]
        self.assertEqual(velha["text"], "10")
        self.assertTrue(pendente["clarifyGeography"])
        self.assertEqual({k: nova[k] for k in rodada}, rodada)

    def test_ciclo_da_conversa_via_http(self):
        with patch.object(chat_routes, "conversas", self.chats), TestClient(api.app) as client:
            nova = client.post("/api/chats")
            self.assertEqual(nova.status_code, 201)
            chave = nova.json()["id"]
            url = f"/api/chats/{chave}"
            self.assertEqual([c["id"] for c in client.get("/api/chats").json()], [chave])
            self.assertEqual(client.get(url).json()["turns"], [])
            client.delete(url).raise_for_status()
            self.assertEqual(client.get("/api/chats").json(), [])
            self.assertEqual(client.get(url).status_code, 404)
            self.assertEqual(client.post(url + "/turns", json={"question": "Total?"}).status_code, 404)

    def test_falha_e_exclusao(self):
        chat = self.chats.criar()
        arquivo = self.raiz / f"{chat.id}.json"
        antes = arquivo.read_bytes()
        with (
            patch("src.storage.os.replace", side_effect=OSError("erro de escrita")),
            self.assertRaises(OSError),
        ):
            self.chats.acrescentar(chat.id, Rodada("A"))
        self.assertEqual(arquivo.read_bytes(), antes)
        self.assertFalse(list(self.raiz.glob("*.tmp")))
        with ThreadPoolExecutor(1) as pool:
            with self.chats.editar(chat.id) as doc:
                doc.acrescenta(Rodada("B"))
                excluir = pool.submit(self.chats.apagar, chat.id)
            excluir.result(timeout=5)
        with self.assertRaises(ChatInexistente):
            self.chats.acrescentar(chat.id, Rodada("C"))
        self.assertFalse(arquivo.exists())

    def test_renomear_sem_perder_widgets_e_restringir_filtro(self):
        pid = self.paineis.criar().id
        a, b = Widget(), Widget()
        with ThreadPoolExecutor(1) as pool:
            with self.paineis.editar(pid) as painel:
                painel.widgets.extend([a, b])
                nome = pool.submit(self.paineis.renomear, pid, "Novo")
            nome.result(timeout=5)
        filtro = Filtro()
        self.paineis.acrescentar_filtro(pid, filtro, [a.id])
        final = self.paineis.ler(pid)
        self.assertEqual(final.titulo, "Novo")
        self.assertEqual(final.widget(a.id).excluidos, [])
        self.assertEqual(final.widget(b.id).excluidos, [filtro.id])

    def test_rota_tema(self):
        from src.themes import routes

        with patch.object(routes, "armazem", self.temas), TestClient(api.app) as client:
            novo = client.post("/api/themes", json={"title": "Teste"})
            self.assertEqual(novo.status_code, 201)
            url = "/api/themes/" + novo.json()["id"]
            self.assertEqual(
                client.post(url + "/blocks", json={"title": "Dados"}).status_code, 201
            )
            client.post(url + "/rename", json={"title": "Outro"}).raise_for_status()
            tema = client.get(url).json()
            self.assertEqual((tema["title"], tema["blockCount"]), ("Outro", 1))
            client.delete(url).raise_for_status()
            self.assertEqual(client.get(url).status_code, 404)

    def test_mesmo_pedido_com_e_sem_stream(self):
        from types import SimpleNamespace
        from src.paineis import routes

        with (
            patch.object(routes, "paineis", self.paineis),
            patch.object(routes, "agente"),
            patch.object(
                routes.rotear_painel, "rotear", return_value=("widget", "teste")
            ),
            patch.object(
                routes.gerar_widget,
                "gerar",
                side_effect=lambda *args: SimpleNamespace(widget=Widget()),
            ),
            TestClient(api.app) as client,
        ):
            pid = self.paineis.criar().id
            url = f"/api/dashboards/{pid}/ask"
            pedido = {"request": "Internações por ano"}
            primeiro = client.post(url, json=pedido).json()
            segundo = client.get(url + "/stream", params=pedido)
            eventos = [
                json.loads(l[5:])
                for l in segundo.text.splitlines()
                if l.startswith("data:")
            ]
            self.assertIn("dashboard", primeiro)
            self.assertNotIn("dashboard", eventos[-1])
            self.assertEqual(eventos[-1]["type"], "done")
            self.assertEqual(
                [e["id"] for e in eventos[:-1]],
                ["rotear", "rotear", "salvar", "salvar"],
            )
            self.assertEqual(
                [w.id for w in self.paineis.ler(pid).widgets],
                [primeiro["createdId"], eventos[-1]["createdId"]],
            )

    def test_ajustar_grafico_preserva_edicao_durante_consulta(self):
        from src.db import QueryResult
        from src.paineis import routes

        pid = self.paineis.criar().id
        w = Widget(
            sql="select 1 as x, 2 as y", chart={"x": "x", "y": "y", "kind": "barra"}
        )
        self.paineis.acrescentar(pid, w)

        def consulta(*args, **kwargs):
            self.paineis.renomear(pid, "Alterado durante a consulta")
            return QueryResult(["x", "y"], [(1, 2)], 0.1)

        with (
            patch.object(routes, "paineis", self.paineis),
            patch.object(routes, "agente") as agente,
            TestClient(api.app) as client,
        ):
            agente.return_value.db.run.side_effect = consulta
            url = f"/api/dashboards/{pid}/widgets/{w.id}/chart"
            resposta = client.patch(url, json={"title": "Título"})
            self.assertEqual(resposta.json()["refused"], "")
        atual = self.paineis.ler(pid)
        self.assertEqual(atual.titulo, "Alterado durante a consulta")
        self.assertEqual(atual.widget(w.id).titulo, "Título")
