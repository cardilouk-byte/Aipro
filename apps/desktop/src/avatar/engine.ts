/**
 * AvatarEngine (Parties 2.2, 2.4, 2.6) : boucle de rendu Three.js, machine à
 * états visuels, clignement, mouvement de tête, suivi du regard, visèmes.
 *
 * Tous les mouvements passent par des interpolations amorties : aucune
 * répétition mécanique brute, aucune image statique, aucune boucle vidéo.
 */

import * as THREE from "three";
import { buildRobotHead, type RobotRig } from "./robotHead";
import { sampleViseme, textToVisemes, type VisemeTimeline } from "./visemes";
import { gazeToAngles, pointerToGaze, resetGaze, type GazeTarget } from "./eyeTracking";

export type AvatarState =
  | "idle"
  | "listening"
  | "thinking"
  | "speaking"
  | "analyzing"
  | "observing"
  | "searching"
  | "working"
  | "warning"
  | "error"
  | "success"
  | "sleep";

export const STATE_ACCENT: Record<AvatarState, number> = {
  idle: 0x00e5ff,
  listening: 0x37ffb0,
  thinking: 0xffc94d,
  speaking: 0x4dc3ff,
  analyzing: 0xb26bff,
  observing: 0x7dff5e,
  searching: 0xff9d4d,
  working: 0x4dfff0,
  warning: 0xffb347,
  error: 0xff4d5e,
  success: 0x51ff7a,
  sleep: 0x1b3a4d,
};

const BLINK_DURATION_S = 0.16;
const EYE_CONTACT_S = 3.0;

export interface EngineOptions {
  accentColor?: number;
}

export class AvatarEngine {
  private renderer: THREE.WebGLRenderer;
  private scene: THREE.Scene;
  private camera: THREE.PerspectiveCamera;
  private rig: RobotRig;
  private accentMaterial: THREE.MeshStandardMaterial;
  private accentColor: number;

  private clock = new THREE.Clock();
  private rafHandle = 0;
  private disposed = false;

  private state: AvatarState = "idle";
  private nextBlinkAt = 1.5;
  private blinkStartedAt: number | null = null;
  private speakingUntil = 0;
  private timeline: VisemeTimeline | null = null;
  private audioEnvelope: number[] | null = null;
  private audioFrameMs = 50;
  private speechStartedAt = 0;
  private gazeTarget: GazeTarget = { yaw: 0, pitch: 0 };
  private eyeContactUntil = 0;
  private headYaw = 0;
  private headPitch = 0;
  private eyeYaw = 0;
  private eyePitch = 0;
  private mouthOpenness = 0;
  private mouthWidth = 0.5;
  private time = 0;

  constructor(canvas: HTMLCanvasElement, options: EngineOptions = {}) {
    this.accentColor = options.accentColor ?? STATE_ACCENT.idle;
    this.renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    this.renderer.setClearAlpha(0);

    this.scene = new THREE.Scene();
    this.camera = new THREE.PerspectiveCamera(34, 1, 0.1, 50);
    this.camera.position.set(0, 0.15, 5.4);
    this.camera.lookAt(0, 0, 0);

    const keyLight = new THREE.DirectionalLight(0xffffff, 2.6);
    keyLight.position.set(2.5, 3, 4);
    const rimLight = new THREE.DirectionalLight(this.accentColor, 2.2);
    rimLight.position.set(-3, 1, -2.5);
    const fillLight = new THREE.HemisphereLight(0x334455, 0x0a0f16, 1.1);
    this.scene.add(keyLight, rimLight, fillLight);

    this.rig = buildRobotHead({ accentColor: this.accentColor });
    this.rig.root.position.y = -0.15;
    this.scene.add(this.rig.root);
    this.accentMaterial = this.rig.emissives[0];

    this.resize();
    this.loop();
  }

  // ---- API publique ----

  setState(state: AvatarState): void {
    if (this.state === state) return;
    this.state = state;
    const accent = STATE_ACCENT[state];
    this.accentMaterial.emissive.setHex(accent);
    this.accentMaterial.color.setHex(accent);
  }

  getState(): AvatarState {
    return this.state;
  }

  setPointer(pointerX: number, pointerY: number): void {
    if (this.time < this.eyeContactUntil) return;
    this.gazeTarget = pointerToGaze(pointerX, pointerY);
  }

  makeEyeContact(): void {
    this.eyeContactUntil = this.time + EYE_CONTACT_S;
    this.gazeTarget = { yaw: 0, pitch: 0 };
  }

  speak(text: string, speed = 1): number {
    this.timeline = textToVisemes(text, speed);
    this.speechStartedAt = this.time;
    this.speakingUntil = this.time + this.timeline.totalDuration / 1000;
    return this.timeline.totalDuration;
  }

  /** Lipsync piloté par l'enveloppe d'amplitude réelle d'un WAV (phase 4). */
  speakWithEnvelope(envelope: number[], frameMs: number): number {
    this.audioEnvelope = envelope;
    this.audioFrameMs = frameMs;
    this.timeline = null;
    this.speechStartedAt = this.time;
    this.speakingUntil = this.time + (envelope.length * frameMs) / 1000;
    return this.speakingUntil - this.time;
  }

  stopSpeaking(): void {
    this.timeline = null;
    this.speakingUntil = 0;
  }

  isSpeaking(): boolean {
    return this.time < this.speakingUntil;
  }

  resize(width?: number, height?: number): void {
    const canvas = this.renderer.domElement;
    const w = width ?? (canvas.clientWidth || 640);
    const h = height ?? (canvas.clientHeight || 480);
    this.renderer.setSize(w, h, false);
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
  }

  dispose(): void {
    this.disposed = true;
    cancelAnimationFrame(this.rafHandle);
    this.renderer.dispose();
    this.scene.traverse((object) => {
      const mesh = object as THREE.Mesh;
      if (mesh.geometry) mesh.geometry.dispose();
      const material = mesh.material as THREE.Material | THREE.Material[] | undefined;
      if (Array.isArray(material)) material.forEach((m) => m.dispose());
      else material?.dispose();
    });
    resetGaze();
  }

  // ---- Boucle interne ----

  private loop = (): void => {
    if (this.disposed) return;
    this.rafHandle = requestAnimationFrame(this.loop);
    const dt = Math.min(this.clock.getDelta(), 0.1);
    this.time += dt;
    this.update(dt);
    this.renderer.render(this.scene, this.camera);
  };

  private update(dt: number): void {
    this.updateBlink();
    this.updateGaze(dt);
    this.updateSpeech();
    this.updateIdleMotion(dt);
    this.updateStatePose(dt);
  }

  private updateBlink(): void {
    const eyes = [this.rig.eyes.left, this.rig.eyes.right];
    if (this.blinkStartedAt === null && this.time >= this.nextBlinkAt) {
      this.blinkStartedAt = this.time;
    }
    let closure = 0;
    if (this.blinkStartedAt !== null) {
      const elapsed = (this.time - this.blinkStartedAt) / BLINK_DURATION_S;
      if (elapsed >= 1) {
        this.blinkStartedAt = null;
        this.nextBlinkAt = this.time + 1.8 + Math.random() * 3.6;
      } else {
        closure = Math.sin(elapsed * Math.PI);
      }
    }
    if (this.state === "sleep") closure = 1;
    for (const eye of eyes) {
      const upperTarget = closure * 1.15;
      const lowerTarget = closure * 0.35;
      eye.upperLid.rotation.x += (upperTarget - eye.upperLid.rotation.x) * 0.55;
      eye.lowerLid.rotation.x += (Math.PI - lowerTarget - eye.lowerLid.rotation.x) * 0.55;
    }
  }

  private updateGaze(dt: number): void {
    const angles = gazeToAngles(this.gazeTarget);
    const lerp = 1 - Math.pow(0.0025, dt);
    this.headYaw += (angles.headYaw - this.headYaw) * lerp;
    this.headPitch += (angles.headPitch - this.headPitch) * lerp;
    this.eyeYaw += (angles.eyeYaw - this.eyeYaw) * lerp;
    this.eyePitch += (angles.eyePitch - this.eyePitch) * lerp;

    const swayYaw = Math.sin(this.time * 0.4) * 0.03;
    const swayPitch = Math.sin(this.time * 0.31 + 1.2) * 0.02;
    this.rig.head.rotation.y = this.headYaw + swayYaw;
    this.rig.head.rotation.x = -this.headPitch + swayPitch;

    for (const side of ["left", "right"] as const) {
      const eyeball = this.rig.eyes[side].group.userData.eyeball as THREE.Group;
      eyeball.rotation.y = this.eyeYaw;
      eyeball.rotation.x = -this.eyePitch;
    }
  }

  private updateSpeech(): void {
    if (this.audioEnvelope && this.time < this.speakingUntil) {
      const index = Math.floor(((this.time - this.speechStartedAt) * 1000) / this.audioFrameMs);
      const level = this.audioEnvelope[Math.min(index, this.audioEnvelope.length - 1)] ?? 0;
      this.mouthOpenness = Math.min(1, level * 1.35);
      this.mouthWidth = 0.5 + level * 0.3;
      return;
    }
    if (this.audioEnvelope && this.time >= this.speakingUntil) {
      this.audioEnvelope = null;
      this.mouthOpenness = 0.05;
      this.mouthWidth = 0.5;
    }
    if (this.timeline && this.time < this.speakingUntil) {
      const elapsedMs = (this.time - this.speechStartedAt) * 1000;
      const sample = sampleViseme(this.timeline, elapsedMs);
      this.mouthOpenness = sample.openness;
      this.mouthWidth = sample.width;
    } else if (this.timeline) {
      this.timeline = null;
      this.mouthOpenness = 0.05;
      this.mouthWidth = 0.5;
    }
  }

  private updateIdleMotion(dt: number): void {
    // Respiration légère du cou + micro-mouvements autonomes
    const breathe = Math.sin(this.time * 1.4) * 0.012;
    this.rig.neck.position.y = breathe;

    // La mâchoire suit l'ouverture cible (amortie)
    const lerp = 1 - Math.pow(0.001, dt);
    const openness = this.mouthOpenness;
    this.rig.jaw.rotation.x += (openness * 0.34 - this.rig.jaw.rotation.x) * lerp;
    this.rig.jaw.position.y = -0.15 - openness * 0.05;

    const mouth = this.rig.mouth;
    const targetHeight = 0.04 + openness * 0.26;
    mouth.scale.y += (targetHeight / 0.1 - mouth.scale.y) * lerp;
    const targetWidth = 0.7 + this.mouthWidth * 0.6;
    mouth.scale.x += (targetWidth - mouth.scale.x) * lerp;

    // Micro-expressions des sourcils
    const browLift = Math.sin(this.time * 0.6) * 0.012;
    this.rig.brows.left.position.y = 0.34 + browLift;
    this.rig.brows.right.position.y = 0.34 + browLift;
  }

  private updateStatePose(dt: number): void {
    const lerp = 1 - Math.pow(0.02, dt);
    let crestIntensity = 1.6;
    let headTilt = 0;

    switch (this.state) {
      case "listening":
        headTilt = 0.06;
        crestIntensity = 2.2;
        break;
      case "thinking":
        headTilt = -0.1;
        crestIntensity = 2.6;
        break;
      case "analyzing":
      case "observing":
        headTilt = 0.02;
        crestIntensity = 2.4;
        break;
      case "warning":
        crestIntensity = 3.0;
        break;
      case "error":
        headTilt = -0.05;
        crestIntensity = 3.0;
        break;
      case "sleep":
        crestIntensity = 0.3;
        break;
      default:
        break;
    }

    const pulse = 0.4 * Math.sin(this.time * 2.2);
    this.accentMaterial.emissiveIntensity += (crestIntensity + pulse - this.accentMaterial.emissiveIntensity) * lerp;
    this.rig.head.rotation.z += (headTilt - this.rig.head.rotation.z) * lerp;
    this.rig.crest.rotation.z = Math.sin(this.time * 0.8) * 0.02;
  }
}
