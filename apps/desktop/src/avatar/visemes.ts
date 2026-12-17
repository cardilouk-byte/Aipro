/**
 * Séquenceur de visèmes (Partie 2.3 du cahier des charges).
 *
 * Convertit un texte en ligne temporelle de visèmes : chaque visème porte une
 * ouverture de mâchoire et une largeur de bouche cibles. La durée tient compte
 * de la ponctuation (pauses) et de la longueur des syllabes graphiques.
 *
 * Limite documentée (phase 4 améliorera) : la synchronisation est dérivée du
 * texte, pas du flux audio. Le contrat (VisemeTimeline) est déjà compatible
 * avec une analyse phonétique temps réel.
 */

export interface Viseme {
  shape: "rest" | "A" | "E" | "I" | "O" | "U" | "M" | "F" | "L";
  openness: number; // ouverture mâchoire 0..1
  width: number; // étirement horizontal 0..1
  start: number; // ms
  duration: number; // ms
}

export interface VisemeTimeline {
  visemes: Viseme[];
  totalDuration: number;
}

const VISEME_TABLE: Record<string, Omit<Viseme, "start" | "duration">> = {
  a: { shape: "A", openness: 0.85, width: 0.6 },
  "à": { shape: "A", openness: 0.85, width: 0.6 },
  "â": { shape: "A", openness: 0.8, width: 0.6 },
  e: { shape: "E", openness: 0.45, width: 0.85 },
  "é": { shape: "E", openness: 0.5, width: 0.85 },
  "è": { shape: "E", openness: 0.5, width: 0.85 },
  "ê": { shape: "E", openness: 0.45, width: 0.8 },
  i: { shape: "I", openness: 0.25, width: 0.9 },
  "î": { shape: "I", openness: 0.25, width: 0.9 },
  o: { shape: "O", openness: 0.75, width: 0.3 },
  "ô": { shape: "O", openness: 0.7, width: 0.3 },
  u: { shape: "U", openness: 0.2, width: 0.25 },
  "ù": { shape: "U", openness: 0.2, width: 0.25 },
  y: { shape: "I", openness: 0.3, width: 0.8 },
  m: { shape: "M", openness: 0.02, width: 0.5 },
  b: { shape: "M", openness: 0.05, width: 0.5 },
  p: { shape: "M", openness: 0.05, width: 0.5 },
  f: { shape: "F", openness: 0.18, width: 0.6 },
  v: { shape: "F", openness: 0.18, width: 0.6 },
  l: { shape: "L", openness: 0.35, width: 0.6 },
  w: { shape: "U", openness: 0.3, width: 0.3 },
};

const BASE_MS = 85;
const PAUSE_MS = 170;
const SENTENCE_PAUSE_MS = 320;

export function textToVisemes(text: string, speed = 1): VisemeTimeline {
  const visemes: Viseme[] = [];
  let cursor = 0;
  const chars = Array.from(text.toLowerCase());
  const push = (v: Omit<Viseme, "start" | "duration">, duration: number) => {
    visemes.push({ ...v, start: cursor, duration });
    cursor += duration;
  };

  let previousWasLetter = false;
  for (const ch of chars) {
    if (ch === " ") {
      push({ shape: "rest", openness: 0.08, width: 0.5 }, PAUSE_MS / speed);
      previousWasLetter = false;
      continue;
    }
    if (/[.!?…:;]/.test(ch)) {
      push({ shape: "rest", openness: 0.08, width: 0.5 }, SENTENCE_PAUSE_MS / speed);
      previousWasLetter = false;
      continue;
    }
    if (/[,.»«"'()\-—]/.test(ch)) {
      continue;
    }
    const viseme = VISEME_TABLE[ch] ?? {
      shape: "E" as const,
      openness: 0.18,
      width: 0.55,
    };
    const duration = (previousWasLetter ? BASE_MS : BASE_MS + 25) / speed;
    push(viseme, duration);
    previousWasLetter = true;
  }

  push({ shape: "rest", openness: 0.05, width: 0.5 }, 120 / speed);
  return { visemes, totalDuration: cursor };
}

/** Échantillonne l'ouverture/largeur cibles à un instant t (ms) de la timeline. */
export function sampleViseme(
  timeline: VisemeTimeline,
  timeMs: number
): { openness: number; width: number } {
  if (timeline.visemes.length === 0 || timeMs >= timeline.totalDuration) {
    return { openness: 0.05, width: 0.5 };
  }
  let current = timeline.visemes[0];
  for (const v of timeline.visemes) {
    if (v.start <= timeMs) current = v;
    else break;
  }
  const local = (timeMs - current.start) / Math.max(current.duration, 1);
  const attack = Math.min(1, local * 4); // montée rapide, tenue, relâchement
  const release = Math.min(1, (1 - local) * 4);
  const envelope = Math.min(attack, release);
  return {
    openness: current.openness * envelope,
    width: 0.5 + (current.width - 0.5) * envelope,
  };
}
