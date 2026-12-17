/** Détection de fin de parole (VAD pur, testable) — exigence 5.1/5.4. */

export interface VadOptions {
  /** Seuil RMS (0..1) au-dessus duquel on considère qu'il y a parole. */
  threshold?: number;
  /** Nombre de frames silencieuses consécutives pour clore l'énoncé. */
  hangoverFrames?: number;
  /** Frame (index) où l'écoute de l'énoncé a commencé. */
  startFrame?: number;
}

const DEFAULT_THRESHOLD = 0.045;
const DEFAULT_HANGOVER = 12; // 12 × 100 ms ≈ 1,2 s de silence

export function isSpeechFrame(rms: number, threshold: number): boolean {
  return rms >= threshold;
}

/** Au moins une frame de parole depuis `startFrame` ? */
export function hasSpeech(rmsHistory: number[], threshold: number, startFrame: number): boolean {
  for (let i = Math.max(startFrame, 0); i < rmsHistory.length; i++) {
    if (isSpeechFrame(rmsHistory[i], threshold)) return true;
  }
  return false;
}

/**
 * La parole est-elle terminée ? Vrai si du parole a eu lieu depuis
 * `startFrame` et que les `hangoverFrames` dernières frames sont silencieuses.
 */
export function endOfSpeechDetected(
  rmsHistory: number[],
  options: VadOptions = {}
): boolean {
  const threshold = options.threshold ?? DEFAULT_THRESHOLD;
  const hangover = options.hangoverFrames ?? DEFAULT_HANGOVER;
  const startFrame = Math.max(options.startFrame ?? 0, 0);
  if (rmsHistory.length < hangover) return false;
  if (!hasSpeech(rmsHistory, threshold, startFrame)) return false;
  for (let i = rmsHistory.length - hangover; i < rmsHistory.length; i++) {
    if (isSpeechFrame(rmsHistory[i], threshold)) return false;
  }
  return true;
}

export function computeRms(samples: Float32Array): number {
  if (samples.length === 0) return 0;
  let sum = 0;
  for (let i = 0; i < samples.length; i++) sum += samples[i] * samples[i];
  return Math.sqrt(sum / samples.length);
}

export const VAD_DEFAULTS = { threshold: DEFAULT_THRESHOLD, hangover: DEFAULT_HANGOVER };
