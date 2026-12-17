/** Vision (phase 5) : caméra sur autorisation explicite, indicateur visible,
 *  analyse d'image réelle par modèle local. Aucun envoi automatique. */

import { useEffect, useRef, useState } from "react";
import { visionAnalyze, visionStatus } from "../api/client";
import { useApp } from "../state/appState";

export function VisionPage() {
  const { dispatch } = useApp();
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const [cameraOn, setCameraOn] = useState(false);
  const [status, setStatus] = useState<{ available: boolean; model: string | null; remedy: string } | null>(null);
  const [question, setQuestion] = useState("Qu'est-ce que tu vois ? Décris la scène.");
  const [analysis, setAnalysis] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<{ message: string; remedy?: string } | null>(null);

  useEffect(() => {
    void visionStatus().then(setStatus).catch((exc) => setError({ message: String(exc) }));
    return () => {
      streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  const toggleCamera = async () => {
    if (cameraOn) {
      streamRef.current?.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
      setCameraOn(false);
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setCameraOn(true);
    } catch {
      setError({ message: "Accès caméra refusé ou indisponible.", remedy: "Autorisez la caméra pour GAYB AI." });
    }
  };

  const captureAndAnalyze = async () => {
    const video = videoRef.current;
    if (!video || !cameraOn || busy) return;
    setBusy(true);
    setError(null);
    setAnalysis(null);
    dispatch({ type: "setAvatarState", state: "observing" });
    try {
      const canvas = document.createElement("canvas");
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      canvas.getContext("2d")?.drawImage(video, 0, 0);
      const dataUrl = canvas.toDataURL("image/jpeg", 0.85);
      const imageBase64 = dataUrl.slice(dataUrl.indexOf(",") + 1);
      const result = await visionAnalyze(imageBase64, question);
      setAnalysis(result.analysis);
      dispatch({ type: "setAvatarState", state: "success" });
    } catch (exc) {
      try {
        const parsed = JSON.parse(String(exc).replace(/^.*?(\{.*\})$/, "$1"));
        setError(parsed.detail ?? { message: String(exc) });
      } catch {
        setError({ message: String(exc) });
      }
      dispatch({ type: "setAvatarState", state: "error" });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="page">
      <div className="panel">
        <h2>Vision</h2>
        <p className="muted">
          La caméra ne s'active que sur votre action, avec un indicateur visible. Les images ne sont
          jamais enregistrées et l'analyse exige un modèle de vision local installé (aucune simulation,
          aucun envoi cloud automatique).
        </p>
        {status && !status.available && (
          <p className="chat-error">Analyse indisponible : {status.remedy}</p>
        )}
        {status?.available && (
          <p className="check-ok">Modèle de vision prêt : {status.model}</p>
        )}
        <div className="row-gap">
          <button type="button" className="btn primary" onClick={() => void toggleCamera()}>
            {cameraOn ? "Désactiver la caméra" : "Activer la caméra"}
          </button>
          <span className={`chip ${cameraOn ? "camera-live" : ""}`}>
            <span className={`dot ${cameraOn ? "dot-err" : ""}`} /> {cameraOn ? "CAMÉRA ACTIVE" : "Caméra arrêtée"}
          </span>
        </div>
        <div className="vision-layout">
          <div className="vision-video">
            <video ref={videoRef} muted playsInline className={cameraOn ? "" : "video-off"} />
            {!cameraOn && <p className="muted center">Caméra désactivée</p>}
          </div>
          <div className="vision-side">
            <textarea
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              rows={3}
              placeholder="Que voulez-vous savoir sur l'image ?"
            />
            <button
              type="button"
              className="btn primary"
              onClick={() => void captureAndAnalyze()}
              disabled={!cameraOn || busy || (status ? !status.available : false)}
            >
              {busy ? "Analyse…" : "Capturer et analyser"}
            </button>
            {error && (
              <div className="chat-error">
                {error.message}
                {error.remedy && <p>{error.remedy}</p>}
              </div>
            )}
            {analysis && <div className="bubble assistant"><div className="bubble-content">{analysis}</div></div>}
          </div>
        </div>
      </div>
    </div>
  );
}
