"use client";

import { useEffect, useRef, useState } from "react";
import useSWR from "swr";
import type { GameAction } from "@/games";
import { ApiError } from "@/lib/api/client";
import { getSession, sessionAction, submitMove, type LifecycleAction, type SessionProjection } from "@/lib/api/sessions";
import { usePlayerProfile } from "@/lib/player-profile";
import { useMemoryReplay } from "./use-memory-replay";

// Una referencia estable evita reiniciar el polling con cada carta de la reproducción.
function refreshInterval(data?: SessionProjection) {
  if (data?.status === "finished" || data?.status === "cancelled") return 0;
  return data?.status === "suspended" ? 10_000 : 2_000;
}

// Coordina polling, mutaciones y revisión para que ambas pantallas converjan al estado de Django.
export function useSession(id: string, userId: string) {
  const [sending, setSending] = useState<"sending" | "advancing" | null>(null);
  const [actionError, setActionError] = useState<unknown>(null);
  // El ref bloquea un segundo clic antes de que React actualice sending.
  const pending = useRef(false);
  const latest = useRef<SessionProjection | undefined>(undefined);

  // Una consulta tardía no debe reemplazar una jugada ya confirmada.
  function keepNewest(incoming: SessionProjection) {
    if (latest.current?.id === incoming.id && latest.current.revision >= incoming.revision) {
      return latest.current;
    }
    latest.current = incoming;
    return incoming;
  }

  const { data: confirmed, error: readError, isLoading, mutate } = useSWR(
    ["session", userId, id],
    async () => keepNewest(await getSession(id, userId)),
    {
      refreshInterval,
      refreshWhenHidden: false,
      refreshWhenOffline: false,
      revalidateOnFocus: true,
      revalidateOnReconnect: true,
      shouldRetryOnError: (error: unknown) => !(error instanceof ApiError && error.status >= 400 && error.status < 500),
    },
  );

  const { session, playing, start } = useMemoryReplay(confirmed);
  const { profile, retry: refreshProfile, isValidating, saving } = usePlayerProfile();
  const syncedRounds = useRef<number | null>(profile ? 0 : null);
  // El índice y el resultado permiten detectar rondas terminadas incluso si se omitió la pausa.
  const completed = session && session.progress.index + (session.round?.result ? 1 : 0);
  useEffect(() => {
    if (completed === undefined) return;
    // Al entrar directamente, el proveedor ya está cargando la experiencia actual.
    if (syncedRounds.current === null) {
      syncedRounds.current = completed;
      return;
    }
    if (completed <= syncedRounds.current || saving || isValidating) return;
    syncedRounds.current = completed;
    void refreshProfile();
  }, [completed, saving, isValidating, refreshProfile]);

  async function refresh() {
    setActionError(null);
    await mutate().catch(() => undefined);
  }

  async function send(action: GameAction | LifecycleAction) {
    if (!session || pending.current || playing) return;
    if (action === "advance" && !canAdvance) return;

    // Bloquea acciones nuevas hasta que llegue la respuesta de la revisión enviada.
    pending.current = true;
    setSending(action === "advance" ? "advancing" : "sending");
    setActionError(null);
    try {
      // SWR recibe la proyección confirmada directamente, sin una actualización optimista.
      await mutate(async () => {
        if (typeof action === "string") {
          return keepNewest(await sessionAction(id, session.revision, action, userId));
        }
        const { intermediate_rounds, ...next } = await submitMove(id, session.revision, action, userId);
        if (intermediate_rounds) start(session, next.revision, intermediate_rounds);
        return keepNewest(next);
      }, { revalidate: false });
    } catch (error) {
      // Se recupera la revisión vigente sin reenviar una acción que podría dejar de ser válida.
      if (error instanceof ApiError && error.code === "stale_revision") {
        await mutate().catch(() => undefined);
      }
      setActionError(error);
    } finally {
      pending.current = false;
      setSending(null);
    }
  }

  // El avance está reservado al anfitrión cuando terminó la ronda y hay otra en el plan.
  const canAdvance = session?.status === "active" && session.phase === "between_rounds" &&
    session.viewer_seat === 0 && !!session.next_game && !!session.round?.result;

  return {
    session, readError, isLoading, sending, playing, actionError, refresh, canAdvance,
    play: (action: GameAction) => send(action),
    advance: () => send("advance"),
    act: (action: LifecycleAction) => send(action),
  };
}
