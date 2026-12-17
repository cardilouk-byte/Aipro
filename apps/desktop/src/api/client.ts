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

export function summarizeConversation(
  id: string
): Promise<{ conversation_id: string; summary: string; provider: string }> {
  return jsonFetch(`/chat/conversations/${id}/summary`, { method: "POST" });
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

// ---- Voix (phase 4) ----

export function voiceStatus(): Promise<{
  stt: { available: boolean; remedy: string };
  tts: { available: boolean; remedy: string };
}> {
  return jsonFetch("/voice/status");
}

export async function transcribeAudio(
  blob: Blob,
  language?: string
): Promise<{ text: string; language: string }> {
  const query = language ? `?language=${encodeURIComponent(language)}` : "";
  const response = await fetch(`${CORE_URL}/voice/transcribe${query}`, {
    method: "POST",
    body: blob,
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail.slice(0, 400));
  }
  return response.json();
}

export interface SpeakResult {
  url: string;
  envelope: number[];
  frameMs: number;
  revoke: () => void;
}

export async function speakText(text: string): Promise<SpeakResult> {
  const response = await fetch(`${CORE_URL}/voice/speak`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text }),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail.slice(0, 400));
  }
  const frameMs = Number(response.headers.get("X-Frame-Ms") ?? "50");
  const envelope = (response.headers.get("X-Envelope") ?? "")
    .split(",")
    .filter(Boolean)
    .map(Number);
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  return { url, envelope, frameMs, revoke: () => URL.revokeObjectURL(url) };
}

// ---- Vision (phase 5) ----

export function visionStatus(): Promise<{ available: boolean; model: string | null; remedy: string }> {
  return jsonFetch("/vision/status");
}

export function visionAnalyze(
  imageBase64: string,
  question: string
): Promise<{ model: string; analysis: string }> {
  return jsonFetch("/vision/analyze", {
    method: "POST",
    body: JSON.stringify({ image_base64: imageBase64, question }),
  });
}

// ---- Recherche web (phase 7) ----

export function webSearch(
  q: string,
  maxResults = 6
): Promise<{ results: { title: string; url: string; snippet: string }[]; note: string }> {
  return jsonFetch(`/web/search?q=${encodeURIComponent(q)}&max_results=${maxResults}`);
}

export function webFetch(url: string): Promise<{ text: string; truncated: boolean }> {
  return jsonFetch("/web/fetch", { method: "POST", body: JSON.stringify({ url }) });
}

// ---- Comptabilité (phase 6) ----

export interface JournalLinePayload {
  account: string;
  label?: string;
  debit?: number | string;
  credit?: number | string;
}

export interface JournalEntryPayload {
  date: string;
  reference: string;
  currency: string;
  narrative: string;
  lines: JournalLinePayload[];
}

export function postJournalEntry(entry: JournalEntryPayload): Promise<{ posted: boolean; total_htg: string }> {
  return jsonFetch("/accounting/entries", { method: "POST", body: JSON.stringify(entry) });
}

export function getJournal(): Promise<ReturnType<typeof Object>> {
  return jsonFetch("/accounting/journal");
}

export function getTrialBalance(): Promise<{
  rows: { account: string; name: string; debit_htg: string; credit_htg: string; balance_htg: string }[];
  total_debit_htg: string;
  total_credit_htg: string;
  balanced: boolean;
  rates_note: string;
}> {
  return jsonFetch("/accounting/trial-balance");
}

export function getIncomeStatement(): Promise<{
  charges_htg: string;
  produits_htg: string;
  resultat_htg: string;
  resultat_label: string;
  formula: string;
}> {
  return jsonFetch("/accounting/income-statement");
}

export function getBalanceSheet(): Promise<{
  actif_htg: string;
  passif_htg: string;
  equilibre: boolean;
  formula: string;
}> {
  return jsonFetch("/accounting/balance-sheet");
}

export function setAccountingRate(code: string, htgPerUnit: string): Promise<{ ok: boolean }> {
  return jsonFetch("/accounting/rates", {
    method: "POST",
    body: JSON.stringify({ code, htg_per_unit: htgPerUnit }),
  });
}

// ---- Outils fichiers + calculs (phase 6) ----

export function fsList(path = "."): Promise<{ items: { name: string; type: string; size: number | null }[] }> {
  return jsonFetch("/tools/fs/list", { method: "POST", body: JSON.stringify({ path }) });
}

export function fsRead(path: string): Promise<{ path: string; size: number; text: string }> {
  return jsonFetch("/tools/fs/read", { method: "POST", body: JSON.stringify({ path }) });
}

export function fsWrite(path: string, content: string, confirmed: boolean): Promise<{ ok?: boolean }> {
  return jsonFetch("/tools/fs/write", {
    method: "POST",
    body: JSON.stringify({ path, content, confirmed }),
  });
}

export function fsDelete(path: string, confirmed: boolean): Promise<{ ok?: boolean }> {
  return jsonFetch("/tools/fs/delete", { method: "POST", body: JSON.stringify({ path, confirmed }) });
}

export function fsRoot(): Promise<{ root: string }> {
  return jsonFetch("/tools/fs/root");
}

export function calculateExpression(expression: string): Promise<{ result_str: string; expression: string }> {
  return jsonFetch("/tools/calculate", { method: "POST", body: JSON.stringify({ expression }) });
}

// ---- Tâches / projets (phase 6, Partie 8.3) ----

export interface Task {
  id: string;
  title: string;
  status: "open" | "in_progress" | "blocked" | "done" | "cancelled";
  due_at: string | null;
  created_at: string;
  updated_at: string;
}

export function listTasks(status?: string): Promise<{ tasks: Task[] }> {
  const query = status ? `?status=${encodeURIComponent(status)}` : "";
  return jsonFetch(`/tasks${query}`);
}

export function createTask(title: string, dueAt?: string): Promise<Task> {
  return jsonFetch("/tasks", { method: "POST", body: JSON.stringify({ title, due_at: dueAt || null }) });
}

export function updateTask(id: string, update: { status?: string; due_at?: string | null }): Promise<Task> {
  return jsonFetch(`/tasks/${id}`, { method: "PATCH", body: JSON.stringify(update) });
}

export function deleteTask(id: string): Promise<{ ok: boolean }> {
  return jsonFetch(`/tasks/${id}`, { method: "DELETE" });
}
