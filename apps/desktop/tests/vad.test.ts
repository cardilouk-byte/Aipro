/** Tests du VAD (détection de fin de parole, exigence 5.4). */

import { describe, expect, it } from "vitest";
import { computeRms, endOfSpeechDetected, hasSpeech } from "../src/audio/vad";

describe("hasSpeech", () => {
  it("détecte la parole dans l'historique", () => {
    expect(hasSpeech([0.01, 0.02, 0.1, 0.01], 0.045, 0)).toBe(true);
    expect(hasSpeech([0.01, 0.02, 0.01], 0.045, 0)).toBe(false);
  });

  it("ignore la parole avant le début de l'énoncé", () => {
    expect(hasSpeech([0.2, 0.01, 0.01], 0.045, 1)).toBe(false);
  });
});

describe("endOfSpeechDetected", () => {
  it("clôt l'énoncé après une pause prolongée", () => {
    const history = [0.2, 0.15, 0.18, ...Array(12).fill(0.005)];
    expect(endOfSpeechDetected(history, { threshold: 0.045, hangoverFrames: 12, startFrame: 0 })).toBe(true);
  });

  it("ne clôt pas pendant la parole", () => {
    const history = [0.2, 0.15, 0.18, 0.02, 0.02, 0.02];
    expect(endOfSpeechDetected(history, { threshold: 0.045, hangoverFrames: 12, startFrame: 0 })).toBe(false);
  });

  it("ne clôt jamais un silence continu (rien à transcrire)", () => {
    const history = Array(30).fill(0.005);
    expect(endOfSpeechDetected(history, { threshold: 0.045, hangoverFrames: 12, startFrame: 0 })).toBe(false);
  });

  it("attend assez d'historique (hangover)", () => {
    expect(endOfSpeechDetected([0.2, 0.01, 0.01], { hangoverFrames: 12, startFrame: 0 })).toBe(false);
  });
});

describe("computeRms", () => {
  it("mesure l'amplitude réelle", () => {
    expect(computeRms(new Float32Array(512))).toBe(0);
    const loud = new Float32Array(512).fill(1);
    expect(computeRms(loud)).toBeCloseTo(1);
    const mid = new Float32Array(512).fill(0.1);
    expect(computeRms(mid)).toBeCloseTo(0.1);
  });
});
