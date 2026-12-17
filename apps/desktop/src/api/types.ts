/** Types partagés du client GAYB CORE. */

export type AvatarUiState =
  | "idle"
  | "listening"
  | "thinking"
  | "speaking"
  | "analyzing"
  | "observing"
  | "searching"
  | "working"
  | "warning"
  | "error"
  | "success"
  | "sleep";

export interface ChatChunkEvent {
  type: "chunk";
  text: string;
}

export interface ChatStatusEvent {
  type: "status";
  state: string;
  task?: string;
  provider?: string;
  provider_order?: string[];
  reasons?: string[];
}

export interface ChatDoneEvent {
  type: "done";
  provider: string;
  task: string;
}

export interface ChatErrorEvent {
  type: "error";
  failures: string[];
  remedy: string;
}

export type ChatEvent = ChatChunkEvent | ChatStatusEvent | ChatDoneEvent | ChatErrorEvent;

export interface Message {
  id: string;
  conversation_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  provider: string | null;
  model: string | null;
  task_type: string | null;
  created_at: string;
}

export interface Conversation {
  id: string;
  title: string;
  summary?: string | null;
  created_at: string;
  updated_at: string;
  message_count?: number;
}

export interface MemoryEntry {
  id: string;
  category: string;
  key: string;
  value: string;
  source: string;
  created_at: string;
  updated_at: string;
}

export interface ProviderStatus {
  kind: "local" | "cloud";
  available: boolean;
  detail: string;
  models: string[];
}

export interface DiagnosticsCheck {
  name: string;
  ok: boolean;
  detail: string;
  remedy: string;
  data: Record<string, unknown>;
}

export interface DiagnosticsReport {
  ok: boolean;
  checks: DiagnosticsCheck[];
}

export interface Health {
  status: string;
  mode: "local" | "cloud" | "none";
  version: string;
}

export interface AuditEntry {
  id: string;
  action: string;
  detail: string | null;
  created_at: string;
}

export interface GaybSettings {
  general: { language: string; persona: string };
  providers: Record<
    string,
    { base_url?: string; chat_model?: string; embedding_model?: string; api_key?: string; model?: string; enabled?: boolean }
  >;
  routing: { prefer_local: boolean; max_context_messages: number };
}
