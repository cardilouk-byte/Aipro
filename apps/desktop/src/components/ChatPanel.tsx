/** Panneau de conversation : streaming SSE, états, erreurs avec remédiation. */

import { useEffect, useRef, useState } from "react";
import { createConversation, streamChat } from "../api/client";
import type { AvatarUiState, ChatEvent, Message } from "../api/types";
import { useApp } from "../state/appState";

interface ChatPanelProps {
  conversationId: string | null;
  onConversationCreated: (id: string) => void;
  onSpeak?: (text: string) => void;
  pendingMessage?: { text: string; nonce: number } | null;
  onBusyChange?: (busy: boolean) => void;
}

interface Bubble extends Message {
  pending?: boolean;
}

const STATE_LABEL: Record<string, string> = {
  listening: "Écoute",
  thinking: "Réflexion",
  speaking: "Réponse",
  analyzing: "Analyse",
  observing: "Observation",
  searching: "Recherche",
  working: "Travail en cours",
  warning: "Attention",
  error: "Erreur",
  success: "Terminé",
  idle: "Prêt",
};

export function ChatPanel({ conversationId, onConversationCreated, onSpeak, pendingMessage, onBusyChange }: ChatPanelProps) {
  const { state, dispatch } = useApp();
  const [bubbles, setBubbles] = useState<Bubble[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [statusText, setStatusText] = useState<string | null>(null);
  const [error, setError] = useState<{ failures: string[]; remedy: string } | null>(null);
  const listRef = useRef<HTMLDivElement>(null);
  const busyRef = useRef(false);
  const sendRef = useRef<() => void>(() => {});

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [bubbles]);

  useEffect(() => {
    if (!pendingMessage || !pendingMessage.text.trim()) return;
    sendRef.current();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [pendingMessage?.nonce]);

  const send = async (overrideText?: string) => {
    const text = (overrideText ?? input).trim();
    if (!text || busyRef.current) return;
    busyRef.current = true;
    setError(null);
    setBusy(true);
    onBusyChange?.(true);
    setInput("");

    let convId = conversationId;
    if (!convId) {
      const created = await createConversation();
      convId = created.conversation_id;
      onConversationCreated(convId);
      dispatch({ type: "setActiveConversation", id: convId });
    }
    dispatch({ type: "setAvatarState", state: "thinking" });

    setBubbles((prev) => [
      ...prev,
      { id: `u-${Date.now()}`, conversation_id: convId!, role: "user", content: text, provider: null, model: null, task_type: null, created_at: new Date().toISOString() },
    ]);

    let assistantText = "";
    const assistantIndexPlaceholder = `a-${Date.now()}`;

    const handleEvent = (event: ChatEvent) => {
      switch (event.type) {
        case "status":
          if (event.state) setStatusText(STATE_LABEL[event.state] ?? event.state);
          if (event.task) setStatusText((prev) => `${prev ?? ""} · ${event.task}`.trim());
          break;
        case "chunk":
          assistantText += event.text;
          dispatch({ type: "setAvatarState", state: "speaking" });
          setBubbles((prev) => {
            const existing = prev.find((b) => b.id === assistantIndexPlaceholder);
            if (existing) {
              return prev.map((b) => (b.id === assistantIndexPlaceholder ? { ...b, content: assistantText } : b));
            }
            return [
              ...prev,
              { id: assistantIndexPlaceholder, conversation_id: convId!, role: "assistant", content: assistantText, provider: null, model: null, task_type: null, created_at: new Date().toISOString(), pending: true },
            ];
          });
          break;
        case "done":
          setStatusText(`Répondu par ${event.provider}`);
          setBubbles((prev) => prev.map((b) => (b.id === assistantIndexPlaceholder ? { ...b, pending: false } : b)));
          dispatch({ type: "setAvatarState", state: "success" });
          onSpeak?.(assistantText);
          break;
        case "error":
          setError({ failures: event.failures, remedy: event.remedy });
          setStatusText(null);
          dispatch({ type: "setAvatarState", state: "error" });
          break;
      }
    };

    try {
      await streamChat({ conversationId: convId, message: text, onEvent: handleEvent });
    } catch (exc) {
      setError({ failures: [String(exc)], remedy: "Vérifiez que GAYB CORE est lancé (uvicorn gayb.main:app)." });
      dispatch({ type: "setAvatarState", state: "error" });
    } finally {
      busyRef.current = false;
      setBusy(false);
      onBusyChange?.(false);
      setTimeout(() => dispatch({ type: "setAvatarState", state: state.avatarState === "error" ? "error" : "idle" }), 2500);
    }
  };

  sendRef.current = () => void send(pendingMessage?.text);

  return (
    <section className="chat-panel">
      <div className="chat-messages" ref={listRef}>
        {bubbles.length === 0 && (
          <p className="chat-empty">Parlez naturellement à GAYB. Il classe votre demande et choisit le moteur adapté.</p>
        )}
        {bubbles.map((bubble) => (
          <div key={bubble.id} className={`bubble ${bubble.role}`}>
            <div className="bubble-content">{bubble.content || "…"}</div>
            <div className="bubble-meta">
              {bubble.role === "assistant" && (bubble.provider || "")}
              {bubble.pending && " · en cours"}
            </div>
          </div>
        ))}
      </div>
      {statusText && <div className="chat-status">⚙ {statusText}</div>}
      {error && (
        <div className="chat-error" role="alert">
          <strong>Aucun moteur disponible.</strong>
          <ul>
            {error.failures.map((failure, index) => (
              <li key={index}>{failure}</li>
            ))}
          </ul>
          <p>{error.remedy}</p>
        </div>
      )}
      <div className="chat-input-row">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              void send();
            }
          }}
          placeholder="Écrivez à GAYB… (Entrée pour envoyer)"
          rows={2}
          disabled={busy}
        />
        <button type="button" className="btn primary" onClick={() => void send()} disabled={busy || !input.trim()}>
          Envoyer
        </button>
      </div>
    </section>
  );
}

export type { AvatarUiState };
