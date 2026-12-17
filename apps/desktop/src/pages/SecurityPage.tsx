/** Sécurité : journal d'audit réel des actions importantes (Partie 14). */

import { useCallback, useEffect, useState } from "react";
import { getAudit } from "../api/client";
import type { AuditEntry } from "../api/types";

const PERMISSIONS_DOC: { capability: string; risk: string; confirmation: string }[] = [
  { capability: "filesystem.read", risk: "sans danger", confirmation: "non" },
  { capability: "filesystem.write", risk: "sensible", confirmation: "oui" },
  { capability: "filesystem.delete", risk: "dangereux", confirmation: "oui" },
  { capability: "app.launch", risk: "sensible", confirmation: "oui" },
  { capability: "system.settings", risk: "dangereux", confirmation: "oui" },
  { capability: "network.request", risk: "sensible", confirmation: "oui" },
  { capability: "camera.read", risk: "sensible", confirmation: "oui" },
  { capability: "microphone.read", risk: "sensible", confirmation: "oui" },
];

export function SecurityPage() {
  const [entries, setEntries] = useState<AuditEntry[]>([]);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const result = await getAudit(200);
      setEntries(result.entries);
    } catch (exc) {
      setError(String(exc));
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  return (
    <div className="page">
      <div className="panel">
        <h2>Journal d'audit</h2>
        <p className="muted">
          Toute action importante (génération, modification de mémoire, modification de paramètres,
          sélection de modèle) est enregistrée localement.
        </p>
        <button type="button" className="btn" onClick={() => void refresh()}>
          Rafraîchir
        </button>
        {error && <p className="chat-error">{error}</p>}
        <table className="audit-table">
          <thead>
            <tr>
              <th>Date</th>
              <th>Action</th>
              <th>Détail</th>
            </tr>
          </thead>
          <tbody>
            {entries.map((entry) => (
              <tr key={entry.id}>
                <td>{new Date(entry.created_at).toLocaleString("fr-FR")}</td>
                <td>{entry.action}</td>
                <td>{entry.detail}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel">
        <h2>Registre des permissions (contrat de la phase Outils)</h2>
        <p className="muted">
          Ces capacités seront consommées par le GAYB ACTION ENGINE. Le principe est fail-closed :
          toute opération sensible exige une confirmation explicite, et une capacité inconnue est refusée.
        </p>
        <table className="audit-table">
          <thead>
            <tr>
              <th>Capacité</th>
              <th>Risque</th>
              <th>Confirmation requise</th>
            </tr>
          </thead>
          <tbody>
            {PERMISSIONS_DOC.map((permission) => (
              <tr key={permission.capability}>
                <td>{permission.capability}</td>
                <td>{permission.risk}</td>
                <td>{permission.confirmation}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
