"""Contrat commun de tous les fournisseurs IA (Partie 3.2)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from enum import Enum


class TaskType(str, Enum):
    CONVERSATION = "conversation"
    CALCULATION = "calculation"
    DOCUMENT_ANALYSIS = "document_analysis"
    CODE = "code"
    RESEARCH = "research"
    ACCOUNTING = "accounting"
    SYSTEM_ACTION = "system_action"


@dataclass
class ChatMessage:
    role: str  # 'user' | 'assistant' | 'system'
    content: str


@dataclass
class ProviderHealth:
    available: bool
    detail: str = ""
    models: list[str] = field(default_factory=list)


class Provider(ABC):
    """Fournisseur de génération. Chaque implémentation est testable isolément."""

    name: str = "base"
    kind: str = "local"  # 'local' | 'cloud'

    @abstractmethod
    async def health(self) -> ProviderHealth: ...

    @abstractmethod
    def supports(self, task: TaskType) -> bool: ...

    @abstractmethod
    async def stream(
        self, messages: list[ChatMessage], model: str | None = None
    ) -> AsyncIterator[str]: ...

    async def generate(self, messages: list[ChatMessage], model: str | None = None) -> str:
        chunks: list[str] = []
        async for chunk in self.stream(messages, model):
            chunks.append(chunk)
        return "".join(chunks)
