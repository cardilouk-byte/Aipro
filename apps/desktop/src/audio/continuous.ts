/** Écoute continue (exigence 5.4) : détecte le début et la fin de parole,
 *  puis transmet chaque énoncé (WAV) au callback. Aucun serveur impliqué. */

import { encodeWav } from "./recorder";
import { computeRms, endOfSpeechDetected, VAD_DEFAULTS } from "./vad";

export interface ContinuousOptions {
  threshold?: number;
  hangoverFrames?: number;
  /** Durée maximale d'un énoncé (sécurité anti-boucle infinie). */
  maxUtteranceMs?: number;
  frameMs?: number;
  onUtterance: (blob: Blob, durationMs: number) => void;
  onLevel?: (rms: number) => void;
  onError?: (error: Error) => void;
}

export class ContinuousListener {
  private options: ContinuousOptions;
  private stream: MediaStream | null = null;
  private context: AudioContext | null = null;
  private analyser: AnalyserNode | null = null;
  private recorder: MediaRecorder | null = null;
  private chunks: Blob[] = [];
  private history: number[] = [];
  private timer: number | undefined;
  private startedAt = 0;
  private frameIndex = 0;
  private _active = false;
  private _paused = false;

  constructor(options: ContinuousOptions) {
    this.options = { maxUtteranceMs: 20_000, frameMs: 100, ...options };
  }

  get active(): boolean {
    return this._active;
  }

  async start(): Promise<void> {
    if (this._active) return;
    this.stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    this.context = new AudioContext();
    const source = this.context.createMediaStreamSource(this.stream);
    this.analyser = this.context.createAnalyser();
    this.analyser.fftSize = 1024;
    source.connect(this.analyser);
    this.startRecorder();
    this._active = true;
    this._paused = false;
    this.scheduleFrame();
  }

  private startRecorder(): void {
    if (!this.stream) return;
    this.chunks = [];
    this.history = [];
    this.frameIndex = 0;
    this.startedAt = Date.now();
    this.recorder = new MediaRecorder(this.stream);
    this.recorder.ondataavailable = (event) => {
      if (event.data.size > 0) this.chunks.push(event.data);
    };
    this.recorder.onstop = () => {
      const durationMs = Date.now() - this.startedAt;
      const chunks = this.chunks;
      this.chunks = [];
      if (durationMs > 900 && chunks.length > 0) {
        const raw = new Blob(chunks);
        encodeWav(raw)
          .then((blob) => this.options.onUtterance(blob, durationMs))
          .catch((error) => this.options.onError?.(error));
      }
      if (this._active) this.startRecorder();
    };
    this.recorder.start(100);
  }

  private scheduleFrame(): void {
    this.timer = window.setTimeout(this.monitor, this.options.frameMs);
  }

  private monitor = (): void => {
    if (!this._active || !this.analyser) return;
    const buffer = new Float32Array(this.analyser.fftSize);
    this.analyser.getFloatTimeDomainData(buffer);
    const rms = computeRms(buffer);
    this.options.onLevel?.(rms);
    if (!this._paused) {
      this.history.push(rms);
      if (this.history.length > 400) this.history.shift();
      this.frameIndex++;
      const elapsed = Date.now() - this.startedAt;
      const ended =
        endOfSpeechDetected(this.history, {
          threshold: this.options.threshold ?? VAD_DEFAULTS.threshold,
          hangoverFrames: this.options.hangoverFrames ?? VAD_DEFAULTS.hangover,
          startFrame: 0,
        }) || elapsed > (this.options.maxUtteranceMs ?? 20_000);
      if (ended && this.recorder && this.recorder.state === "recording") {
        this.recorder.stop(); // onstop relance un enregistrement si toujours actif
      }
    }
    this.scheduleFrame();
  };

  /** Suspend la détection (pendant que GAYB parle ou traite) sans couper le micro. */
  setPaused(paused: boolean): void {
    this._paused = paused;
    if (paused) this.history = [];
  }

  async stop(): Promise<void> {
    this._active = false;
    if (this.timer !== undefined) window.clearTimeout(this.timer);
    this.recorder?.state === "recording" && this.recorder.stop();
    this.recorder = null;
    this.stream?.getTracks().forEach((track) => track.stop());
    this.stream = null;
    await this.context?.close().catch(() => undefined);
    this.context = null;
    this.analyser = null;
  }
}
