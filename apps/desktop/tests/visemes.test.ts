/** Tests du séquenceur de visèmes (exigence 2.3 : synchronisation crédible). */

import { describe, expect, it } from "vitest";
import { sampleViseme, textToVisemes } from "../src/avatar/visemes";

describe("textToVisemes", () => {
  it("génère une timeline non vide avec un repos final", () => {
    const timeline = textToVisemes("Bonjour");
    expect(timeline.visemes.length).toBeGreaterThan(4);
    expect(timeline.visemes[timeline.visemes.length - 1].shape).toBe("rest");
  });

  it("insère une pause plus longue après une phrase", () => {
    const timeline = textToVisemes("Bonjour. Ça va ?");
    const pauses = timeline.visemes.filter((v) => v.shape === "rest" && v.duration >= 300);
    expect(pauses.length).toBeGreaterThanOrEqual(2);
  });

  it("ferme la bouche sur les consonnes bilabiales (m, b, p)", () => {
    const timeline = textToVisemes("mamababa");
    const bilabials = timeline.visemes.filter((v) => v.shape === "M");
    expect(bilabials.length).toBe(4);
    for (const viseme of bilabials) expect(viseme.openness).toBeLessThanOrEqual(0.06);
  });

  it("accélère avec le paramètre speed", () => {
    const normal = textToVisemes("bonjour", 1);
    const fast = textToVisemes("bonjour", 2);
    expect(fast.totalDuration).toBeLessThan(normal.totalDuration);
  });
});

describe("sampleViseme", () => {
  const timeline = textToVisemes("a");

  it("commence fermé, atteint l'ouverture, puis se referme", () => {
    const atStart = sampleViseme(timeline, 0);
    const mid = sampleViseme(timeline, timeline.visemes[0].duration / 2);
    const after = sampleViseme(timeline, timeline.totalDuration + 10);
    expect(atStart.openness).toBeLessThan(mid.openness);
    expect(mid.openness).toBeGreaterThan(0.5);
    expect(after.openness).toBeLessThan(0.1);
  });

  it("reste dans des bornes physiques", () => {
    for (let t = 0; t < timeline.totalDuration + 50; t += 10) {
      const sample = sampleViseme(timeline, t);
      expect(sample.openness).toBeGreaterThanOrEqual(0);
      expect(sample.openness).toBeLessThanOrEqual(1);
      expect(sample.width).toBeGreaterThanOrEqual(0);
      expect(sample.width).toBeLessThanOrEqual(1);
    }
  });
});
