import { useTranslations } from "next-intl";
import type { SessionProjection } from "@/lib/api/sessions";
import { usePlayerProfile } from "@/lib/player-profile";
import { playerToken } from "@/games/connect4";

// Combina puntos acumulados, resultado de ronda y cartas encontradas sin confundir sus escalas.
export function SessionScore({ session }: { session: SessionProjection }) {
  const t = useTranslations("Session");
  const { profile } = usePlayerProfile();
  const { progress, scores, round, viewer_seat } = session;
  // La primera tarjeta siempre es la del usuario, independientemente de su asiento real.
  const seats = [viewer_seat, 1 - viewer_seat];
  // Entre rondas el índice sigue apuntando a la ronda que acaba de finalizar.
  const completed = progress.index + (round?.result ? 1 : 0);

  return (
    <section className="grid gap-3 border border-foreground bg-background p-3 sm:gap-4 sm:p-5">
      <h2 className="text-lg font-bold tracking-tight sm:text-3xl">{t("scoreboard")}</h2>
      <div className="grid grid-cols-2 gap-2 lg:grid-cols-1">
        {seats.map(seat => {
          const player = session.players.find(p => p.seat === seat);
          const own = seat === viewer_seat;
          // El perfil propio está disponible localmente; el rival usa la información de sesión.
          const name = player?.automatic ? t("automaticPlayer") : (own ? profile?.nick : player?.nick) || (player ? t("player", { number: seat + 1 }) : t("waitingPlayer"));
          // Solo se resalta al jugador con el turno en una sesión activa.
          const active = session.status === "active" && session.phase === "playing" && round?.turn === seat;
          const token = round?.game === "connect4" ? playerToken(round.config.tokens, seat) : null;
          return (
            <div key={seat} className={`grid min-w-0 grid-cols-[auto_minmax(0,1fr)_auto] items-center gap-2 border p-2 lg:p-3 ${active ? "border-2 border-primary bg-memory" : "border-border bg-card"}`}>
              <span className={`grid size-7 shrink-0 place-items-center rounded-full font-bold lg:size-10 ${seat === 0 ? "bg-token text-foreground" : "bg-destructive text-white"}`}
                style={token?.color ? { backgroundColor: token.color, color: token.color === "#d97706" ? "#18243c" : "white" } : undefined} aria-hidden="true">
                {token?.glyph ?? seat + 1}
              </span>
              <div className="min-w-0">
                <p className="break-words text-sm font-bold">{name}</p>
                <p className="text-xs text-muted-foreground">{own ? t("you") : t("opponent")}</p>
                {/* Los pares encontrados no son todavía puntos acumulados de la sesión. */}
                {round?.game === "memory" && round.score && <p className="text-xs">{t("matchedPairs")}: {round.score.find(s => s.seat === seat)?.points ?? 0}</p>}
                {round?.result && <p className="text-xs">{t("earned")}: {round.result.points.find(s => s.seat === seat)?.points ?? 0}</p>}
              </div>
              <strong className="text-xl tabular-nums lg:text-3xl" aria-label={`${t("totalPoints")}: ${scores.find(s => s.seat === seat)?.points ?? 0}`}>
                {scores.find(s => s.seat === seat)?.points ?? 0}
              </strong>
            </div>
          );
        })}
      </div>
      <div className="flex justify-between gap-2 text-sm font-semibold">
        <span>{t("progress")}</span><span>{progress.index + 1}/{progress.total}</span>
      </div>
      {/* Cada tramo representa una ronda del plan, con un valor accesible de rondas terminadas. */}
      <div className="flex gap-1" role="progressbar" aria-label={t("progress")} aria-valuemin={0} aria-valuemax={progress.total} aria-valuenow={completed}>
        {Array.from({ length: progress.total }, (_, i) => (
          <span key={i} className={`h-1.5 min-w-0 flex-1 rounded-sm ${i < completed ? "bg-primary" : i === progress.index ? "bg-primary/45" : "bg-border"}`} />
        ))}
      </div>
    </section>
  );
}
