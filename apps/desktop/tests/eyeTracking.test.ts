/** Tests du suivi du regard (exigence 2.5 : angles limités, décalage naturel). */

import { describe, expect, it } from "vitest";
import {
  EYE_EXTRA_YAW,
  HEAD_LIMIT_YAW,
  gazeToAngles,
  pointerToGaze,
  resetGaze,
} from "../src/avatar/eyeTracking";

describe("pointerToGaze", () => {
  it("centre le regard quand le curseur est sur la tête", () => {
    const target = pointerToGaze(0.5, 0.45);
    expect(target.yaw).toBeCloseTo(0);
    expect(target.pitch).toBeCloseTo(0);
  });

  it("oriente le regard vers la droite et le haut", () => {
    const target = pointerToGaze(1, 0);
    expect(target.yaw).toBeGreaterThan(0);
    expect(target.pitch).toBeGreaterThan(0);
  });
});

describe("gazeToAngles", () => {
  it("respecte les limites d'angle de la tête", () => {
    resetGaze();
    const angles = gazeToAngles({ yaw: 1, pitch: 1 });
    expect(Math.abs(angles.headYaw)).toBeLessThanOrEqual(HEAD_LIMIT_YAW + 1e-9);
    expect(Math.abs(angles.headPitch)).toBeLessThanOrEqual(0.32 + 1e-9);
  });

  it("attribue une part du mouvement aux yeux", () => {
    resetGaze();
    const angles = gazeToAngles({ yaw: 0.6, pitch: 0 });
    expect(Math.abs(angles.eyeYaw)).toBeGreaterThan(0.01);
    expect(Math.abs(angles.eyeYaw)).toBeLessThanOrEqual(EYE_EXTRA_YAW + 1e-9);
  });

  it("amortit le mouvement entre deux appels (décalage naturel)", () => {
    resetGaze();
    const first = gazeToAngles({ yaw: 1, pitch: 0 }, 0.7);
    const second = gazeToAngles({ yaw: 1, pitch: 0 }, 0.7);
    expect(second.headYaw).toBeGreaterThan(first.headYaw);
    expect(second.headYaw).toBeLessThanOrEqual(HEAD_LIMIT_YAW);
  });
});
