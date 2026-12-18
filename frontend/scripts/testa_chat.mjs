/** Executar em frontend com node scripts/testa_chat.mjs. Sem banco ou modelo. */
import assert from "node:assert/strict";
import { chromium } from "playwright";
import { createServer } from "vite";

const server = await createServer({ server: { host: "127.0.0.1", port: 0 } });
const browser = await chromium.launch();
try {
  await server.listen();
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });
  const erros = [];
  page.on("pageerror", err => erros.push(err.message));
  page.setDefaultTimeout(10000);
  const perguntas = [];
  const gravacoes = [];
  const chat = { id: "chat_abcdef123456", title: "Investigue a relação entre idade e custo", turns: [] };
  const respostas = [
    [
      { type: "sql", sql: "select 12 as total" },
      { type: "continuity", continuity: { kind: "acompanhamento", kept: ["Filtro de teste"], dropped: [] } },
      { type: "result", result: { columns: ["total"], rows: [[12]], nRows: 1, elapsed: 0.1 } },
      { type: "token", text: "Resposta de teste" },
      { type: "done" },
    ],
    [{ type: "failure", kind: "sql", message: "Falha simulada" }, { type: "done" }],
    [{ type: "token", text: "Incompleto" }],
  ];
  await page.route("**/api/**", async (route) => {
    const req = route.request();
    const url = new URL(req.url());
    if (url.pathname === "/api/investigate") {
      const phase = { type: "phase", phase: "planejar", state: "ativo" };
      return route.fulfill({ contentType: "text/event-stream", body: "data: " + JSON.stringify(phase) + "\n\n" });
    }
    if (url.pathname === "/api/ask") {
      perguntas.push(url.searchParams.get("q"));
      const body = respostas.shift().map(e => "data: " + JSON.stringify(e) + "\n\n").join("");
      return route.fulfill({ contentType: "text/event-stream", body });
    }
    if (url.pathname.endsWith("/turns")) {
      gravacoes.push(req.postDataJSON());
      // O servidor gravou a rodada. A confirmação se perdeu na rede.
      if (gravacoes.length === 1) {
        chat.turns.push(gravacoes[0]);
        return route.abort();
      }
      return route.fulfill({ json: chat });
    }
    if (url.pathname === "/api/chats" && req.method() === "GET") {
      return route.fulfill({ json: chat.turns.length ? [{ ...chat, turnCount: 1 }] : [] });
    }
    if (url.pathname.startsWith("/api/chats")) return route.fulfill({ json: chat });
    if (url.pathname === "/api/schema") return route.fulfill({ json: { period: "2020", tables: [] } });
    if (url.pathname === "/api/health") return route.fulfill({ json: { ok: true, internacoes: 10 } });
    return route.fulfill({ json: [] });
  });
  const enviar = async (texto) => {
    await page.locator("#composer").fill(texto);
    await page.locator("#composer").press("Enter");
  };
  await page.goto(server.resolvedUrls.local[0]);
  await enviar("Investigue a relação entre idade e custo");
  await page.getByRole("button", { name: "Tentar salvar novamente" }).click();
  await page.getByRole("alert").waitFor({ state: "hidden" });
  assert.deepEqual(perguntas, ["Investigue a relação entre idade e custo"]);
  assert.ok(gravacoes[0].id);
  assert.deepEqual(gravacoes[0], gravacoes[1]);
  await page.reload();
  await page.getByRole("button", { name: /Investigue a relação entre idade e custo/ }).first().click();
  await page.getByText(/manteve Filtro de teste/).waitFor();
  await page.getByRole("button", { name: /Investigar a fundo/ }).click();
  const relatorio = page.getByRole("complementary", { name: "Relatório da investigação" });
  await relatorio.getByText(/A conexão terminou antes de concluir a investigação/).waitFor();
  await relatorio.getByRole("button", { name: "Fechar relatório" }).click();
  await enviar("Forçar falha");
  await page.getByText("Falha simulada").waitFor();
  await enviar("Interromper");
  await page.getByText(/A conexão terminou antes de completar a resposta/).waitFor();
  assert.equal(gravacoes.length, 2);
  assert.deepEqual(erros, []);
  console.log("OK · recuperação, reabertura, continuidade, falha e interrupção.");
} finally {
  await browser.close();
  await server.close();
}
