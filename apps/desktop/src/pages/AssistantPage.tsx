/** Assistant : avatar + conversation + voix (micro, lecture vocale, lipsync audio réel). */

import { useCallback, useEffect, useRef, useState } from "react";
import { AvatarEngine } from "../avatar/engine";
import { ContinuousListener } from "../audio/continuous";
import { WavRecorder } from "../audio/recorder";
import { speakText, transcribeAudio, voiceStatus, type SpeakResult } from "../api/client";
import { AvatarCanvas } from "../components/AvatarCanvas";
import { ChatPanel } from "../components/ChatPanel";
import { useApp } from "../state/appState";

export function AssistantPage() {
  const { state, dispatch } = useApp();
  const [conversationId, setConversationId] = useState<string | null>(state.activeConversationId);
  const [pendingMessage, setPendingMessage] = useState<{ text: string; nonce: number } | null>(null);
  const [recording, setRecording] = useState(false);
  const [voiceReady, setVoiceReady] = useState<{ stt: boolean; tts: boolean } | null>(null);
  const [voiceError, setVoiceError] = useState<string | null>(null);
  const [speaking, setSpeaking] = useState(false);
  const [continuous, setContinuous] = useState(() => localStorage.getItem("gayb_continuous") === "1");
  const [busy, setBusy] = useState(false);
  const engineRef = useRef<AvatarEngine | null>(null);
  const recorderRef = useRef<WavRecorder | null>(null);
  const listenerRef = useRef<ContinuousListener | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const lastSpeakRef = useRef<SpeakResult | null>(null);
  const busyRef = useRef(false);

  useEffect(() => {
    void voiceStatus()
      .then((status) => setVoiceReady({ stt: status.stt.available, tts: status.tts.available }))
      .catch(() => setVoiceReady({ stt: false, tts: false }));
    return () => {
      lastSpeakRef.current?.revoke();
      void listenerRef.current?.stop();
    };
  }, []);

  const transcribeUtterance = useCallback(async (blob: Blob) => {
    if (busyRef.current) return;
    setVoiceError(null);
    try {
      const result = await transcribeAudio(blob);
      if (result.text.trim()) {
        setPendingMessage({ text: result.text.trim(), nonce: Date.now() });
      }
    } catch (exc) {
      setVoiceError(String(exc).slice(0, 250));
    }
  }, []);

  // ---- Mode conversation continue (exigence 5.4) ----

  useEffect(() => {
    if (!continuous || !voiceReady?.stt) {
      if (listenerRef.current && !continuous) {
        const listener = listenerRef.current;
        listenerRef.current = null;
        void listener.stop();
      }
      return;
    }
    const listener =
      listenerRef.current ??
      new ContinuousListener({
        onUtterance: (blob) => void transcribeUtterance(blob),
        onError: (error) => setVoiceError(error.message.slice(0, 250)),
      });
    listenerRef.current = listener;
    const shouldListen = !busy && !speaking && !recording;
    listener.setPaused(!shouldListen);
    if (!listener.active) {
      listener.start().catch((exc) => setVoiceError(`Micro indisponible : ${String(exc).slice(0, 200)}`));
    }
  }, [continuous, voiceReady, busy, speaking, recording, transcribeUtterance]);

  useEffect(() => {
    localStorage.setItem("gayb_continuous", continuous ? "1" : "0");
  }, [continuous]);

  const toggleMic = async () => {
    setVoiceError(null);
    if (recording) {
      const recorder = recorderRef.current;
      if (!recorder) return;
      try {
        const { blob, durationMs } = await recorder.stop();
        if (durationMs < 700) {
          setVoiceError("Enregistrement trop court.");
          return;
        }
        dispatch({ type: "setAvatarState", state: "analyzing" });
        const result = await transcribeAudio(blob);
        if (!result.text) {
          setVoiceError("Aucune parole détectée dans l'enregistrement.");
          return;
        }
        setPendingMessage({ text: result.text, nonce: Date.now() });
      } catch (exc) {
        setVoiceError(String(exc).slice(0, 300));
        dispatch({ type: "setAvatarState", state: "error" });
      } finally {
        setRecording(false);
        recorderRef.current = null;
      }
      return;
    }
    try {
      const recorder = new WavRecorder();
      await recorder.start();
      recorderRef.current = recorder;
      setRecording(true);
      dispatch({ type: "setAvatarState", state: "listening" });
    } catch {
      setVoiceError("Microphone indisponible ou refusé.");
    }
  };

  const handleSpeak = async (text: string) => {
    if (!voiceReady?.tts || !text.trim()) return;
    try {
      lastSpeakRef.current?.revoke();
      const result = await speakText(text);
      lastSpeakRef.current = result;
      const audio = new Audio(result.url);
      audioRef.current = audio;
      audio.onplay = () => {
        setSpeaking(true);
        dispatch({ type: "setAvatarState", state: "speaking" });
        engineRef.current?.speakWithEnvelope(result.envelope, result.frameMs);
      };
      audio.onended = () => {
        setSpeaking(false);
        engineRef.current?.stopSpeaking();
      };
      await audio.play();
    } catch (exc) {
      setVoiceError(String(exc).slice(0, 300));
    }
  };

  const stopSpeaking = () => {
    audioRef.current?.pause();
    setSpeaking(false);
    engineRef.current?.stopSpeaking();
  };

  return (
    <div className="page">
      <div className="assistant-layout">
        <div className="assistant-avatar">
          <AvatarCanvas state={state.avatarState} height="340px" engineRef={engineRef} />
          <div className="row-gap center-row">
            <button
              type="button"
              className={recording ? "btn danger" : "btn primary"}
              onClick={() => void toggleMic()}
              title={voiceReady && !voiceReady.stt ? "STT non installé : voir /voice/status" : "Parler à GAYB"}
            >
              {recording ? "■ Arrêter l'écoute" : "🎤 Parler"}
            </button>
            {speaking && (
              <button type="button" className="btn" onClick={stopSpeaking}>
                ✋ Interrompre la voix
              </button>
            )}
          </div>
          {recording && <p className="home-hint">GAYB vous écoute… cliquez sur « Arrêter l'écoute » quand vous avez fini.</p>}
          {voiceReady && !voiceReady.stt && (
            <p className="chat-error">
              Reconnaissance vocale non installée. Lancez : pip install faster-whisper (voir docs/INSTALLATION.md).
            </p>
          )}
          {voiceReady && !voiceReady.tts && (
            <p className="chat-error">Synthèse vocale non installée : pip install pyttsx3.</p>
          )}
          {voiceError && <p className="chat-error">{voiceError}</p>}
        </div>
        <div className="assistant-chat">
          <div className="row-gap">
            <button
              type="button"
              className="btn"
              onClick={() => {
                setConversationId(null);
                dispatch({ type: "setActiveConversation", id: null });
              }}
            >
              Nouvelle conversation
            </button>
            <button
              type="button"
              className={continuous ? "btn primary" : "btn"}
              onClick={() => setContinuous((prev) => !prev)}
              title="GAYB vous écoute en continu et répond dès que vous avez fini de parler"
            >
              {continuous ? "● Conversation continue : ON" : "○ Conversation continue : OFF"}
            </button>
          </div>
          <ChatPanel
            conversationId={conversationId}
            onConversationCreated={setConversationId}
            onSpeak={(text) => void handleSpeak(text)}
            pendingMessage={pendingMessage}
            onBusyChange={setBusy}
          />
        </div>
      </div>
    </div>
  );
}
