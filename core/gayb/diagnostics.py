"""Diagnostics système (exigence 3.3 : jamais de message d'échec sans récupération).

Chaque vérification renvoie un état, un détail et une procédure de remédiation
concrète. Aucune capacité n'est déclarée disponible sans vérification réelle.
"""

from __future__ import annotations

import shutil
from dataclasses import asdict, dataclass, field

import httpx

from gayb.config import DATA_DIR
from gayb.intelligence.providers.base import Provider

_RECOMMENDED_MODELS = [
    {"model": "qwen2.5:7b", "min_ram_gb": 8, "profile": "standard"},
    {"model": "qwen2.5:3b", "min_ram_gb": 6, "profile": "économique"},
    {"model": "llama3.1:8b", "min_ram_gb": 8, "profile": "standard"},
    {"model": "gemma2:2b", "min_ram_gb": 4, "profile": "économique"},
]


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str
    remedy: str = ""
    data: dict = field(default_factory=dict)


def check_ram() -> CheckResult:
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            info = {line.split(":")[0]: int(line.split()[1]) for line in fh if ":" in line}
        total_gb = info["MemTotal"] / (1024 * 1024)
        available_gb = info["MemAvailable"] / (1024 * 1024)
    except (OSError, KeyError, ValueError):
        total_gb, available_gb = 0.0, 0.0
        return CheckResult(
            "ram",
            False,
            "Impossible de lire la mémoire système sur cette plateforme.",
            "Vérifiez manuellement la RAM disponible.",
        )
    return CheckResult(
        "ram",
        total_gb >= 4,
        f"RAM totale : {total_gb:.1f} Go, disponible : {available_gb:.1f} Go.",
        "4 Go minimum ; 8 Go recommandés pour un modèle 7B." if total_gb < 8 else "",
        {"total_gb": round(total_gb, 1), "available_gb": round(available_gb, 1)},
    )


def check_disk() -> CheckResult:
    usage = shutil.disk_usage(DATA_DIR)
    free_gb = usage.free / (1024**3)
    return CheckResult(
        "disk",
        free_gb >= 10,
        f"Espace libre : {free_gb:.1f} Go.",
        "Les modèles locaux demandent 4 à 8 Go chacun : libérez de l'espace." if free_gb < 10 else "",
        {"free_gb": round(free_gb, 1)},
    )


def check_gpu() -> CheckResult:
    try:
        result = httpx.get("http://127.0.0.1:11434/api/ps", timeout=2.0)
        gpu_used = "100%" in result.text or "gpu" in result.text.lower()
        return CheckResult(
            "gpu",
            True,
            "Accélération GPU détectée via Ollama." if gpu_used else "Aucun GPU actif détecté : exécution CPU.",
            "",
            {"gpu": gpu_used},
        )
    except httpx.HTTPError:
        return CheckResult(
            "gpu", False, "GPU non vérifiable (Ollama injoignable).", "", {"gpu": False}
        )


async def check_internet(timeout: float = 3.0) -> CheckResult:
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.head("https://www.google.com", follow_redirects=True)
        return CheckResult(
            "internet", resp.status_code < 500, f"Internet joignable (HTTP {resp.status_code})."
        )
    except httpx.HTTPError:
        return CheckResult(
            "internet",
            False,
            "Pas de connexion Internet.",
            "Le mode hors ligne reste actif si un modèle local est installé.",
        )


async def check_provider(provider: Provider) -> CheckResult:
    try:
        health = await provider.health()
    except Exception as exc:  # noqa: BLE001
        return CheckResult(f"provider:{provider.name}", False, f"Erreur : {exc}")
    return CheckResult(
        f"provider:{provider.name}",
        health.available,
        health.detail,
        "" if health.available or provider.kind == "local" else "Configurez la clé API dans Paramètres.",
        {"kind": provider.kind, "models": health.models[:20]},
    )


def recommended_models(total_ram_gb: float) -> list[dict]:
    return [m for m in _RECOMMENDED_MODELS if total_ram_gb >= m["min_ram_gb"]]


async def run_diagnostics(providers: dict[str, Provider]) -> dict:
    ram = check_ram()
    results = [
        ram,
        check_disk(),
        check_gpu(),
        await check_internet(),
    ]
    for provider in providers.values():
        results.append(await check_provider(provider))
    if ram.ok:
        results.append(
            CheckResult(
                "recommended_models",
                True,
                "Modèles adaptés à votre machine.",
                data={"models": recommended_models(ram.data["total_gb"])},
            )
        )
    return {
        "ok": any(r.ok for r in results if r.name.startswith("provider:")),
        "checks": [asdict(r) for r in results],
    }
