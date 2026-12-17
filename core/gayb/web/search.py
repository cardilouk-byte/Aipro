"""Recherche Internet (Partie 9) : résultats réels avec sources explicites.

Moteur sans clé : DuckDuckGo (endpoint HTML). Les résultats sont horodatés,
les sources toujours restituées, et l'orchestrateur distingue explicitement
connaissances internes / documents / résultats de recherche (exigence 9).
"""

from __future__ import annotations

import html
import re
from datetime import datetime, timezone

import httpx


class WebError(Exception):
    pass


_HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; GAYB-AI/0.1; personal assistant)",
}
_RESULT_PATTERN = re.compile(
    r'<a[^>]+class="result__a"[^>]+href="(?P<url>[^"]+)"[^>]*>(?P<title>.*?)</a>.*?'
    r'class="result__snippet"[^>]*>(?P<snippet>.*?)</(?:a|td)>',
    re.DOTALL,
)
_TAG_PATTERN = re.compile(r"<[^>]+>")


def _clean(raw: str) -> str:
    text = _TAG_PATTERN.sub("", raw)
    return html.unescape(text).strip()


class WebSearch:
    def __init__(self, timeout: float = 8.0):
        self.timeout = timeout

    async def search(self, query: str, max_results: int = 5) -> dict:
        if not query.strip():
            raise WebError("Requête vide.")
        params = {"q": query, "kl": "fr-fr"}
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=_HEADERS, follow_redirects=True) as client:
                resp = await client.get("https://html.duckduckgo.com/html/", params=params)
                resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise WebError(
                f"Recherche Internet indisponible : {exc}",
                "Sans Internet, GAYB répond uniquement depuis ses connaissances internes "
                "et ses documents locaux — il le signale alors explicitement.",
            ) from exc
        results = []
        for match in _RESULT_PATTERN.finditer(resp.text):
            url = html.unescape(match.group("url"))
            if url.startswith("//duckduckgo.com/l/?uddg="):
                inner = re.search(r"uddg=([^&]+)", url)
                if inner:
                    from urllib.parse import unquote

                    url = unquote(inner.group(1))
            results.append(
                {
                    "title": _clean(match.group("title"))[:200],
                    "url": url,
                    "snippet": _clean(match.group("snippet"))[:400],
                }
            )
            if len(results) >= max_results:
                break
        return {
            "query": query,
            "searched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "results": results,
            "note": "Résultats de recherche tiers : vérifiez leur date et leur source.",
        }

    async def fetch_page(self, url: str, max_chars: int = 8000) -> dict:
        if not url.startswith(("http://", "https://")):
            raise WebError("URL invalide : http(s) requis.")
        try:
            async with httpx.AsyncClient(timeout=self.timeout, headers=_HEADERS, follow_redirects=True) as client:
                resp = await client.get(url)
                resp.raise_for_status()
        except httpx.HTTPError as exc:
            raise WebError(f"Page inaccessible : {exc}") from exc
        content_type = resp.headers.get("content-type", "")
        if "text/html" not in content_type and "text/plain" not in content_type:
            return {
                "url": url,
                "content_type": content_type,
                "text": f"[Contenu non textuel : {content_type}]",
                "truncated": False,
            }
        text = _clean(resp.text)
        return {
            "url": url,
            "status": resp.status_code,
            "content_type": content_type,
            "text": text[:max_chars],
            "truncated": len(text) > max_chars,
        }
