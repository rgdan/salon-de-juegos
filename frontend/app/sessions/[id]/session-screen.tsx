"use client";

import Link from "next/link";
import { useTranslations } from "next-intl";
import { Board } from "@/components/Board";
import { SessionControls } from "@/components/sessions/session-controls";
import { WaitingRoom } from "@/components/sessions/waiting-room";
import { usePlayerProfile } from "@/lib/player-profile";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import { gameAdapters, type GameAction } from "@/games";
import { playerToken } from "@/games/connect4";
import { useErrorMessage } from "@/lib/language";
import { useSession } from "./use-session";

export function SessionScreen({ id }: { id: string }) {
  const { userId } = usePlayerProfile();
  const t = useTranslations("Session");
  if (userId === undefined) return <main role="status">{t("loading")}</main>;
  if (!userId) return <main><Link href="/login" className="underline">{t("signIn")}</Link></main>;
  return <PlayerSession key={userId} id={id} userId={userId} />;
}

function PlayerSession({ id, userId }: { id: string; userId: string }) {
  const t = useTranslations("Session");
  const errorMessage = useErrorMessage();
  const { session, readError, isLoading, sending, moveError, refresh, play, act } = useSession(id, userId);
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

  const token = round?.game === "connect4" && session ? playerToken(round.config.tokens, session.viewer_seat) : null;
  const result = session?.result ?? round?.result;
  const outcome = result?.outcome === "draw" ? "draw" :
    result?.winner_seat === session?.viewer_seat ? "win" : "loss";

  return (
    <main className="mx-auto w-full max-w-xl space-y-4 p-6">
      <h1 className="text-2xl font-bold">{t(round?.game ?? "title")}</h1>
      {status && <p role="status">{t(status)}</p>}
      {token && <p>{t("youPlay", { token: `${token.glyph} ${t(token.symbol)}` })}</p>}
      {session && (
        <SessionControls status={session.status} viewerSeat={session.viewer_seat} disabled={sending} onAct={act} />
      )}
      {session?.status === "waiting" && session.viewer_seat === 0 && session.code && (
        <WaitingRoom code={session.code} />
      )}
      {round?.score && (
        <ul className="flex flex-wrap gap-4" aria-label={t("roundScore")}>
          {round.score.map(({ seat, points }) => (
            <li key={seat}>{t(seat === session?.viewer_seat ? "yourPairs" : "opponentPairs", { count: points })}</li>
          ))}
        </ul>
      )}
      {round?.step === "hide_pending" && <p>{t("mismatch")}</p>}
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
      <Link className="inline-block text-sm underline" href="/">{t("back")}</Link>
    </main>
  );
}
