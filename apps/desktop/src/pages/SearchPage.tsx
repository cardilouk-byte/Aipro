/** Recherche Internet (phase 7) : résultats réels, sources toujours affichées. */

import { useState } from "react";
import { webFetch, webSearch } from "../api/client";

interface SearchResult {
  title: string;
  url: string;
  snippet: string;
}

export function SearchPage() {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResult[] | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [pageText, setPageText] = useState<{ url: string; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const search = async () => {
    if (!query.trim() || busy) return;
    setBusy(true);
    setError(null);
    setPageText(null);
    try {
      const result = await webSearch(query.trim());
      setResults(result.results);
      setNote(result.note);
    } catch (exc) {
      setError(String(exc));
    } finally {
      setBusy(false);
    }
  };

  const openPage = async (url: string) => {
    setBusy(true);
    setError(null);
    try {
      const page = await webFetch(url);
      setPageText({ url, text: page.text });
    } catch (exc) {
      setError(String(exc));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      <div className="panel">
        <h2>Recherche Internet</h2>
        <div className="row-gap">
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && void search()}
            placeholder="Rechercher une information récente…"
            style={{ flex: 1 }}
          />
          <button type="button" className="btn primary" onClick={() => void search()} disabled={busy}>
            {busy ? "…" : "Rechercher"}
          </button>
        </div>
        {error && <p className="chat-error">{error}</p>}
        {note && <p className="muted">{note}</p>}
        {results && results.length === 0 && <p className="muted">Aucun résultat exploitable.</p>}
        <ul className="search-results">
          {results?.map((result) => (
            <li key={result.url}>
              <button type="button" className="link" onClick={() => void openPage(result.url)}>
                {result.title}
              </button>
              <div className="muted">{result.url}</div>
              <div>{result.snippet}</div>
            </li>
          ))}
        </ul>
        {pageText && (
          <div className="panel page-text">
            <h3>Lecture : {pageText.url}</h3>
            <pre>{pageText.text}</pre>
          </div>
        )}
      </div>
    </div>
  );
}
