"use client";

import Link from "next/link";
import { useState } from "react";
import type { Cell } from "@/lib/api/sessions";
import { ArrowLeft } from "lucide-react";
import { GameArt } from "@/components/game-art";
import { useTranslations } from "next-intl";
import { Board } from "@/components/Board";
import { SessionControls } from "@/components/sessions/session-controls";
import { WaitingRoom } from "@/components/sessions/waiting-room";
import { SessionScore } from "@/components/sessions/session-score";
import { RoundResult } from "@/components/sessions/round-result";
import { usePlayerProfile } from "@/lib/player-profile";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import { gameAdapters, type GameAction } from "@/games";
import { playerToken } from "@/games/connect4";
import { useErrorMessage } from "@/lib/language";
import { useSession } from "./use-session";

function MemoryAnnouncements({ cells, labels }: { cells: Cell[]; labels: string[] }) {
  const [previous, setPrevious] = useState(cells);
  const [message, setMessage] = useState("");
  if (previous !== cells) {
    setPrevious(cells);
    // Solo se anuncian cambios visibles, nunca la identidad de una carta al ocultarla.
    const changed = cells.flatMap((cell, index) =>
      cell.state !== previous[index]?.state && cell.appearance && cell.state !== "hidden"
        ? [labels[index]] : []);
    setMessage(changed.join(". "));
  }
  return <span className="sr-only" aria-live="polite" aria-atomic="true">{message}</span>;
}

// Monta la partida con la identidad confirmada para no compartir datos entre cuentas.
export function SessionScreen({ id }: { id: string }) {
  const { userId } = usePlayerProfile();
  const t = useTranslations("Session");
  if (userId === undefined) return <main className="app-container" role="status">{t("loading")}</main>;
  if (!userId) return <main className="app-container"><Link href="/login" className="underline">{t("signIn")}</Link></main>;
  return <PlayerSession key={userId} id={id} userId={userId} />;
}

// Presenta el estado confirmado del servidor y delega las jugadas al hook de sesión.
function PlayerSession({ id, userId }: { id: string; userId: string }) {
  const t = useTranslations("Session");
  const lobby = useTranslations("Lobby");
  const errorMessage = useErrorMessage();
  const { session, readError, isLoading, sending, playing, actionError, refresh, play, advance, canAdvance, act } =
    useSession(id, userId);
  const round = session?.round;
  const canPlay = session?.status === "active" && session.phase === "playing" &&
    round?.turn === session.viewer_seat && round.step !== "over" && !sending && !playing;
  // El servidor define las acciones permitidas; durante un envío se deshabilitan todas.
  const actions = canPlay ? round.available_actions : [];
  const display = round ? gameAdapters[round.game](round.board, actions, t) : null;

  // Prioriza el error de la jugada reciente sobre un fallo de lectura anterior.
  const error = actionError ?? readError;
  const errorCode = error instanceof ApiError ? error.code : "unknown";
  // Un envío pendiente tiene prioridad sobre el turno y el estado confirmado.
  let status = sending ?? (isLoading ? "loading" : session?.status);
  if (playing) status = "computerPlaying";
  else if (!sending && session?.status === "active") {
    if (round?.step === "over" || session.phase === "between_rounds") status = "roundOver";
    else status = round?.turn === session.viewer_seat ? "yourTurn" : "opponentTurn";
  }

  // La ficha del usuario se muestra solo en Conecta N; Memoria usa cartas.
  const token = round?.game === "connect4" && session ? playerToken(round.config.tokens, session.viewer_seat) : null;

  const config = round?.game === "memory" && round.config.pairs
    ? lobby("pairs", { count: round.config.pairs })
    : round?.config.tokens && `${lobby(round.config.tokens)} · ${lobby("chainGoal", { count: round.config.to_win ?? 4 })}`;

  return (
    <main className="app-container flex-1 max-sm:py-4">
      <Link href="/" className="inline-flex min-h-10 items-center gap-2 rounded border border-border px-4 text-sm font-semibold hover:bg-muted">
        <ArrowLeft className="size-4" aria-hidden="true" /> {t("back")}
      </Link>
      <header className="my-4 flex flex-wrap items-center justify-between gap-4 sm:my-7">
        <div className="min-w-0 space-y-2">
          <h1 className="page-title max-sm:text-[2.2rem]">{t(round?.game ?? (session?.status === "waiting" ? "waitingRoom" : "title"))}</h1>
          {session && <p className="text-muted-foreground">{t("position", { current: session.progress.index + 1, total: session.progress.total })} · {t(session.status)}</p>}
        </div>
        {/* Django entrega el código únicamente al anfitrión mientras espera al invitado. */}
        {session?.code && <WaitingRoom code={session.code} />}
      </header>
      {/* Si falta autenticación, vuelve al acceso; los demás errores admiten una nueva consulta. */}
      {error != null && (
        <div className="mb-4 flex flex-wrap items-center gap-3 border border-destructive bg-card p-4">
          <p role="alert" className="text-destructive">
            {errorCode === "conflict" ? t("actionConflict") : errorMessage(errorCode)}
          </p>
          {errorCode === "unauthenticated" ? (
            <Link href="/login" className="underline">{t("signIn")}</Link>
          ) : (
            <Button variant="outline" disabled={!!sending} onClick={refresh}>{t("refresh")}</Button>
          )}
        </div>
      )}
      <div className="grid items-start gap-5 lg:grid-cols-[minmax(0,1fr)_340px] lg:grid-rows-[auto_1fr] lg:gap-6">
        {session && <div className="lg:col-start-2 lg:row-start-1"><SessionScore session={session} /></div>}
        <section className="grid min-w-0 content-start gap-4 border border-foreground bg-muted p-4 sm:p-6 lg:col-start-1 lg:row-span-2 lg:row-start-1">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-bold tracking-tight sm:text-2xl">{round ? config || t(round.game) : t("invitePlayer")}</h2>
            {status && <span role="status" className="border border-border bg-background px-3 py-1.5 text-sm font-semibold">{t(status)}</span>}
          </div>
          {session?.status === "waiting" && (
            <div className="grid justify-items-center gap-4 py-8 text-center">
              <GameArt className="max-w-[220px]" />
              <h2 className="section-title">{t("waitingHeadline")}</h2>
              <p className="max-w-md text-muted-foreground">{t("invite")}</p>
            </div>
          )}
          {/* El tablero se monta cuando el servidor entrega una ronda, incluso si está suspendida. */}
          {round && display && (
            <Board<GameAction>
              game={round.game}
              rows={round.board.rows}
              columns={round.board.columns}
              cells={display.cells}
              controls={display.controls}
              onAction={play}
            />
          )}
          {token && <p className="text-sm text-muted-foreground">{t("youPlay", { token: `${token.glyph} ${t(token.symbol)}` })}</p>}
          {round?.game === "memory" && display && (
            <MemoryAnnouncements key={session?.progress.index} cells={round.board.cells}
              labels={display.cells.map(cell => cell.label)} />
          )}
          {round?.step === "hide_pending" && <p role="status">{t("mismatch")}</p>}
          {/* Algunas acciones, como ocultar un par fallido, no pertenecen a una celda. */}
          {display?.extra.map(({ action, label }) => (
            <Button key={action.type} onClick={() => play(action)}>{label}</Button>
          ))}
          {session && round && <RoundResult session={session} canAdvance={canAdvance} pending={!!sending} onAdvance={advance} />}
        </section>
        {session && (
          <aside className="grid gap-3 lg:col-start-2 lg:row-start-2">
            <SessionControls status={session.status} viewerSeat={session.viewer_seat} disabled={!!sending || playing} onAct={act} />
          </aside>
        )}
      </div>
    </main>
  );
}
