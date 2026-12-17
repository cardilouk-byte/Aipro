/** Barre d'état : cerveau IA, mode (local/cloud), connexion CORE. */

import type { AvatarUiState, Health } from "../api/types";

interface StatusBarProps {
  avatarState: AvatarUiState;
  health: Health | null;
  coreOnline: boolean;
}

const STATE_LABEL: Record<AvatarUiState, string> = {
  idle: "Prêt",
  listening: "Écoute",
  thinking: "Réflexion",
  speaking: "Parole",
  analyzing: "Analyse",
  observing: "Observation",
  searching: "Recherche",
  working: "Travail",
  warning: "Avertissement",
  error: "Erreur",
  success: "Succès",
  sleep: "Veille",
};

const MODE_LABEL: Record<Health["mode"], string> = {
  local: "Mode local (hors ligne)",
  cloud: "Mode cloud",
  none: "Aucun moteur IA",
};

export function StatusBar({ avatarState, health, coreOnline }: StatusBarProps) {
  return (
    <div className="status-bar">
      <span className="chip state-chip">
        <span className={`dot state-${avatarState}`} /> Cerveau IA : {STATE_LABEL[avatarState]}
      </span>
      <span className="chip">
        <span className={`dot ${health ? (health.mode === "none" ? "dot-warn" : "dot-ok") : "dot-err"}`} />
        {health ? MODE_LABEL[health.mode] : "GAYB CORE injoignable"}
      </span>
      <span className="chip">
        <span className={`dot ${coreOnline ? "dot-ok" : "dot-err"}`} />
        {coreOnline ? "CORE connecté" : "CORE hors service"}
      </span>
      <span className="chip muted">v{health?.version ?? "?"}</span>
    </div>
  );
}
