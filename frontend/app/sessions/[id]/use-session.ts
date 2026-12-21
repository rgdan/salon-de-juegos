"use client";

import { useEffect, useRef, useState } from "react";
import useSWR from "swr";
import type { GameAction } from "@/games";
import { ApiError } from "@/lib/api/client";
import { advanceSession, getSession, sessionAction, submitMove, type LifecycleAction, type SessionProjection } from "@/lib/api/sessions";
import { usePlayerProfile } from "@/lib/player-profile";

export function useSession(id: string, userId: string) {
  const [sending, setSending] = useState<"sending" | "advancing" | null>(null);
  const [actionError, setActionError] = useState<unknown>(null);
  const pending = useRef(false);
  const latest = useRef<SessionProjection | undefined>(undefined);

  function keepNewest(incoming: SessionProjection) {
    if (latest.current?.id === incoming.id && latest.current.revision >= incoming.revision) {
      return latest.current;
    }
    latest.current = incoming;
    return incoming;
  }

  const { data: session, error: readError, isLoading, mutate } = useSWR(
    ["session", userId, id],
    async () => keepNewest(await getSession(id, userId)),
    {
      refreshInterval: (data) => {
        if (data?.status === "active" || data?.status === "waiting") return 2_000;
        if (data?.status === "suspended") return 10_000;
        return 0;
      },
      refreshWhenHidden: false,
      refreshWhenOffline: false,
      revalidateOnFocus: true,
      revalidateOnReconnect: true,
      shouldRetryOnError: (error: unknown) => !(error instanceof ApiError && error.status >= 400 && error.status < 500),
    },
  );

  const { profile, retry: refreshProfile, isValidating, saving } = usePlayerProfile();
  const syncedRounds = useRef<number | null>(profile ? 0 : null);
  // El invitado puede recibir la siguiente ronda sin haber visto la pausa.
  const completed = session && session.progress.index + (session.round?.result ? 1 : 0);
  useEffect(() => {
    if (completed === undefined) return;
    // Al abrir la página desde cero, el proveedor ya consulta el perfil.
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

  async function send(action: GameAction | "advance" | LifecycleAction) {
    if (!session || pending.current) return;
    if (action === "advance" && !canAdvance) return;

    pending.current = true;
    setSending(action === "advance" ? "advancing" : "sending");
    setActionError(null);
    try {
      await mutate(async () => {
        const next = typeof action !== "string"
          ? await submitMove(id, session.revision, action, userId)
          : action === "advance"
            ? await advanceSession(id, session.revision, userId)
            : await sessionAction(id, session.revision, action, userId);
        return keepNewest(next);
      }, { revalidate: false });
    } catch (error) {
      if (error instanceof ApiError && error.code === "stale_revision") {
        await mutate().catch(() => undefined);
      }
      setActionError(error);
    } finally {
      pending.current = false;
      setSending(null);
    }
  }

  const canAdvance = session?.status === "active" && session.phase === "between_rounds" &&
    session.viewer_seat === 0 && !!session.next_game && !!session.round?.result;

  return {
    session, readError, isLoading, sending, actionError, refresh, canAdvance,
    play: (action: GameAction) => send(action),
    advance: () => send("advance"),
    act: (action: LifecycleAction) => send(action),
  };
}
