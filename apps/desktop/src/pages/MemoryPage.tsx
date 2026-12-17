/** Mémoire structurée : consultation, ajout, suppression, recherche, export (Partie 4.3). */

import { useCallback, useEffect, useState } from "react";
import {
  deleteMemory,
  exportMemory,
  listMemory,
  searchMemory,
  upsertMemory,
} from "../api/client";
import type { MemoryEntry } from "../api/types";

const CATEGORIES = [
  "utilisateur",
  "projets",
  "competences",
  "preferences",
  "documents",
  "conversations",
  "taches",
  "actions",
  "connaissances",
];

export function MemoryPage() {
  const [entries, setEntries] = useState<MemoryEntry[]>([]);
  const [category, setCategory] = useState<string>("");
  const [query, setQuery] = useState("");
  const [searchResults, setSearchResults] = useState<{ ref_id: string; text: string; score: number }[] | null>(null);
  const [newEntry, setNewEntry] = useState({ category: "projets", key: "", value: "" });
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const result = await listMemory(category || undefined);
      setEntries(result.memories);
      setSearchResults(null);
    } catch (exc) {
      setError(String(exc));
    }
  }, [category]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const add = async () => {
    if (!newEntry.key.trim() || !newEntry.value.trim()) return;
    try {
      await upsertMemory(newEntry);
      setNewEntry({ ...newEntry, key: "", value: "" });
      await refresh();
    } catch (exc) {
      setError(String(exc));
    }
  };

  const search = async () => {
    if (!query.trim()) return;
    try {
      const result = await searchMemory(query, 8);
      setSearchResults(result.results);
    } catch (exc) {
      setError(String(exc));
    }
  };

  const exportJson = async () => {
    try {
      const data = await exportMemory();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const anchor = document.createElement("a");
      anchor.href = url;
      anchor.download = `gayb-memoire-${new Date().toISOString().slice(0, 10)}.json`;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (exc) {
      setError(String(exc));
    }
  };

  return (
    <div className="page">
      <div className="panel">
        <h2>Mémoire persistante</h2>
        <div className="row-gap">
          <select value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">Toutes catégories</option>
            {CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Recherche sémantique locale…"
          />
          <button type="button" className="btn" onClick={() => void search()}>
            Rechercher
          </button>
          <button type="button" className="btn" onClick={() => void refresh()}>
            Tout afficher
          </button>
          <button type="button" className="btn" onClick={() => void exportJson()}>
            Exporter (JSON)
          </button>
        </div>
        {error && <p className="chat-error">{error}</p>}

        {searchResults && (
          <div className="memory-results">
            <h3>Résultats sémantiques</h3>
            {searchResults.length === 0 && <p className="muted">Aucun souvenir indexé ne correspond.</p>}
            <ul>
              {searchResults.map((result) => (
                <li key={result.ref_id}>
                  <span className="muted">score {result.score}</span> — {result.text}
                </li>
              ))}
            </ul>
          </div>
        )}

        <div className="memory-form">
          <select
            value={newEntry.category}
            onChange={(e) => setNewEntry({ ...newEntry, category: e.target.value })}
          >
            {CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
          <input
            value={newEntry.key}
            onChange={(e) => setNewEntry({ ...newEntry, key: e.target.value })}
            placeholder="Clé (ex. : projet-alpha)"
          />
          <input
            value={newEntry.value}
            onChange={(e) => setNewEntry({ ...newEntry, value: e.target.value })}
            placeholder="Valeur (ex. : refonte du site, échéance mars)"
          />
          <button type="button" className="btn primary" onClick={() => void add()}>
            Mémoriser
          </button>
        </div>

        <ul className="memory-list">
          {entries.map((entry) => (
            <li key={entry.id}>
              <div className="memory-row">
                <span className="chip">{entry.category}</span>
                <strong>{entry.key}</strong>
                <span>{entry.value}</span>
                <span className="muted">{new Date(entry.updated_at).toLocaleString("fr-FR")}</span>
                <button
                  type="button"
                  className="btn danger"
                  onClick={async () => {
                    await deleteMemory(entry.id);
                    await refresh();
                  }}
                >
                  Supprimer
                </button>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
