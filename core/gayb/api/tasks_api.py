"""API tâches et projets (gestion de projets, Partie 8.3)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from gayb.memory.tasks import TaskError
from gayb.runtime import get_runtime

router = APIRouter(prefix="/tasks", tags=["tasks"])


class TaskCreate(BaseModel):
    title: str
    conversation_id: str | None = None
    due_at: str | None = None


class TaskUpdate(BaseModel):
    status: str | None = None
    due_at: str | None = None


@router.get("")
async def list_tasks(status: str | None = None):
    try:
        return {"tasks": get_runtime().tasks.list(status)}
    except TaskError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("")
async def create_task(task: TaskCreate):
    try:
        created = get_runtime().tasks.create(task.title, task.conversation_id, task.due_at)
    except TaskError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    get_runtime().audit.log("task_create", task.title[:80])
    return created


@router.patch("/{task_id}")
async def update_task(task_id: str, update: TaskUpdate):
    try:
        result = get_runtime().tasks.set_status(task_id, update.status) if update.status else get_runtime().tasks.get(task_id)
        if update.due_at is not None and result:
            result = get_runtime().tasks.set_due(task_id, update.due_at)
    except TaskError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if result is None:
        raise HTTPException(status_code=404, detail="Tâche introuvable.")
    get_runtime().audit.log("task_update", task_id)
    return result


@router.delete("/{task_id}")
async def delete_task(task_id: str):
    ok = get_runtime().tasks.delete(task_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Tâche introuvable.")
    get_runtime().audit.log("task_delete", task_id)
    return {"ok": True}
