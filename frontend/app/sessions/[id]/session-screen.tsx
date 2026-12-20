"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { Board } from "@/components/Board";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import type { GameAction } from "@/lib/api/sessions";
import { useErrorMessage } from "@/lib/language";
import { useSession } from "./use-session";

export function SessionScreen({ id }: { id: string }) {
  const t = useTranslations("Session");
  const errorMessage = useErrorMessage();
  const { session, readError, isLoading, sending, moveError, refresh, play } = useSession(id);
  const round = session?.round;
  const canPlay = session?.status === "active" && session.phase === "playing" &&
    round?.turn === session.viewer_seat && round.step !== "over" && !sending;
  const actions = canPlay ? round.available_actions : [];
  const hidePair = actions.find((action) => action.type === "hide_pair");

  const error = moveError ?? readError;
  const errorCode = error instanceof ApiError ? error.code : "unknown";
  let status = sending ? "sending" : isLoading ? "loading" : session?.status;
  if (!sending && session?.status === "active") {
    if (round?.step === "over" || session.phase === "between_rounds") status = "roundOver";
    else status = round?.turn === session.viewer_seat ? "yourTurn" : "opponentTurn";
  }

  const result = session?.result ?? round?.result;
  const outcome = result?.outcome === "draw" ? "draw" :
    result?.winner_seat === session?.viewer_seat ? "win" : "loss";

  return (
    <main className="mx-auto w-full max-w-xl space-y-4 p-6">
      <h1 className="text-2xl font-bold">{t(round?.game ?? "title")}</h1>
      {status && <p role="status">{t(status)}</p>}
      {session?.status === "waiting" && session.code && (
        <p>{t("joinCode", { code: session.code })}</p>
      )}
      {result && <p>{t(outcome)}</p>}
      {error != null && (
        <div className="space-y-2">
          <p role="alert" className="text-destructive">{errorMessage(errorCode)}</p>
          {errorCode === "unauthenticated" ? (
            <Link href="/login" className="underline">{t("signIn")}</Link>
          ) : (
            <Button type="button" variant="outline" disabled={sending} onClick={refresh}>{t("refresh")}</Button>
          )}
        </div>
      )}
      {round && (
        <Board<GameAction>
          rows={round.board.rows}
          columns={round.board.columns}
          cells={round.board.cells.map(({ row, column, state, appearance }) => ({
            row,
            column,
            label: t("cell", { row: row + 1, column: column + 1, value: appearance?.symbol ?? t(state) }),
            content: appearance?.symbol ?? (state === "hidden" ? "?" : ""),
            color: appearance?.color,
            action: actions.find((action) => action.type === "reveal" && action.row === row && action.column === column),
          }))}
          controls={round.board.controls?.map(({ column, enabled }) => ({
            column,
            label: t("drop", { column: column + 1 }),
            content: "↓",
            enabled: enabled && actions.some((action) => action.type === "drop" && action.column === column),
            action: { type: "drop", column },
          }))}
          onAction={play}
        />
      )}
      {hidePair && <Button type="button" onClick={() => play(hidePair)}>{t("hidePair")}</Button>}
    </main>
  );
}
