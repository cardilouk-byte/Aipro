"""Classification des tâches et routage multi-fournisseurs (Parties 3.1 et 3.4).

La classification utilise des indices linguistiques déterministes (français et
créole haïtien). Elle est volontairement explicite et testable : le routage ne
doit jamais dépendre d'un modèle indisponible pour décider quel modèle utiliser.
"""

from __future__ import annotations

from dataclasses import dataclass

from gayb.intelligence.providers.base import Provider, TaskType

_TASK_KEYWORDS: dict[TaskType, tuple[str, ...]] = {
    TaskType.ACCOUNTING: (
        "comptab", "écriture", "ecriture", "grand livre", "balance", "bilan",
        "journal comptable", "débit", "debit", "crédit", "credit comptable",
        "facture", "trésorerie", "tresorerie", "gourde", "rapprochement",
        "kontabilite", "bilan",
    ),
    TaskType.CALCULATION: (
        "calcule", "calcul", "combien font", "résous", "resous", "équation",
        "equation", "pourcentage", "moyenne", "intégrale", "integrale",
    ),
    TaskType.CODE: (
        "code", "python", "javascript", "typescript", "bug", "erreur de compilation",
        "fonction", "refactor", "sql", "api", "programme", "depot git", "django", "react",
    ),
    TaskType.RESEARCH: (
        "recherche", "cherche", "actualité", "actualite", "nouvelles", "aujourd'hui",
        "dernières", "dernieres", "internet", "source", "chèche", "aktualite",
    ),
    TaskType.DOCUMENT_ANALYSIS: (
        "document", "pdf", "fichier", "résume", "resume ce", "analyse ce fichier",
        "tableur", "excel", "word", "image", "photo",
    ),
    TaskType.SYSTEM_ACTION: (
        "ouvre", "ouvrir", "lance", "lancer", "crée un dossier", "cree un dossier",
        "supprime le fichier", "organise mes", "éteins", "eteins",
    ),
}

# Ordre de préférence par type de tâche : les fournisseurs cloud sont intervertis
# selon leurs forces, le local reste le socle hors ligne.
_TASK_PREFERENCE: dict[TaskType, tuple[str, ...]] = {
    TaskType.CONVERSATION: ("ollama", "gemini", "groq", "anthropic"),
    TaskType.CALCULATION: ("groq", "ollama", "gemini", "anthropic"),
    TaskType.CODE: ("anthropic", "ollama", "gemini", "groq"),
    TaskType.RESEARCH: ("gemini", "groq", "anthropic", "ollama"),
    TaskType.DOCUMENT_ANALYSIS: ("gemini", "ollama", "anthropic", "groq"),
    TaskType.ACCOUNTING: ("ollama", "anthropic", "gemini", "groq"),
    TaskType.SYSTEM_ACTION: ("ollama",),
}


@dataclass
class RoutingDecision:
    task: TaskType
    provider_order: list[str]
    reasons: list[str]


def classify(text: str) -> TaskType:
    lowered = " " + text.lower() + " "
    scores: dict[TaskType, int] = {}
    for task, keywords in _TASK_KEYWORDS.items():
        score = sum(lowered.count(f" {kw}") + lowered.count(f"{kw} ") > 0 for kw in keywords)
        if score:
            scores[task] = score
    if not scores:
        return TaskType.CONVERSATION
    return max(scores.items(), key=lambda kv: kv[1])[0]


def build_provider_order(
    task: TaskType,
    providers: dict[str, Provider],
    available: dict[str, bool],
    prefer_local: bool = True,
) -> RoutingDecision:
    """Classe les fournisseurs : préférence par tâche, puis disponible d'abord."""
    preference = [
        name for name in _TASK_PREFERENCE[task] if name in providers
    ]
    for name in providers:
        if name not in preference:
            preference.append(name)
    if prefer_local:
        preference.sort(
            key=lambda name: (0 if providers[name].kind == "local" else 1)
            if name in providers
            else 2
        )

    reasons: list[str] = []
    if prefer_local:
        reasons.append("Mode local privilégié (offline-first).")
    reasons.append(f"Tâche classée « {task.value} ».")

    order = [name for name in preference if available.get(name)]
    if not order:
        order = list(preference)
        reasons.append(
            "Aucun fournisseur disponible : la génération échouera avec un diagnostic."
        )
    return RoutingDecision(task=task, provider_order=order, reasons=reasons)
