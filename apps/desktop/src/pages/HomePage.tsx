/** Accueil : avatar central, état du système, accès direct au diagnostic. */

import { useEffect, useState } from "react";
import { getDiagnostics } from "../api/client";
import type { DiagnosticsReport } from "../api/types";
import { AvatarCanvas } from "../components/AvatarCanvas";
import { StatusBar } from "../components/StatusBar";
import { useApp } from "../state/appState";

export function HomePage({ onNavigate }: { onNavigate: (page: string) => void }) {
  const { state } = useApp();
  const [diagnostics, setDiagnostics] = useState<DiagnosticsReport | null>(null);
  const [loading, setLoading] = useState(false);
  const [failure, setFailure] = useState<string | null>(null);

  const runDiagnostics = async () => {
    setLoading(true);
    setFailure(null);
    try {
      setDiagnostics(await getDiagnostics());
    } catch (exc) {
      setFailure(String(exc));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void runDiagnostics();
  }, []);

  return (
    <div className="page">
      <StatusBar avatarState={state.avatarState} health={state.health} coreOnline={state.coreOnline} />
      <div className="home-layout">
        <div className="home-avatar">
          <AvatarCanvas state={state.avatarState} height="460px" />
          <p className="home-hint">GAYB suit votre curseur du regard. Cliquez sur lui pour un contact visuel direct.</p>
        </div>
        <div className="home-side">
          <div className="panel">
            <h2>Diagnostic système</h2>
            <button type="button" className="btn" onClick={() => void runDiagnostics()} disabled={loading}>
              {loading ? "Vérification…" : "Relancer le diagnostic"}
            </button>
            {failure && <p className="chat-error">{failure}</p>}
            {diagnostics && (
              <ul className="check-list">
                {diagnostics.checks.map((check) => (
                  <li key={check.name} className={check.ok ? "check-ok" : "check-bad"}>
                    <strong>{check.name}</strong> — {check.detail}
                    {check.remedy && <em className="remedy">{check.remedy}</em>}
                  </li>
                ))}
              </ul>
            )}
          </div>
          <div className="panel">
            <h2>Accès rapide</h2>
            <div className="row-gap">
              <button type="button" className="btn primary" onClick={() => onNavigate("assistant")}>
                Parler à GAYB
              </button>
              <button type="button" className="btn" onClick={() => onNavigate("models")}>
                Gérer les modèles IA
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
