/** Fichiers (phase 6) : accès confiné à la zone autorisée, confirmation requise
 *  pour toute opération sensible (écriture, suppression). */

import { useCallback, useEffect, useState } from "react";
import { fsDelete, fsList, fsRead, fsRoot, fsWrite } from "../api/client";

interface Item {
  name: string;
  type: string;
  size: number | null;
}

export function FilesPage() {
  const [root, setRoot] = useState("");
  const [path, setPath] = useState(".");
  const [items, setItems] = useState<Item[]>([]);
  const [content, setContent] = useState<{ path: string; text: string } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const open = useCallback(async (target: string) => {
    setError(null);
    setNotice(null);
    try {
      const result = await fsList(target);
      setItems(result.items);
      setPath(target);
      setContent(null);
    } catch (exc) {
      setError(String(exc));
    }
  }, []);

  useEffect(() => {
    void fsRoot().then((result) => setRoot(result.root)).catch(() => setRoot(""));
    void open(".");
  }, [open]);

  const readFile = async (name: string) => {
    const target = path === "." ? name : `${path}/${name}`;
    try {
      const result = await fsRead(target);
      setContent({ path: target, text: result.text });
    } catch (exc) {
      setError(String(exc));
    }
  };

  const deleteItem = async (name: string) => {
    const target = path === "." ? name : `${path}/${name}`;
    if (!confirm(`Supprimer définitivement « ${target} » ? Cette opération est irréversible.`)) return;
    try {
      await fsDelete(target, true);
      setNotice(`« ${target} » supprimé (journalisé).`);
      await open(path);
    } catch (exc) {
      setError(String(exc));
    }
  };

  const saveEdit = async () => {
    if (!content) return;
    if (!confirm(`Écrire dans « ${content.path} » ?`)) return;
    try {
      await fsWrite(content.path, content.text, true);
      setNotice(`« ${content.path} » enregistré (journalisé).`);
      await open(path);
    } catch (exc) {
      setError(String(exc));
    }
  };

  return (
    <div className="page">
      <div className="panel">
        <h2>Fichiers</h2>
        <p className="muted">
          Zone autorisée : <code>{root || "…"}</code>. Lecture libre ; écriture et suppression
          demandent votre confirmation explicite et sont journalisées dans l'audit.
        </p>
        <div className="row-gap">
          <input
            value={path}
            onChange={(e) => setPath(e.target.value)}
            placeholder="chemin relatif"
            style={{ flex: 1 }}
          />
          <button type="button" className="btn" onClick={() => void open(path || ".")}>
            Ouvrir
          </button>
        </div>
        {error && <p className="chat-error">{error}</p>}
        {notice && <p className="check-ok">{notice}</p>}
        <ul className="conv-list">
          {path !== "." && (
            <li>
              <button type="button" className="link" onClick={() => void open(path.split("/").slice(0, -1).join(".") || ".")}>
                ⬆ dossier parent
              </button>
            </li>
          )}
          {items.map((item) => (
            <li key={item.name}>
              <div className="conv-row">
                <button
                  type="button"
                  className="link"
                  onClick={() => (item.type === "dir" ? void open(path === "." ? item.name : `${path}/${item.name}`) : void readFile(item.name))}
                >
                  {item.type === "dir" ? "📁" : "📄"} {item.name}
                </button>
                <span className="muted">{item.type === "file" ? `${item.size} o` : "dossier"}</span>
                <button type="button" className="btn danger" onClick={() => void deleteItem(item.name)}>
                  Supprimer
                </button>
              </div>
            </li>
          ))}
        </ul>
        {content && (
          <div className="panel">
            <h3>{content.path}</h3>
            <textarea
              value={content.text}
              onChange={(e) => setContent({ ...content, text: e.target.value })}
              rows={14}
              style={{ width: "100%", fontFamily: "monospace" }}
            />
            <button type="button" className="btn primary" onClick={() => void saveEdit()}>
              Enregistrer (confirmation requise)
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
