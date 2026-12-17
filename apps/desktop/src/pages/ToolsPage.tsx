/** Outils informatiques : calculatrice exacte (moteur AST du CORE) et état des backends. */

import { useEffect, useState } from "react";
import { calculateExpression, voiceStatus, visionStatus } from "../api/client";

interface HistoryItem {
  expression: string;
  result: string;
}

export function ToolsPage() {
  const [expression, setExpression] = useState("");
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [voice, setVoice] = useState<{ stt: boolean; tts: boolean } | null>(null);
  const [vision, setVision] = useState<{ available: boolean; model: string | null } | null>(null);

  useEffect(() => {
    void voiceStatus().then((status) => setVoice({ stt: status.stt.available, tts: status.tts.available })).catch(() => setVoice({ stt: false, tts: false }));
    void visionStatus().then(setVision).catch(() => setVision(null));
  }, []);

  const compute = async () => {
    if (!expression.trim()) return;
    setError(null);
    try {
      const result = await calculateExpression(expression.trim());
      setHistory((prev) => [{ expression: result.expression, result: result.result_str }, ...prev].slice(0, 20));
      setExpression("");
    } catch (exc) {
      const message = String(exc);
      try {
        const parsed = JSON.parse(message.replace(/^.*?(\{.*\})$/, "$1"));
        setError(parsed.detail ?? message);
      } catch {
        setError(message);
      }
    }
  };

  return (
    <div className="page">
      <div className="panel">
        <h2>Calculatrice (moteur exact du CORE)</h2>
        <p className="muted">
          Opérateurs + − × ÷ % ** //, parenthèses, constantes pi/e/tau, fonctions sqrt, sin, cos, log,
          round, fact… Aucune exécution de code arbitraire (évaluateur AST restreint).
        </p>
        <div className="row-gap">
          <input
            value={expression}
            onChange={(e) => setExpression(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && void compute()}
            placeholder="ex. : (1 + 0.15) * 2500 ou sqrt(2*pi*15)"
            style={{ flex: 1 }}
          />
          <button type="button" className="btn primary" onClick={() => void compute()}>
            Calculer
          </button>
        </div>
        {error && <p className="chat-error">{error}</p>}
        <ul className="search-results">
          {history.map((item, index) => (
            <li key={index}>
              <code>{item.expression}</code> = <strong>{item.result}</strong>
            </li>
          ))}
        </ul>
      </div>
      <div className="panel">
        <h2>État des moteurs spécialisés</h2>
        <ul className="check-list">
          <li className={voice?.stt ? "check-ok" : "check-bad"}>
            <strong>Reconnaissance vocale (STT)</strong> —{" "}
            {voice?.stt ? "faster-whisper disponible" : "non installé : pip install faster-whisper"}
          </li>
          <li className={voice?.tts ? "check-ok" : "check-bad"}>
            <strong>Synthèse vocale (TTS)</strong> —{" "}
            {voice?.tts ? "pyttsx3 disponible" : "non installé : pip install pyttsx3"}
          </li>
          <li className={vision?.available ? "check-ok" : "check-bad"}>
            <strong>Vision</strong> —{" "}
            {vision?.available ? `modèle ${vision.model} prêt` : "aucun modèle de vision installé (voir page Modèles IA)"}
          </li>
        </ul>
      </div>
    </div>
  );
}
