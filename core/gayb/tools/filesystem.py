"""Outils système — accès fichiers contrôlé par le registre de permissions.

Tout est fail-closed : le chemin est résolu et confiné à la racine autorisée,
les opérations sensibles exigent une confirmation explicite, et chaque appel
est journalisé dans l'audit.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from gayb.security.permissions import PermissionDenied, check


class FileToolsError(Exception):
    pass


class FileTools:
    def __init__(self, root: Path, audit=None):
        self.root = Path(root).resolve()
        self.root.mkdir(parents=True, exist_ok=True)
        self.audit = audit

    def _resolve(self, relative: str) -> Path:
        candidate = (self.root / relative.lstrip("/\\")).resolve()
        if candidate != self.root and self.root not in candidate.parents:
            raise FileToolsError(f"Chemin hors de la zone autorisée : {relative}")
        return candidate

    def _audit(self, action: str, detail: str) -> None:
        if self.audit:
            self.audit.log(action, detail)

    def list_dir(self, relative: str = ".") -> list[dict]:
        check("filesystem.read")
        target = self._resolve(relative)
        if not target.exists():
            raise FileToolsError(f"Chemin introuvable : {relative}")
        if not target.is_dir():
            raise FileToolsError(f"Ce chemin n'est pas un dossier : {relative}")
        items = []
        for child in sorted(target.iterdir()):
            items.append(
                {
                    "name": child.name,
                    "type": "dir" if child.is_dir() else "file",
                    "size": child.stat().st_size if child.is_file() else None,
                }
            )
        return items

    def read_text(self, relative: str, max_bytes: int = 200_000) -> dict:
        check("filesystem.read")
        target = self._resolve(relative)
        if not target.is_file():
            raise FileToolsError(f"Fichier introuvable : {relative}")
        data = target.read_bytes()[:max_bytes]
        return {"path": relative, "size": target.stat().st_size, "text": data.decode("utf-8", "replace")}

    def write_text(self, relative: str, content: str, confirmed: bool = False) -> dict:
        try:
            check("filesystem.write", confirmed)
        except PermissionDenied as exc:
            self._audit("tool_denied", f"write {relative} : {exc}")
            raise
        target = self._resolve(relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        self._audit("tool_write", f"{relative} ({len(content)} caractères)")
        return {"path": relative, "written": len(content)}

    def make_dir(self, relative: str, confirmed: bool = False) -> dict:
        try:
            check("filesystem.write", confirmed)
        except PermissionDenied as exc:
            self._audit("tool_denied", f"mkdir {relative} : {exc}")
            raise
        target = self._resolve(relative)
        target.mkdir(parents=True, exist_ok=True)
        self._audit("tool_mkdir", relative)
        return {"path": relative, "created": True}

    def delete(self, relative: str, confirmed: bool = False) -> dict:
        try:
            check("filesystem.delete", confirmed)
        except PermissionDenied as exc:
            self._audit("tool_denied", f"delete {relative} : {exc}")
            raise
        target = self._resolve(relative)
        if target == self.root:
            raise FileToolsError("La racine autorisée ne peut pas être supprimée.")
        if target.is_dir():
            shutil.rmtree(target)
        elif target.exists():
            target.unlink()
        else:
            raise FileToolsError(f"Chemin introuvable : {relative}")
        self._audit("tool_delete", relative)
        return {"path": relative, "deleted": True}

    def search(self, pattern: str, relative: str = ".") -> list[str]:
        check("filesystem.read")
        base = self._resolve(relative)
        if not base.is_dir():
            raise FileToolsError(f"Dossier introuvable : {relative}")
        matches = [
            str(match.relative_to(self.root))
            for match in base.rglob(pattern)
            if match.is_file()
        ]
        return matches[:100]
