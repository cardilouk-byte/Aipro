"""Tests des outils : calculs sûrs (AST) et accès fichiers fail-closed."""

from __future__ import annotations

import pytest

from gayb.security.permissions import PermissionDenied
from gayb.tools.calculations import CalculationError, calculate
from gayb.tools.filesystem import FileTools, FileToolsError


def test_calculate_basic():
    result = calculate("(2 + 3) * 4")
    assert result["result"] == 20.0


def test_calculate_functions_and_constants():
    assert calculate("sqrt(16)")["result"] == 4.0
    assert calculate("round(pi, 2)")["result"] == 3.14


def test_calculate_rejects_code_injection():
    for payload in ("__import__('os').system('ls')", "().__class__", "open('x')", "lambda: 1"):
        with pytest.raises(CalculationError):
            calculate(payload)


def test_calculate_division_by_zero_is_clear():
    with pytest.raises(CalculationError, match="zéro"):
        calculate("1/0")


@pytest.fixture()
def tools(tmp_path):
    return FileTools(tmp_path / "zone")


def test_filetools_confinement(tools):
    with pytest.raises(FileToolsError, match="hors de la zone"):
        tools.read_text("../../etc/passwd")


def test_filetools_write_requires_confirmation(tools):
    with pytest.raises(PermissionDenied):
        tools.write_text("notes/test.txt", "contenu")
    assert not (tools.root / "notes/test.txt").exists()
    tools.write_text("notes/test.txt", "contenu", confirmed=True)
    assert tools.read_text("notes/test.txt")["text"] == "contenu"


def test_filetools_delete_requires_confirmation(tools):
    tools.write_text("f.txt", "x", confirmed=True)
    with pytest.raises(PermissionDenied):
        tools.delete("f.txt")
    tools.delete("f.txt", confirmed=True)
    assert not (tools.root / "f.txt").exists()


def test_filetools_list_and_search(tools):
    tools.write_text("a/one.txt", "1", confirmed=True)
    tools.write_text("a/two.md", "2", confirmed=True)
    names = {item["name"] for item in tools.list_dir("a")}
    assert names == {"one.txt", "two.md"}
    assert tools.search("*.md") == ["a" + "/" + "two.md"] or tools.search("*.md") == ["a\\two.md"]
