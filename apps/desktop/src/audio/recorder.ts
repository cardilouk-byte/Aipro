/** Enregistrement microphone → WAV PCM 16 bits (compatible backend Whisper). */

export interface WavRecording {
  blob: Blob;
  durationMs: number;
}

export class WavRecorder {
  private recorder: MediaRecorder | null = null;
  private chunks: Blob[] = [];
  private startedAt = 0;

  async start(): Promise<void> {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    this.chunks = [];
    this.recorder = new MediaRecorder(stream);
    this.recorder.ondataavailable = (event) => {
      if (event.data.size > 0) this.chunks.push(event.data);
    };
    this.startedAt = Date.now();
    this.recorder.start(100);
  }

  async stop(): Promise<WavRecording> {
    const recorder = this.recorder;
    if (!recorder) throw new Error("Aucun enregistrement en cours.");
    const done = new Promise<void>((resolve) => {
      recorder.onstop = () => resolve();
    });
    recorder.stop();
    await done;
    recorder.stream.getTracks().forEach((track) => track.stop());
    this.recorder = null;
    const raw = new Blob(this.chunks);
    const encoded = await encodeWav(raw);
    return { blob: encoded, durationMs: Date.now() - this.startedAt };
  }

  isRecording(): boolean {
    return this.recorder !== null && this.recorder.state === "recording";
  }
}

/** Décode n'importe quel format navigateur et ré-encode en WAV PCM16 mono. */
export async function encodeWav(raw: Blob): Promise<Blob> {
  const AudioCtx = window.AudioContext;
  const context = new AudioCtx();
  try {
    const buffer = await context.decodeAudioData(await raw.arrayBuffer());
    return audioBufferToWav(buffer);
  } finally {
    void context.close();
  }
}

function audioBufferToWav(buffer: AudioBuffer): Blob {
  const channels = Math.min(buffer.numberOfChannels, 2);
  const length = buffer.length * channels * 2;
  const result = new ArrayBuffer(44 + length);
  const view = new DataView(result);
  const writeString = (offset: number, text: string) => {
    for (let i = 0; i < text.length; i++) view.setUint8(offset + i, text.charCodeAt(i));
  };
  writeString(0, "RIFF");
  view.setUint32(4, 36 + length, true);
  writeString(8, "WAVE");
  writeString(12, "fmt ");
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true); // PCM
  view.setUint16(22, channels, true);
  view.setUint32(24, buffer.sampleRate, true);
  view.setUint32(28, buffer.sampleRate * channels * 2, true);
  view.setUint16(32, channels * 2, true);
  view.setUint16(34, 16, true);
  writeString(36, "data");
  view.setUint32(40, length, true);

  const channelData: Float32Array[] = [];
  for (let channel = 0; channel < channels; channel++) {
    channelData.push(buffer.getChannelData(channel));
  }
  let offset = 44;
  for (let i = 0; i < buffer.length; i++) {
    for (let channel = 0; channel < channels; channel++) {
      const sample = Math.max(-1, Math.min(1, channelData[channel][i]));
      view.setInt16(offset, sample < 0 ? sample * 0x8000 : sample * 0x7fff, true);
      offset += 2;
    }
  }
  return new Blob([result], { type: "audio/wav" });
}
