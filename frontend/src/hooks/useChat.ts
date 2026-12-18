import { useCallback, useRef, useState } from "react";
import { appendTurn, ask, BackendOffline, createChat, readChat } from "@/lib/api";
import {
  STEP_LABELS,
  type AgentMessage,
  type Feedback,
  type Message,
  type StepId,
  type Turn,
  type ChatTurn,
} from "@/lib/types";
import { uid } from "@/lib/utils";

/** Quantas rodadas anteriores acompanham a pergunta. */
const HISTORICO = 3;

const ORDEM: StepId[] = ["interpretar", "vincular", "gerar-sql", "executar", "resumir"];

const passosIniciais = () =>
  ORDEM.map((id) => ({ id, label: STEP_LABELS[id], state: "pendente" as const }));

function novaRespostaVazia(pergunta: string): AgentMessage {
  return {
    id: uid(),
    role: "agent",
    text: "",
    status: "pensando",
    steps: passosIniciais(),
    trace: [],
    at: Date.now(),
    sourceQuestion: pergunta,
  };
}

/**
 * Estado da conversa e consumo do stream do agente.
 *
 * Os componentes de UI recebem `messages` e chamam `send`/`regenerate`; nenhum
 * deles conhece a forma dos eventos nem a ordem das etapas.
 */
export function useChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [busy, setBusy] = useState(false);
  const abort = useRef<AbortController | null>(null);

  /** Aplica uma alteração na mensagem do agente de id conhecido. */
  const patch = useCallback((id: string, fn: (m: AgentMessage) => AgentMessage) => {
    setMessages((ms) => ms.map((m) => (m.id === id && m.role === "agent" ? fn(m) : m)));
  }, []);

  /** Últimas rodadas com SQL, para o backend resolver "e em 2020?". */
  const historico = useRef<Turn[]>([]);

  // A conversa é salva desde a PRIMEIRA pergunta, incrementalmente. Quem fecha
  // a aba não avisa antes — se o salvamento esperasse um gesto explícito, a
  // conversa perdida seria justamente a que ninguém lembrou de salvar.
  const chatId = useRef<string | null>(null);
  const [chatAtual, setChatAtual] = useState<string | null>(null);
  const [versao, setVersao] = useState(0);

  const [pendente, setPendente] = useState<Partial<ChatTurn> | null>(null);
  const salvando = useRef(false);

  const salvarRodada = useCallback(async (rodada: Partial<ChatTurn>) => {
    if (salvando.current) return;
    salvando.current = true;
    setBusy(true);
    try {
      if (!chatId.current) {
        const c = await createChat();
        chatId.current = c.id;
        setChatAtual(c.id);
      }
      await appendTurn(chatId.current, rodada);
      setPendente(null);
      setVersao((v) => v + 1);
    } catch {
      // Reutilizar o mesmo id permite repetir um POST cuja confirmação se perdeu.
      setPendente(rodada);
    } finally {
      salvando.current = false;
      setBusy(false);
    }
  }, []);

  const consumir = useCallback(
    async (pergunta: string, respostaId: string) => {
      const ctrl = new AbortController();
      abort.current = ctrl;
      setBusy(true);

      // O que será salvo, acumulado fora do estado do React.
      //
      // A primeira versão chamava `salvarRodada` DENTRO do atualizador passado
      // a `setMessages`. Um atualizador tem de ser puro, e o StrictMode — que
      // os invoca duas vezes justamente para expor impureza — gravou a mesma
      // conversa duas vezes. Efeito colateral não mora em atualizador.
      const rodada: Partial<ChatTurn> = { id: crypto.randomUUID?.() ?? uid() + uid(), question: pergunta };
      try {
        for await (const ev of ask(pergunta, {
          signal: ctrl.signal,
          history: historico.current,
        })) {
          if (ctrl.signal.aborted) break;
          switch (ev.type) {
            case "step":
              patch(respostaId, (m) => ({
                ...m,
                steps: m.steps.map((s) =>
                  s.id === ev.id
                    ? { ...s, state: ev.state, elapsed: ev.elapsed ?? s.elapsed, detail: ev.detail ?? s.detail }
                    : s,
                ),
              }));
              break;
            case "trace":
              patch(respostaId, (m) => ({ ...m, trace: [...m.trace, ev.entry] }));
              break;
            case "sql":
              rodada.sql = ev.sql;
              patch(respostaId, (m) => ({ ...m, payload: { ...m.payload, sql: ev.sql } }));
              break;
            case "result":
              rodada.result = ev.result;
              patch(respostaId, (m) => ({ ...m, payload: { ...m.payload, result: ev.result } }));
              break;
            case "continuity":
              rodada.continuity = ev.continuity;
              patch(respostaId, (m) => ({
                ...m,
                payload: { ...m.payload, continuity: ev.continuity },
              }));
              break;
            case "chart":
              rodada.chart = ev.chart;
              patch(respostaId, (m) => ({ ...m, payload: { ...m.payload, chart: ev.chart } }));
              break;
            case "assumptions":
              rodada.assumptions = ev.assumptions;
              patch(respostaId, (m) => ({
                ...m,
                payload: { ...m.payload, assumptions: ev.assumptions },
              }));
              break;
            case "clarify_geography":
              rodada.clarifyGeography = true;
              break;
            case "refused":
              patch(respostaId, (m) => ({ ...m, payload: { ...m.payload, refused: true } }));
              break;
            case "token":
              rodada.text = (rodada.text ?? "") + ev.text;
              patch(respostaId, (m) => ({
                ...m,
                status: "streaming",
                text: m.text + ev.text,
              }));
              break;
            case "follow-ups":
              patch(respostaId, (m) => ({
                ...m,
                payload: { ...m.payload, followUps: ev.questions },
              }));
              break;
            case "failure":
              patch(respostaId, (m) => ({
                ...m,
                status: "erro",
                failure: { kind: ev.kind, message: ev.message },
                steps: m.steps.map((s) =>
                  s.state === "ativo" ? { ...s, state: "falhou" } : s,
                ),
              }));
              return;
            case "done":
              patch(respostaId, (m) => ({ ...m, status: "pronto" }));
              if (rodada.clarifyGeography || (rodada.sql && rodada.result)) {
                historico.current = [...historico.current, {
                  question: pergunta, sql: rodada.sql ?? null, clarifyGeography: rodada.clarifyGeography,
                }].slice(-HISTORICO);
                await salvarRodada(rodada);
              }
              return;
          }
        }
        if (!ctrl.signal.aborted) throw new Error("A conexão terminou antes de completar a resposta.");
      } catch (erro) {
        if (ctrl.signal.aborted) return;
        const offline = erro instanceof BackendOffline;
        patch(respostaId, (m) => ({
          ...m,
          status: "erro",
          failure: {
            kind: offline ? "offline" : "rede",
            message: offline
              ? `Não foi possível falar com o agente em ${import.meta.env.VITE_API_URL ?? "http://localhost:8000"}. ` +
                `Confira se o servidor está no ar: uvicorn src.api:app --port 8000 (${erro.causa})`
              : erro instanceof Error
                ? erro.message
                : "Erro inesperado.",
          },
          steps: m.steps.map((s) => (s.state === "ativo" ? { ...s, state: "falhou" } : s)),
        }));
      } finally {
        if (abort.current === ctrl) {
          setBusy(false);
          abort.current = null;
        }
      }
    },
    [patch, salvarRodada],
  );

  const send = useCallback(
    (texto: string) => {
      const pergunta = texto.trim();
      if (!pergunta || busy || pendente) return;
      const resposta = novaRespostaVazia(pergunta);
      setMessages((ms) => [
        ...ms,
        { id: uid(), role: "user", text: pergunta, at: Date.now() },
        resposta,
      ]);
      void consumir(pergunta, resposta.id);
    },
    [busy, pendente, consumir],
  );

  /** Refaz uma resposta do agente, preservando a pergunta que a originou. */
  const regenerate = useCallback(
    (id: string) => {
      if (busy || pendente) return;
      const alvo = messages.find((m) => m.id === id);
      if (!alvo || alvo.role !== "agent") return;
      patch(id, () => ({ ...novaRespostaVazia(alvo.sourceQuestion), id }));
      void consumir(alvo.sourceQuestion, id);
    },
    [busy, pendente, consumir, messages, patch],
  );

  const setFeedback = useCallback(
    (id: string, valor: Feedback) =>
      patch(id, (m) => ({ ...m, feedback: m.feedback === valor ? undefined : valor })),
    [patch],
  );

  const stop = useCallback(() => {
    abort.current?.abort();
    setMessages((ms) =>
      ms.map((m) =>
        m.role === "agent" && (m.status === "streaming" || m.status === "pensando")
          ? { ...m, status: "pronto" }
          : m,
      ),
    );
  }, []);

  const podeTrocar = useCallback(() => {
    if (salvando.current) return false;
    if (pendente && !window.confirm("Sair sem salvar a última resposta?")) return false;
    setPendente(null);
    abort.current?.abort();
    return true;
  }, [pendente]);

  /** Começa uma conversa nova. A anterior fica salva e acessível na barra. */
  const clear = useCallback(() => {
    if (!podeTrocar()) return;
    historico.current = [];
    chatId.current = null;
    setChatAtual(null);
    setMessages([]);
  }, [podeTrocar]);

  /** Retoma uma conversa salva: reconstrói as mensagens e o histórico. */
  const abrir = useCallback(async (id: string) => {
    if (!podeTrocar()) return;
    const pedido = new AbortController();
    abort.current = pedido;
    const c = await readChat(id);
    if (abort.current !== pedido || pedido.signal.aborted) return;
    chatId.current = c.id;
    setChatAtual(c.id);
    historico.current = (c.turns ?? [])
      .filter((t) => t.clarifyGeography || (t.sql && t.result))
      .map((t) => ({ question: t.question, sql: t.sql, clarifyGeography: t.clarifyGeography }))
      .slice(-HISTORICO);
    setMessages(
      (c.turns ?? []).flatMap((t) => [
        { id: uid(), role: "user" as const, text: t.question, at: Date.parse(t.at) || Date.now() },
        {
          id: uid(),
          role: "agent" as const,
          text: t.text,
          status: "pronto" as const,
          // As etapas não são guardadas: elas descrevem uma execução que já
          // aconteceu, e mostrá-las como se estivessem rodando seria mentira.
          steps: passosIniciais().map((p) => ({ ...p, state: "concluido" as const })),
          trace: [],
          payload: {
            sql: t.sql ?? undefined,
            result: t.result ?? undefined,
            chart: t.chart ?? undefined,
            assumptions: t.assumptions,
            continuity: t.continuity ?? undefined,
          },
          at: Date.parse(t.at) || Date.now(),
          sourceQuestion: t.question,
        },
      ]),
    );
  }, [podeTrocar]);

  return {
    tentarSalvar: pendente ? () => salvarRodada(pendente) : null,
    dispensarAviso: () => setPendente(null),
    messages, busy, send, regenerate, setFeedback, stop, clear,
    abrir, chatAtual, versao,
  };
}
