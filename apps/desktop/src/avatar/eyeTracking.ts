/**
 * Suivi du regard (Partie 2.5) : convertit la position du curseur en angles de
 * tête et de yeux, limités à des amplitudes réalistes. Fonctions pures,
 * testables indépendamment de Three.js.
 */

export const HEAD_LIMIT_YAW = 0.5; // rad ≈ 29°
export const HEAD_LIMIT_PITCH = 0.32;
export const EYE_EXTRA_YAW = 0.22;
export const EYE_EXTRA_PITCH = 0.12;

export interface GazeTarget {
  yaw: number; // + = vers la droite de l'écran
  pitch: number; // + = vers le haut
}

export interface GazeAngles {
  headYaw: number;
  headPitch: number;
  eyeYaw: number;
  eyePitch: number;
}

export function pointerToGaze(
  pointerX: number, // 0..1 sur la fenêtre
  pointerY: number, // 0..1 sur la fenêtre
  headScreenX = 0.5, // position de la tête à l'écran (0..1)
  headScreenY = 0.45
): GazeTarget {
  const dx = clamp(pointerX - headScreenX, -1, 1);
  const dy = clamp(pointerY - headScreenY, -1, 1);
  return { yaw: dx, pitch: -dy };
}

export function gazeToAngles(target: GazeTarget, smoothing = 0.7): GazeAngles {
  const eyeShare = 0.35;
  const headYaw = clamp(target.yaw * (1 - eyeShare) * HEAD_LIMIT_YAW, -HEAD_LIMIT_YAW, HEAD_LIMIT_YAW);
  const headPitch = clamp(target.pitch * (1 - eyeShare) * HEAD_LIMIT_PITCH, -HEAD_LIMIT_PITCH, HEAD_LIMIT_PITCH);
  const eyeYaw = clamp(target.yaw * eyeShare * EYE_EXTRA_YAW * 3, -EYE_EXTRA_YAW, EYE_EXTRA_YAW);
  const eyePitch = clamp(target.pitch * eyeShare * EYE_EXTRA_PITCH * 3, -EYE_EXTRA_PITCH, EYE_EXTRA_PITCH);
  return applySmoothing({ headYaw, headPitch, eyeYaw, eyePitch }, smoothing);
}

let previous: GazeAngles = { headYaw: 0, headPitch: 0, eyeYaw: 0, eyePitch: 0 };

export function applySmoothing(next: GazeAngles, smoothing: number): GazeAngles {
  const a = clamp(1 - smoothing, 0.05, 1);
  previous = {
    headYaw: previous.headYaw + (next.headYaw - previous.headYaw) * a,
    headPitch: previous.headPitch + (next.headPitch - previous.headPitch) * a,
    eyeYaw: previous.eyeYaw + (next.eyeYaw - previous.eyeYaw) * a,
    eyePitch: previous.eyePitch + (next.eyePitch - previous.eyePitch) * a,
  };
  return { ...previous };
}

export function resetGaze(): void {
  previous = { headYaw: 0, headPitch: 0, eyeYaw: 0, eyePitch: 0 };
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}
