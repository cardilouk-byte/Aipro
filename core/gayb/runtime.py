"""État d'exécution de GAYB CORE : assemble les modules en une seule instance."""

from __future__ import annotations

from dataclasses import dataclass

from gayb import config
from gayb.intelligence.orchestrator import Orchestrator
from gayb.intelligence.providers.anthropic import AnthropicProvider
from gayb.intelligence.providers.base import Provider
from gayb.intelligence.providers.gemini import GeminiProvider
from gayb.intelligence.providers.groq import GroqProvider
from gayb.intelligence.providers.ollama import OllamaProvider
from gayb.memory.conversations import ConversationStore
from gayb.memory.database import Database
from gayb.memory.structured import StructuredMemory
from gayb.memory.tasks import TaskStore
from gayb.memory.vector_store import VectorStore
from gayb.security.audit import AuditLog


class SettingsReader:
    """Lit les paramètres à chaque accès : les modifications sont immédiates."""

    def get(self) -> dict:
        return config.load_settings()


@dataclass
class Runtime:
    db: Database
    settings: SettingsReader
    conversations: ConversationStore
    memory: StructuredMemory
    tasks: TaskStore
    vectors: VectorStore
    audit: AuditLog
    providers: dict[str, Provider]
    orchestrator: Orchestrator


def build_runtime() -> Runtime:
    config.ensure_data_dir()
    db = Database(config.DB_PATH)
    settings = SettingsReader()

    conversations = ConversationStore(db)
    memory = StructuredMemory(db)
    tasks = TaskStore(db)
    vectors = VectorStore(db)
    audit = AuditLog(db)

    ollama_cfg = settings.get()["providers"]["ollama"]

    def embed_fn(text: str):
        model = ollama_cfg.get("embedding_model", "")

        async def _embed() -> tuple[list[float], str]:
            provider = providers["ollama"]
            if model and (await provider.health()).available:
                vec = await provider.embed(text, model)  # type: ignore[attr-defined]
                if vec:
                    return vec, f"ollama:{model}"
            return [], ""

        return _embed()

    vectors.set_embed_fn(embed_fn)

    providers: dict[str, Provider] = {}
    providers["ollama"] = OllamaProvider(
        ollama_cfg["base_url"], chat_model=ollama_cfg.get("chat_model", "")
    )
    providers["gemini"] = GeminiProvider(
        api_key=settings.get()["providers"]["gemini"]["api_key"],
        model=settings.get()["providers"]["gemini"]["model"],
    )
    providers["anthropic"] = AnthropicProvider(
        api_key=settings.get()["providers"]["anthropic"]["api_key"],
        model=settings.get()["providers"]["anthropic"]["model"],
    )
    providers["groq"] = GroqProvider(
        api_key=settings.get()["providers"]["groq"]["api_key"],
        model=settings.get()["providers"]["groq"]["model"],
    )

    orchestrator = Orchestrator(providers, conversations, vectors, audit, settings)
    return Runtime(db, settings, conversations, memory, tasks, vectors, audit, providers, orchestrator)


runtime: Runtime | None = None


def get_runtime() -> Runtime:
    global runtime
    if runtime is None:
        runtime = build_runtime()
    return runtime


def set_runtime(new_runtime: Runtime | None) -> None:
    global runtime
    runtime = new_runtime
