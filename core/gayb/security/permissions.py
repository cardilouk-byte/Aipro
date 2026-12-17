"""Registre des permissions (Partie 7 et Partie 14).

Les opérations dangereuses, irréservibles ou sensibles exigent une confirmation
explicite. Ce registre sera consommé par le GAYB ACTION ENGINE (phase 6) ; il
définit dès maintenant le contrat de sécurité et refuse par défaut.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Risk(str, Enum):
    SAFE = "safe"
    SENSITIVE = "sensitive"
    DANGEROUS = "dangerous"


@dataclass(frozen=True)
class Permission:
    capability: str
    risk: Risk
    requires_confirmation: bool


REGISTRY: dict[str, Permission] = {
    "filesystem.read": Permission("filesystem.read", Risk.SAFE, False),
    "filesystem.write": Permission("filesystem.write", Risk.SENSITIVE, True),
    "filesystem.delete": Permission("filesystem.delete", Risk.DANGEROUS, True),
    "app.launch": Permission("app.launch", Risk.SENSITIVE, True),
    "system.settings": Permission("system.settings", Risk.DANGEROUS, True),
    "network.request": Permission("network.request", Risk.SENSITIVE, True),
    "camera.read": Permission("camera.read", Risk.SENSITIVE, True),
    "microphone.read": Permission("microphone.read", Risk.SENSITIVE, True),
}


class PermissionDenied(Exception):
    pass


def check(capability: str, confirmed: bool = False) -> Permission:
    """Vérifie une capacité. Refuse par défaut (fail-closed)."""
    perm = REGISTRY.get(capability)
    if perm is None:
        raise PermissionDenied(f"Capacité inconnue : {capability}")
    if perm.requires_confirmation and not confirmed:
        raise PermissionDenied(
            f"L'opération « {capability} » est classée {perm.risk.value} et exige une "
            "confirmation explicite de l'utilisateur."
        )
    return perm
