import { useEffect, useLayoutEffect, useRef, useState } from "react";
import type { SessionProjection } from "@/lib/api/sessions";

type Round = NonNullable<SessionProjection["round"]>;
type Replay = {
  before: SessionProjection;
  revision: number;
  frames: Round[];
  index: number;
};

export function useMemoryReplay(confirmed?: SessionProjection) {
  const [replay, setReplay] = useState<Replay | null>(null);
  const mounted = useRef(false);
  // Next puede conservar la pantalla oculta al volver al salón.
  useLayoutEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
      setReplay(null);
    };
  }, []);
  // El polling de la misma revisión no reinicia el turno.
  const active = replay && confirmed && confirmed.revision <= replay.revision ? replay : null;
  const frame = active?.frames[active.index];

  useEffect(() => {
    if (!active || !frame) return;
    const delay = frame.step === "hide_pending" ? 1800
      : frame.board.cells.some(cell => cell.state === "revealed") ? 1300 : 950;
    const timer = window.setTimeout(() => {
      const index = active.index + 1;
      setReplay(index < active.frames.length ? { ...active, index } : null);
    }, delay);
    return () => window.clearTimeout(timer);
  }, [active, frame]);

  function start(before: SessionProjection, revision: number, frames: Round[]) {
    if (mounted.current && frames.length) setReplay({ before, revision, frames, index: 0 });
  }

  // El marcador y el resultado final se muestran al terminar la secuencia.
  return {
    start,
    playing: !!active,
    session: active ? { ...active.before, round: active.frames[active.index] } : confirmed,
  };
}
