"""Configuration centrale de GAYB CORE.

Toutes les données restent locales (dossier `~/.gayb` par défaut, redéfinissable via
`GAYB_DATA_DIR`). Les clés API sont stockées dans `settings.json` avec des permissions
restreintes ; le chiffrement au repos est planifié dans la phase Sécurité (phase 6+)
et est documenté comme limite actuelle dans docs/ARCHITECTURE.md.
"""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Any

DATA_DIR = Path(os.environ.get("GAYB_DATA_DIR", str(Path.home() / ".gayb")))
DB_PATH = DATA_DIR / "gayb.db"
SETTINGS_PATH = DATA_DIR / "settings.json"
LOGS_DIR = DATA_DIR / "logs"

DEFAULT_OLLAMA_URL = os.environ.get("GAYB_OLLAMA_URL", "http://127.0.0.1:11434")

DEFAULT_SETTINGS: dict[str, Any] = {
    "general": {
        "language": "fr",
        "persona": "GAYB, compagnon IA personnel, direct, honnête et utile.",
    },
    "providers": {
        "ollama": {
            "base_url": DEFAULT_OLLAMA_URL,
            "chat_model": "",
            "embedding_model": "",
            "enabled": True,
        },
        "gemini": {"api_key": "", "model": "gemini-2.0-flash", "enabled": False},
        "anthropic": {"api_key": "", "model": "claude-3-5-haiku-latest", "enabled": False},
        "groq": {"api_key": "", "model": "llama-3.1-8b-instant", "enabled": False},
    },
    "routing": {
        "prefer_local": True,
        "max_context_messages": 16,
    },
}

_SENSITIVE_KEYS = {"api_key"}


def ensure_data_dir() -> Path:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    return DATA_DIR


def _redacted(settings: dict[str, Any]) -> dict[str, Any]:
    red = json.loads(json.dumps(settings))

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key in _SENSITIVE_KEYS and isinstance(value, str) and value:
                    node[key] = value[:4] + "…" if len(value) > 4 else "…"
                else:
                    walk(value)

    walk(red)
    return red


def load_settings() -> dict[str, Any]:
    raw: dict[str, Any] = {}
    if SETTINGS_PATH.exists():
        try:
            raw = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            raw = {}
    return _deep_merge(json.loads(json.dumps(DEFAULT_SETTINGS)), raw)


def save_settings(update: dict[str, Any]) -> dict[str, Any]:
    ensure_data_dir()
    current = load_settings()
    merged = _deep_merge(current, update)
    SETTINGS_PATH.write_text(json.dumps(merged, indent=2, ensure_ascii=False), encoding="utf-8")
    try:
        SETTINGS_PATH.chmod(stat.S_IRUSR | stat.S_IWUSR)
    except OSError:
        pass
    return merged


def settings_summary() -> dict[str, Any]:
    return _redacted(load_settings())


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
    return base
