"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { Board } from "@/components/Board";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import { gameAdapters, type GameAction } from "@/games";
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
  const display = round ? gameAdapters[round.game](round.board, actions, t) : null;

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
      {round && display && (
        <Board<GameAction>
          rows={round.board.rows}
          columns={round.board.columns}
          cells={display.cells}
          controls={display.controls}
          onAction={play}
        />
      )}
      {display?.extra.map(({ action, label }) => (
        <Button key={action.type} type="button" onClick={() => play(action)}>{label}</Button>
      ))}
    </main>
  );
}
