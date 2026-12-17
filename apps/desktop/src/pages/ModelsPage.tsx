/** Modèles IA : disponibilité réelle par fournisseur, téléchargement local, sélection. */

import { useCallback, useEffect, useState } from "react";
import { listModels, pullModel, selectModel } from "../api/client";
import type { ProviderStatus } from "../api/types";

interface PullProgress {
  status?: string;
  completed?: number;
  total?: number;
  error?: string;
}

export function ModelsPage() {
  const [providers, setProviders] = useState<Record<string, ProviderStatus>>({});
  const [pullName, setPullName] = useState("");
  const [progress, setProgress] = useState<PullProgress | null>(null);
  const [pulling, setPulling] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const result = await listModels();
      setProviders(result.providers);
    } catch (exc) {
      setError(String(exc));
    }
  }, []);

  useEffect(() => {
    void refresh();
    const interval = setInterval(() => void refresh(), 15_000);
    return () => clearInterval(interval);
  }, [refresh]);

  const pull = async () => {
    if (!pullName.trim() || pulling) return;
    setPulling(true);
    setError(null);
    setProgress({ status: "démarrage" });
    try {
      await pullModel(pullName.trim(), (p) => setProgress(p));
      setNotice(`Modèle ${pullName.trim()} disponible localement.`);
      setPullName("");
      await refresh();
    } catch (exc) {
      setError(String(exc));
    } finally {
      setPulling(false);
      setProgress(null);
    }
  };

  const percent =
    progress && progress.total
      ? Math.round(((progress.completed ?? 0) / progress.total) * 100)
      : null;

  return (
    <div className="page">
      <div className="panel">
        <h2>Modèles IA</h2>
        <p className="muted">
          Le mode local est le socle hors ligne. Les fournisseurs cloud ne sont actifs qu'avec une clé
          configurée dans Paramètres.
        </p>
        {error && <p className="chat-error">{error}</p>}
        {notice && <p className="check-ok">{notice}</p>}
        <ul className="check-list">
          {Object.entries(providers).map(([name, status]) => (
            <li key={name} className={status.available ? "check-ok" : "check-bad"}>
              <strong>{name}</strong> ({status.kind}) — {status.available ? "disponible" : "indisponible"}
              <div className="muted">{status.detail}</div>
              {status.available && status.models.length > 0 && (
                <div className="model-chips">
                  {status.models.slice(0, 12).map((model) => (
                    <button
                      key={model}
                      type="button"
                      className="chip clickable"
                      onClick={async () => {
                        await selectModel(name, model);
                        setNotice(`${name} → ${model} sélectionné.`);
                        await refresh();
                      }}
                    >
                      utiliser {model}
                    </button>
                  ))}
                </div>
              )}
            </li>
          ))}
        </ul>
      </div>

      <div className="panel">
        <h2>Télécharger un modèle local (Ollama)</h2>
        <div className="row-gap">
          <input
            value={pullName}
            onChange={(e) => setPullName(e.target.value)}
            placeholder="ex. : qwen2.5:7b, llama3.1:8b, gemma2:2b"
          />
          <button type="button" className="btn primary" onClick={() => void pull()} disabled={pulling}>
            {pulling ? "Téléchargement…" : "Télécharger"}
          </button>
        </div>
        {progress && (
          <div className="progress-block">
            <div className="progress-bar">
              <div className="progress-fill" style={{ width: `${percent ?? 4}%` }} />
            </div>
            <span className="muted">
              {progress.status}
              {percent !== null ? ` · ${percent}%` : ""}
              {progress.error ? ` · ${progress.error}` : ""}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
