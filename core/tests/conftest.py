"""Fixtures pytest : instance d'app isolée (données dans un répertoire temporaire)."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("GAYB_DATA_DIR", "")


@pytest.fixture()
def app_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("GAYB_DATA_DIR", str(tmp_path / "data"))
    from gayb import config
    from gayb.main import create_app
    from gayb.runtime import build_runtime, set_runtime

    config.DATA_DIR = tmp_path / "data"
    config.DB_PATH = config.DATA_DIR / "gayb.db"
    config.SETTINGS_PATH = config.DATA_DIR / "settings.json"
    config.LOGS_DIR = config.DATA_DIR / "logs"

    set_runtime(build_runtime())
    app = create_app()
    with TestClient(app) as client:
        yield client
