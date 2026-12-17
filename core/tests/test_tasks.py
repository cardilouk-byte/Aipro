"""Tests de la gestion des tâches/projets."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from gayb.memory.database import Database
from gayb.memory.tasks import TaskError, TaskStore


def make_store(tmp_path):
    return TaskStore(Database(tmp_path / "t.db"))


def test_create_and_list(tmp_path):
    store = make_store(tmp_path)
    created = store.create("Finaliser le module comptabilité", due_at="2025-04-01")
    assert created["status"] == "open"
    assert store.list() == [created]


def test_status_transitions(tmp_path):
    store = make_store(tmp_path)
    task = store.create("Analyser un projet Python")
    updated = store.set_status(task["id"], "in_progress")
    assert updated["status"] == "in_progress"
    store.set_status(task["id"], "done")
    assert store.list("done")[0]["id"] == task["id"]
    assert store.list("open") == []


def test_invalid_status_rejected(tmp_path):
    store = make_store(tmp_path)
    task = store.create("x")
    with pytest.raises(TaskError, match="Statut inconnu"):
        store.set_status(task["id"], "urgent")


def test_empty_title_rejected(tmp_path):
    with pytest.raises(TaskError, match="vide"):
        make_store(tmp_path).create("   ")


def test_tasks_api_roundtrip(app_client: TestClient):
    created = app_client.post("/tasks", json={"title": "Préparer la balance"}).json()
    assert created["status"] == "open"
    updated = app_client.patch(f"/tasks/{created['id']}", json={"status": "done"}).json()
    assert updated["status"] == "done"
    listed = app_client.get("/tasks", params={"status": "done"}).json()["tasks"]
    assert any(task["id"] == created["id"] for task in listed)
    deleted = app_client.delete(f"/tasks/{created['id']}").json()
    assert deleted["ok"] is True
    response = app_client.get("/audit")
    actions = [entry["action"] for entry in response.json()["entries"]]
    assert "task_create" in actions and "task_delete" in actions
