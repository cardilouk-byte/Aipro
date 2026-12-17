/** Historique conversationnel persistant (Partie 4.1). */

import { useCallback, useEffect, useState } from "react";
import { deleteConversation, getConversation, listConversations, summarizeConversation } from "../api/client";
import type { Conversation, Message } from "../api/types";

export function ConversationsPage() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [openMessages, setOpenMessages] = useState<Record<string, Message[]>>({});
  const [summaries, setSummaries] = useState<Record<string, string>>({});
  const [summarizing, setSummarizing] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const result = await listConversations();
      setConversations(result.conversations);
    } catch (exc) {
      setError(String(exc));
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const toggle = async (id: string) => {
    if (openMessages[id]) {
      setOpenMessages((prev) => {
        const next = { ...prev };
        delete next[id];
        return next;
      });
      return;
    }
    try {
      const detail = await getConversation(id);
      setOpenMessages((prev) => ({ ...prev, [id]: detail.messages }));
    } catch (exc) {
      setError(String(exc));
    }
  };

  const summarize = async (id: string) => {
    setSummarizing(id);
    setError(null);
    try {
      const result = await summarizeConversation(id);
      setSummaries((prev) => ({ ...prev, [id]: result.summary }));
    } catch (exc) {
      setError(String(exc).slice(0, 300));
    } finally {
      setSummarizing(null);
    }
  };

  const remove = async (id: string) => {
    try {
      await deleteConversation(id);
      await refresh();
    } catch (exc) {
      setError(String(exc));
    }
  };

  return (
    <div className="page">
      <div className="panel">
        <h2>Conversations ({conversations.length})</h2>
        <button type="button" className="btn" onClick={() => void refresh()}>
          Rafraîchir
        </button>
        {error && <p className="chat-error">{error}</p>}
        <ul className="conv-list">
          {conversations.map((conversation) => (
            <li key={conversation.id}>
              <div className="conv-row">
                <button type="button" className="link" onClick={() => void toggle(conversation.id)}>
                  {conversation.title}
                </button>
                <span className="muted">
                  {conversation.message_count ?? 0} messages · {new Date(conversation.updated_at).toLocaleString("fr-FR")}
                </span>
                <button type="button" className="btn" onClick={() => void summarize(conversation.id)} disabled={summarizing === conversation.id}>
                  {summarizing === conversation.id ? "Résumé…" : "Résumer"}
                </button>
                <button type="button" className="btn danger" onClick={() => void remove(conversation.id)}>
                  Supprimer
                </button>
              </div>
              {(summaries[conversation.id] || conversation.summary) && (
                <div className="memory-results">
                  <strong>Résumé</strong>
                  <p style={{ whiteSpace: "pre-wrap" }}>{summaries[conversation.id] ?? conversation.summary}</p>
                </div>
              )}
              {openMessages[conversation.id] && (
                <div className="conv-messages">
                  {openMessages[conversation.id].map((message) => (
                    <div key={message.id} className={`bubble ${message.role}`}>
                      <div className="bubble-content">{message.content}</div>
                      <div className="bubble-meta">
                        {message.role === "assistant" ? message.provider : "vous"} ·{" "}
                        {new Date(message.created_at).toLocaleTimeString("fr-FR")}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
