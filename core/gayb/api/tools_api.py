"""API outils (fichiers + calculs) : fail-closed, confirmation explicite."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from gayb.expertise.accounting import AccountingError
from gayb.runtime import get_runtime
from gayb.security.permissions import PermissionDenied
from gayb.tools.calculations import CalculationError, calculate
from gayb.tools.filesystem import FileTools, FileToolsError

router = APIRouter(prefix="/tools", tags=["tools"])

_filetools: FileTools | None = None


def get_filetools() -> FileTools:
    global _filetools
    if _filetools is None:
        from gayb import config

        configured = config.load_settings().get("tools", {}).get("filesystem_root", "")
        root = Path(configured).expanduser() if configured else Path.home() / "GAYB"
        _filetools = FileTools(root, audit=get_runtime().audit)
    return _filetools


class PathRequest(BaseModel):
    path: str
    confirmed: bool = False


class WriteRequest(PathRequest):
    content: str = ""


class CalcRequest(BaseModel):
    expression: str


@router.post("/fs/list")
async def fs_list(request: PathRequest):
    try:
        return {"items": get_filetools().list_dir(request.path)}
    except (FileToolsError, PermissionDenied) as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post("/fs/read")
async def fs_read(request: PathRequest):
    try:
        return get_filetools().read_text(request.path)
    except (FileToolsError, PermissionDenied) as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post("/fs/write")
async def fs_write(request: WriteRequest):
    try:
        return get_filetools().write_text(request.path, request.content, request.confirmed)
    except (FileToolsError, PermissionDenied) as exc:
        status = 403 if isinstance(exc, PermissionDenied) else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@router.post("/fs/mkdir")
async def fs_mkdir(request: PathRequest):
    try:
        return get_filetools().make_dir(request.path, request.confirmed)
    except (FileToolsError, PermissionDenied) as exc:
        status = 403 if isinstance(exc, PermissionDenied) else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@router.post("/fs/delete")
async def fs_delete(request: PathRequest):
    try:
        return get_filetools().delete(request.path, request.confirmed)
    except (FileToolsError, PermissionDenied) as exc:
        status = 403 if isinstance(exc, PermissionDenied) else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@router.post("/fs/search")
async def fs_search(request: PathRequest):
    try:
        return {"matches": get_filetools().search(request.path)}
    except (FileToolsError, PermissionDenied) as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.get("/fs/root")
async def fs_root():
    return {"root": str(get_filetools().root), "user": os.environ.get("USERNAME") or os.environ.get("USER", "")}


@router.post("/calculate")
async def calculate_endpoint(request: CalcRequest):
    try:
        return calculate(request.expression)
    except CalculationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except AccountingError as exc:  # cohérence des erreurs métier
        raise HTTPException(status_code=422, detail=str(exc)) from exc
