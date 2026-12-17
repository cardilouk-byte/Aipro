"""Construction du contexte : fenêtre de conversation + rappel de mémoire.

Le prompt système encode la personnalité de GAYB et la règle impérative du
cahier des charges : ne jamais prétendre avoir vu, entendu ou exécuté une
opération sans données ou permissions réelles.
"""

from __future__ import annotations

from gayb.intelligence.providers.base import ChatMessage, TaskType
from gayb.memory.conversations import ConversationStore
from gayb.memory.vector_store import VectorStore

SYSTEM_PROMPT_TEMPLATE = """Tu es GAYB, un compagnon d'intelligence artificielle personnel.
Personnalité : {persona}
Langue principale : français (réponds aussi en créole haïtien si l'utilisateur l'utilise).

Règles impératives :
- Ne prétends jamais avoir vu, entendu, compris ou exécuté une opération sans données ou permissions réelles.
- Distingue clairement : connaissances internes, documents fournis, résultats de recherche, hypothèses.
- Ne présente jamais une information ancienne comme une actualité.
- Sois direct, utile et structuré ; explique tes raisonnements quand la tâche est technique."""

_TASK_HINTS: dict[TaskType, str] = {
    TaskType.ACCOUNTING: (
        "Tâche comptable : présente le raisonnement, les formules, les écritures "
        "(débit/crédit) et distingue hypothèses et données confirmées. Précise la devise."
    ),
    TaskType.CALCULATION: "Tâche de calcul : montre les étapes du calcul.",
    TaskType.CODE: "Tâche de programmation : cite les fichiers/fonctions concernés et le correctif précis.",
    TaskType.RESEARCH: (
        "Tâche de recherche : indique que tu n'as pas d'accès web actif dans cette session "
        "et réponds à partir de tes connaissances en le signalant explicitement avec leur date limite."
    ),
    TaskType.DOCUMENT_ANALYSIS: "Tâche d'analyse : si aucun contenu de document n'est fourni, demande-le explicitement.",
    TaskType.SYSTEM_ACTION: (
        "Tâche système : aucune action n'est exécutée sans autorisation explicite de l'utilisateur ; "
        "propose l'action et demande confirmation pour toute opération sensible ou irréversible."
    ),
    TaskType.CONVERSATION: "",
}


class ContextBuilder:
    def __init__(
        self,
        settings: dict,
        conversations: ConversationStore,
        vector_store: VectorStore,
    ):
        self.settings = settings
        self.conversations = conversations
        self.vector_store = vector_store

    async def build(self, conversation_id: str, user_text: str, task: TaskType) -> list[ChatMessage]:
        persona = self.settings["general"]["persona"]
        system_parts = [SYSTEM_PROMPT_TEMPLATE.format(persona=persona)]
        hint = _TASK_HINTS.get(task)
        if hint:
            system_parts.append(hint)

        recalled = await self.vector_store.search(user_text, k=3)
        relevant = [
            f"[mémoire] {item['text']}" for item in recalled if item["score"] >= 0.25
        ]
        if relevant:
            system_parts.append(
                "Extraits pertinents de la mémoire persistante :\n" + "\n".join(relevant)
            )

        history = self.conversations.messages(conversation_id)
        window = int(self.settings["routing"]["max_context_messages"])
        window_messages = history[-window:] if window > 0 else history

        messages = [ChatMessage(role="system", content="\n\n".join(system_parts))]
        messages += [ChatMessage(role=m["role"], content=m["content"]) for m in window_messages]
        return messages
