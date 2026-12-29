import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";
import type { SessionProjection } from "@/lib/api/sessions";
import { usePlayerProfile } from "@/lib/player-profile";

type Props = {
  session: SessionProjection;
  canAdvance: boolean;
  pending: boolean;
  onAdvance: () => void;
};

// Separa el resultado de la ronda del resultado acumulado y espera el avance del anfitrión.
export function RoundResult({ session, canAdvance, pending, onAdvance }: Props) {
  const t = useTranslations("Session");
  const p = useTranslations("Profile");
  const { profile, error, retry, isValidating } = usePlayerProfile();
  const { round, result, viewer_seat, next_game } = session;
  if (!round?.result) return null;

  // El ganador se expresa desde la perspectiva del asiento que está viendo la ronda.
  function outcome(value: NonNullable<SessionProjection["result"]>) {
    if (value.outcome === "draw") return t("draw");
    return value.winner_seat === viewer_seat ? t("win") : t("loss");
  }

  return (
    <section className="space-y-3 border border-border bg-background p-4" aria-live="polite">
      <h2 className="section-title">{t("roundOutcome", { outcome: outcome(round.result) })}</h2>
      {result && (
        <p className="text-lg font-bold">{t("sessionOutcome", { outcome: outcome(result) })}</p>
      )}
      {/* La experiencia del perfil se actualiza al finalizar la ronda; muestra su carga o error por separado. */}
      {error ? (
        <div className="space-y-2">
          <p role="alert" className="text-sm text-destructive">{p("loadError")}</p>
          <Button type="button" variant="outline" onClick={() => void retry()}>{t("refresh")}</Button>
        </div>
      ) : profile && !isValidating ? (
        <p className="text-sm">{t("experience", { points: profile.points, level: p(profile.level) })}</p>
      ) : <p className="text-sm">{p("loading")}</p>}
      {/* Entre rondas el anfitrión decide cuándo avanzar; el invitado espera. */}
      {session.phase === "between_rounds" && next_game && (
        <div className="space-y-2 border-t pt-3">
          <p>{t("next", { game: t(next_game) })}</p>
          {canAdvance && (
            <Button type="button" disabled={pending} onClick={onAdvance}>{t("advance")}</Button>
          )}
          {session.status === "active" && viewer_seat === 1 && (
            <p className="text-sm text-muted-foreground">{t("waitHost")}</p>
          )}
        </div>
      )}
    </section>
  );
}
