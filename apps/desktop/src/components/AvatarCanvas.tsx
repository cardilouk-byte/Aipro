/** Enveloppe React du moteur d'avatar : canvas, pointeur, clic → contact visuel. */

import { useEffect, useRef } from "react";
import { AvatarEngine, type AvatarState } from "../avatar/engine";

interface AvatarCanvasProps {
  state: AvatarState;
  className?: string;
  height?: string;
}

export function AvatarCanvas({ state, className, height = "420px" }: AvatarCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const engineRef = useRef<AvatarEngine | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const engine = new AvatarEngine(canvas);
    engineRef.current = engine;

    const onPointerMove = (event: PointerEvent) => {
      engine.setPointer(event.clientX / window.innerWidth, event.clientY / window.innerHeight);
    };
    const onResize = () => engine.resize();
    window.addEventListener("pointermove", onPointerMove);
    window.addEventListener("resize", onResize);
    const observer = new ResizeObserver(() => engine.resize());
    observer.observe(canvas);

    return () => {
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("resize", onResize);
      observer.disconnect();
      engine.dispose();
      engineRef.current = null;
    };
  }, []);

  useEffect(() => {
    engineRef.current?.setState(state);
  }, [state]);

  return (
    <canvas
      ref={canvasRef}
      className={className}
      style={{ width: "100%", height, display: "block", cursor: "pointer" }}
      onClick={() => engineRef.current?.makeEyeContact()}
      title="Cliquez pour établir un contact visuel"
    />
  );
}
