import { useTranslations } from "next-intl";
import type { SessionProjection } from "@/lib/api/sessions";

export function SessionScore({ session }: { session: SessionProjection }) {
  const t = useTranslations("Session");
  const lobby = useTranslations("Lobby");
  const { progress, scores, round, viewer_seat } = session;
  if (!round) return null;

  const option = round.game === "memory" && round.config.pairs
    ? lobby("pairs", { count: round.config.pairs })
    : round.config.tokens && lobby(round.config.tokens);
  const rows = [
    { label: t("matchedPairs"), values: round.game === "memory" && round.score },
    { label: t("earned"), values: round.result?.points },
    { label: t("totalPoints"), values: scores },
  ];

  return (
    <section className="rounded-xl border bg-card p-4 shadow-sm">
      <table className="w-full text-sm tabular-nums">
        <caption className="pb-3 text-left font-semibold">
          {t("position", { current: progress.index + 1, total: progress.total })}
          {option && ` · ${option}`}
        </caption>
        <thead>
          <tr>
            <td />
            <th scope="col" className="px-2">{t("you")}</th>
            <th scope="col" className="px-2">{t("opponent")}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map(({ label, values }) => values && (
            <tr key={label} className="border-t last:font-semibold">
              <th scope="row" className="py-2 text-left font-medium">{label}</th>
              {[viewer_seat, 1 - viewer_seat].map(seat => (
                <td key={seat} className="text-center">{values.find(item => item.seat === seat)?.points ?? "—"}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
