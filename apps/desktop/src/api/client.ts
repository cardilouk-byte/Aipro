/** Client HTTP de GAYB CORE (SSE inclus). */

import type {
  AuditEntry,
  ChatEvent,
  Conversation,
  DiagnosticsReport,
  GaybSettings,
  Health,
  MemoryEntry,
  Message,
  ProviderStatus,
} from "./types";

export const CORE_URL: string =
  (import.meta.env.VITE_GAYB_CORE_URL as string | undefined) ?? "http://127.0.0.1:8741";

async function jsonFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${CORE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`GAYB CORE ${response.status} : ${detail.slice(0, 300)}`);
  }
  return (await response.json()) as T;
}

export interface StreamChatHandlers {
  conversationId: string;
  message: string;
  onEvent: (event: ChatEvent) => void;
  signal?: AbortSignal;
}

/** Diffuse une conversation SSE et appelle onEvent pour chaque événement typé. */
export async function streamChat(handlers: StreamChatHandlers): Promise<void> {
  const response = await fetch(`${CORE_URL}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      conversation_id: handlers.conversationId,
      message: handlers.message,
    }),
    signal: handlers.signal,
  });
  if (!response.ok || !response.body) {
    throw new Error(`GAYB CORE ${response.status} : impossible de démarrer le flux.`);
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let separator = buffer.indexOf("\n\n");
    while (separator !== -1) {
      const frame = buffer.slice(0, separator);
      buffer = buffer.slice(separator + 2);
      for (const line of frame.split("\n")) {
        if (!line.startsWith("data: ")) continue;
        const payload = line.slice(6);
        if (payload === "[DONE]") return;
        handlers.onEvent(JSON.parse(payload) as ChatEvent);
      }
      separator = buffer.indexOf("\n\n");
    }
  }
}

// ---- Conversations ----

export function listConversations(limit = 100): Promise<{ conversations: Conversation[] }> {
  return jsonFetch(`/chat/conversations?limit=${limit}`);
}

export function getConversation(id: string): Promise<Conversation & { messages: Message[] }> {
  return jsonFetch(`/chat/conversations/${id}`);
}

export function createConversation(title = "Nouvelle conversation"): Promise<{ conversation_id: string }> {
  return jsonFetch("/chat/conversations", { method: "POST", body: JSON.stringify({ title }) });
}

export function deleteConversation(id: string): Promise<{ ok: boolean }> {
  return jsonFetch(`/chat/conversations/${id}`, { method: "DELETE" });
}

// ---- Mémoire ----

export function listMemory(category?: string): Promise<{ memories: MemoryEntry[] }> {
  const query = category ? `?category=${encodeURIComponent(category)}` : "";
  return jsonFetch(`/memory${query}`);
}

export function upsertMemory(entry: { category: string; key: string; value: string }): Promise<MemoryEntry> {
  return jsonFetch("/memory", { method: "POST", body: JSON.stringify(entry) });
}

export function deleteMemory(id: string): Promise<{ ok: boolean }> {
  return jsonFetch(`/memory/${id}`, { method: "DELETE" });
}

export function searchMemory(q: string, k = 5): Promise<{ results: { ref_id: string; text: string; score: number }[] }> {
  return jsonFetch(`/memory/search?q=${encodeURIComponent(q)}&k=${k}`);
}

export function exportMemory(): Promise<{ exported_at: string; memories: MemoryEntry[] }> {
  return jsonFetch("/memory/export");
}

// ---- Modèles ----

export function listModels(): Promise<{ providers: Record<string, ProviderStatus> }> {
  return jsonFetch("/models");
}

export async function pullModel(
  model: string,
  onProgress: (p: { status?: string; completed?: number; total?: number; error?: string }) => void
): Promise<void> {
  const response = await fetch(`${CORE_URL}/models/pull?model=${encodeURIComponent(model)}`, {
    method: "POST",
  });
  if (!response.ok || !response.body) throw new Error(`Téléchargement refusé (${response.status}).`);
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let sep = buffer.indexOf("\n\n");
    while (sep !== -1) {
      const frame = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      for (const line of frame.split("\n")) {
        if (!line.startsWith("data: ")) continue;
        const payload = line.slice(6);
        if (payload === "[DONE]") return;
        onProgress(JSON.parse(payload));
      }
      sep = buffer.indexOf("\n\n");
    }
  }
}

export function selectModel(provider: string, model: string): Promise<{ ok: boolean }> {
  return jsonFetch(`/models/select?provider=${encodeURIComponent(provider)}&model=${encodeURIComponent(model)}`, {
    method: "POST",
  });
}

// ---- Système ----

export function getHealth(): Promise<Health> {
  return jsonFetch("/health");
}

export function getDiagnostics(): Promise<DiagnosticsReport> {
  return jsonFetch("/diagnostics");
}

export function getSettings(): Promise<GaybSettings> {
  return jsonFetch("/settings");
}

export function updateSettings(settings: Partial<GaybSettings>): Promise<GaybSettings> {
  return jsonFetch("/settings", { method: "PUT", body: JSON.stringify({ settings }) });
}

export function getAudit(limit = 200): Promise<{ entries: AuditEntry[] }> {
  return jsonFetch(`/audit?limit=${limit}`);
}
