"""Orchestrateur central : pipeline classification → routage → génération → mémoire.

Chaque réponse est réellement générée par un modèle IA (aucune réponse prédéfinie,
exigence 3.1 et Partie 16). En cas d'échec de tous les fournisseurs, l'événement
`error` contient un diagnostic et une procédure de récupération (exigence 3.3).
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from typing import Protocol

from gayb.context.builder import ContextBuilder
from gayb.intelligence.providers.base import ChatMessage, Provider, TaskType
from gayb.intelligence.router import build_provider_order, classify
from gayb.memory.conversations import ConversationStore
from gayb.memory.vector_store import VectorStore
from gayb.security.audit import AuditLog

logger = logging.getLogger("gayb.orchestrator")


class SettingsReader(Protocol):
    def get(self) -> dict: ...


class Orchestrator:
    def __init__(
        self,
        providers: dict[str, Provider],
        conversations: ConversationStore,
        vector_store: VectorStore,
        audit: AuditLog,
        settings: SettingsReader,
    ):
        self.providers = providers
        self.conversations = conversations
        self.vector_store = vector_store
        self.audit = audit
        self.settings = settings

    async def _health(self) -> dict[str, bool]:
        health: dict[str, bool] = {}
        for name, provider in self.providers.items():
            try:
                health[name] = (await provider.health()).available
            except Exception:
                logger.exception("Échec du test de santé du fournisseur %s", name)
                health[name] = False
        return health

    async def _research(self, user_text: str) -> str:
        """Recherche web réelle ; en cas d'échec, l'utilisateur est informé (aucun silence)."""
        from gayb.web.search import WebError, WebSearch

        try:
            results = await WebSearch().search(user_text, max_results=3)
        except WebError as exc:
            logger.info("Recherche web indisponible : %s", exc)
            return (
                "[Recherche Internet indisponible cette session : réponds uniquement à partir "
                "de tes connaissances internes en le signalant explicitement, avec leur date limite.]"
            )
        if not results["results"]:
            return (
                "[Recherche effectuée sans résultat exploitable : réponds depuis tes connaissances "
                "internes en le signalant explicitement.]"
            )
        lines = [
            f"- {item['title']} ({item['url']}) : {item['snippet']}"
            for item in results["results"]
        ]
        return (
            f"[Recherche Internet effectuée le {results['searched_at']}. Résultats à citer "
            "comme sources externes, jamais comme connaissance interne :\n"
            + "\n".join(lines)
            + "]"
        )

    async def summarize_text(self, text: str) -> tuple[str, str]:
        """Résume un texte via le premier fournisseur disponible (Partie 4.1).

        Aucun faux résumé : sans moteur disponible, une erreur explicite avec
        remède est levée.
        """
        settings = self.settings.get()
        available = await self._health()
        decision = build_provider_order(
            TaskType.CONVERSATION, self.providers, available, prefer_local=settings["routing"]["prefer_local"]
        )
        failures: list[str] = []
        for name in decision.provider_order:
            if not available.get(name):
                continue
            try:
                answer = await self.providers[name].generate(
                    [
                        ChatMessage(
                            role="system",
                            content=(
                                "Tu résumes des conversations d'un assistant IA. Produis 3 à 5 "
                                "puces concises : sujet, décisions, informations à retenir. "
                                "N'invente rien."
                            ),
                        ),
                        ChatMessage(role="user", content=text),
                    ]
                )
            except Exception as exc:  # noqa: BLE001 — on tente le fournisseur suivant
                failures.append(f"{name} : {exc}")
                continue
            if answer.strip():
                return answer.strip(), name
            failures.append(f"{name} : réponse vide.")
        remedy = (
            "Aucun moteur IA disponible pour résumer. " + "; ".join(failures)
            if failures
            else "Aucun moteur IA disponible pour résumer."
        )
        raise RuntimeError(remedy)

    async def respond(
        self, conversation_id: str, user_text: str
    ) -> AsyncIterator[dict]:
        """Génère une réponse en streaming d'événements typés (contrat SSE)."""
        settings = self.settings.get()
        self.conversations.add_message(conversation_id, "user", user_text)
        await self.vector_store.add("message", conversation_id, user_text)

        task = classify(user_text)
        available = await self._health()
        decision = build_provider_order(
            task, self.providers, available, prefer_local=settings["routing"]["prefer_local"]
        )
        yield {
            "type": "status",
            "state": "thinking",
            "task": task.value,
            "provider_order": decision.provider_order,
            "reasons": decision.reasons,
        }

        context = ContextBuilder(settings, self.conversations, self.vector_store)
        search_note = ""
        if task is TaskType.RESEARCH:
            search_note = await self._research(user_text)
            if search_note:
                yield {"type": "status", "state": "searching"}
        messages = await context.build(conversation_id, user_text, task)
        if search_note:
            messages[0].content += "\n\n" + search_note

        failures: list[str] = []
        for name in decision.provider_order:
            provider = self.providers[name]
            if not available.get(name):
                failures.append(f"{name} : indisponible.")
                continue
            yield {"type": "status", "state": "speaking", "provider": name}
            collected: list[str] = []
            try:
                async for chunk in provider.stream(messages):
                    collected.append(chunk)
                    yield {"type": "chunk", "text": chunk}
                answer = "".join(collected).strip()
                if not answer:
                    failures.append(f"{name} : réponse vide.")
                    continue
                self.conversations.add_message(
                    conversation_id,
                    "assistant",
                    answer,
                    provider=name,
                    model=getattr(provider, "chat_model", None) or getattr(provider, "model", ""),
                    task_type=task.value,
                )
                await self.vector_store.add("message", conversation_id, answer)
                self.audit.log(
                    "generation",
                    f"conversation={conversation_id} provider={name} task={task.value}",
                )
                yield {
                    "type": "done",
                    "provider": name,
                    "task": task.value,
                    "message_id": None,
                }
                return
            except Exception as exc:
                logger.exception("Le fournisseur %s a échoué", name)
                failures.append(f"{name} : {exc}")

        remedy = (
            "Aucun moteur IA disponible. Pour rétablir le mode hors ligne : 1) installez "
            "Ollama (https://ollama.com) ; 2) lancez `ollama serve` ; 3) téléchargez un "
            "modèle, par exemple `ollama pull qwen2.5:7b` ; 4) vérifiez l'onglet "
            "« Modèles IA » qui exécute ce diagnostic en continu."
        )
        for name, provider in self.providers.items():
            if not available.get(name):
                try:
                    h = await provider.health()
                except Exception:  # noqa: BLE001
                    h = None
                if h and h.detail:
                    remedy += f" [{name}] {h.detail}"
        self.audit.log("generation_failed", f"conversation={conversation_id} {'; '.join(failures)}")
        yield {"type": "error", "failures": failures, "remedy": remedy, "task": task.value}
