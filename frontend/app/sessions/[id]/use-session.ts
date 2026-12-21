"use client";

import { useRef, useState } from "react";
import useSWR from "swr";
import type { GameAction } from "@/games";
import { ApiError } from "@/lib/api/client";
import {
  getSession,
  sessionAction,
  submitMove,
  type LifecycleAction,
  type SessionProjection,
} from "@/lib/api/sessions";

export function useSession(id: string, userId: string) {
  const [sending, setSending] = useState(false);
  const [moveError, setMoveError] = useState<unknown>(null);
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

  async function refresh() {
    setMoveError(null);
    await mutate().catch(() => undefined);
  }

  // Envía un cambio sobre la sesión (jugada o ciclo de vida) con la revisión que el jugador vio.
  async function send(submit: (revision: number) => Promise<SessionProjection>) {
    if (!session || pending.current) return;

    pending.current = true;
    setSending(true);
    setMoveError(null);
    try {
      await mutate(async () => keepNewest(await submit(session.revision)), {
        revalidate: false,
      });
    } catch (error) {
      if (error instanceof ApiError && error.code === "stale_revision") {
        await mutate().catch(() => undefined);
      }
      setMoveError(error);
    } finally {
      pending.current = false;
      setSending(false);
    }
  }

  const play = (action: GameAction) => send((revision) => submitMove(id, revision, action, userId));
  const act = (type: LifecycleAction) => send((revision) => sessionAction(id, revision, type, userId));

  return { session, readError, isLoading, sending, moveError, refresh, play, act };
}
