/** Paramètres : fournisseurs, routage. Les clés sont masquées côté serveur. */

import { useEffect, useState } from "react";
import { getSettings, updateSettings } from "../api/client";
import type { GaybSettings } from "../api/types";

export function SettingsPage() {
  const [settings, setSettings] = useState<GaybSettings | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void (async () => {
      try {
        setSettings(await getSettings());
      } catch (exc) {
        setError(String(exc));
      }
    })();
  }, []);

  if (!settings) {
    return (
      <div className="page">
        <div className="panel">{error ? <p className="chat-error">{error}</p> : "Chargement…"}</div>
      </div>
    );
  }

  const save = async () => {
    try {
      const saved = await updateSettings(settings);
      setSettings(saved);
      setNotice("Paramètres enregistrés. Ils prennent effet immédiatement.");
    } catch (exc) {
      setError(String(exc));
    }
  };

  const patchProvider = (name: string, key: string, value: string) => {
    setSettings({
      ...settings,
      providers: { ...settings.providers, [name]: { ...settings.providers[name], [key]: value } },
    });
  };

  return (
    <div className="page">
      <div className="panel">
        <h2>Fournisseurs IA</h2>
        <p className="muted">
          Une clé masquée (« … ») signifie qu'une clé est déjà enregistrée : ne remplissez le champ que
          pour la remplacer. Les clés restent dans le dossier local de GAYB (jamais transmises à un tiers
          autre que le fournisseur concerné).
        </p>
        <table className="settings-table">
          <tbody>
            <tr>
              <td>Ollama — URL locale</td>
              <td>
                <input
                  value={settings.providers.ollama?.base_url ?? ""}
                  onChange={(e) => patchProvider("ollama", "base_url", e.target.value)}
                />
              </td>
            </tr>
            <tr>
              <td>Ollama — modèle de chat</td>
              <td>
                <input
                  value={settings.providers.ollama?.chat_model ?? ""}
                  onChange={(e) => patchProvider("ollama", "chat_model", e.target.value)}
                />
              </td>
            </tr>
            <tr>
              <td>Ollama — modèle d'embedding (optionnel)</td>
              <td>
                <input
                  value={settings.providers.ollama?.embedding_model ?? ""}
                  onChange={(e) => patchProvider("ollama", "embedding_model", e.target.value)}
                />
              </td>
            </tr>
            {(["gemini", "anthropic", "groq"] as const).map((name) => (
              <tr key={name}>
                <td>
                  {name} — clé API <span className="muted">(modèle : {settings.providers[name]?.model ?? ""})</span>
                </td>
                <td>
                  <input
                    type="password"
                    placeholder="laisser vide pour conserver"
                    value={(settings.providers[name]?.api_key ?? "") === "…" ? "" : settings.providers[name]?.api_key ?? ""}
                    onChange={(e) => patchProvider(name, "api_key", e.target.value)}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel">
        <h2>Routage</h2>
        <label className="row-gap">
          <input
            type="checkbox"
            checked={settings.routing.prefer_local}
            onChange={(e) =>
              setSettings({ ...settings, routing: { ...settings.routing, prefer_local: e.target.checked } })
            }
          />
          Privilégier le mode local (offline-first)
        </label>
        <label className="row-gap">
          Messages de contexte maximum :
          <input
            type="number"
            min={4}
            max={64}
            value={settings.routing.max_context_messages}
            onChange={(e) =>
              setSettings({
                ...settings,
                routing: { ...settings.routing, max_context_messages: Number(e.target.value) },
              })
            }
          />
        </label>
      </div>

      <div className="row-gap">
        <button type="button" className="btn primary" onClick={() => void save()}>
          Enregistrer
        </button>
        {notice && <span className="check-ok">{notice}</span>}
        {error && <span className="chat-error">{error}</span>}
      </div>
    </div>
  );
}
