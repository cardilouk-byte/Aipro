"""Tests de la recherche Internet (Partie 9 : sources explicites)."""

from __future__ import annotations

import pytest

from gayb.web.search import WebError, WebSearch


@pytest.mark.anyio
async def test_search_rejects_empty_query():
    with pytest.raises(WebError, match="vide"):
        await WebSearch().search("   ")


@pytest.mark.anyio
async def test_fetch_rejects_non_http():
    with pytest.raises(WebError, match="http"):
        await WebSearch().fetch_page("file:///etc/passwd")


@pytest.mark.anyio
async def test_search_live_or_clear_failure():
    """Si le sandbox a Internet : résultats avec sources. Sinon : erreur explicite."""
    try:
        result = await WebSearch(timeout=6).search("Django framework", 3)
    except WebError as exc:
        assert "indisponible" in str(exc)
        return
    assert isinstance(result["results"], list)
    assert result["note"]
    for item in result["results"]:
        assert item["url"].startswith("http")
        assert item["title"]
