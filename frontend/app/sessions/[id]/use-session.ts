"use client";

import { useRef, useState } from "react";
import useSWR from "swr";
import { ApiError } from "@/lib/api/client";
import { getSession, submitMove, type GameAction, type SessionProjection } from "@/lib/api/sessions";

export function useSession(id: string) {
  const [sending, setSending] = useState(false);
  const [moveError, setMoveError] = useState<unknown>(null);
  const pending = useRef(false);
  const { data: session, error: readError, isLoading, mutate } = useSWR(
    ["session", id],
    () => getSession(id),
    {
      // SWR passes the cached value first. Keep it when a read is unchanged or older.
      compare: (cached, incoming) => cached?.revision === incoming?.revision ||
        (cached !== undefined && incoming !== undefined && cached.revision > incoming.revision),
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

  async function play(action: GameAction) {
    if (!session || pending.current) return;

    pending.current = true;
    setSending(true);
    setMoveError(null);
    try {
      await mutate(() => submitMove(id, session.revision, action), {
        populateCache: (incoming: SessionProjection, cached) =>
          cached && cached.revision > incoming.revision ? cached : incoming,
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

  return { session, readError, isLoading, sending, moveError, refresh, play };
}
