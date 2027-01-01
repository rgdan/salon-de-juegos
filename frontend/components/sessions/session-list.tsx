"use client";

import { ChevronRight } from "lucide-react";
import Link from "next/link";
import { useTranslations } from "next-intl";
import useSWR from "swr";
import { Button } from "@/components/ui/button";
import { ApiError } from "@/lib/api/client";
import { listSessions } from "@/lib/api/sessions";
import { useErrorMessage } from "@/lib/language";

// Lista solo las sesiones de la cuenta activa y enlaza cada una por su ID permanente.
export function SessionList({ userId }: { userId: string }) {
  const t = useTranslations("Session");
  const errorMessage = useErrorMessage();
  // Separar la clave por usuario evita reutilizar la lista de otra cuenta.
  const { data, error, isLoading, isValidating, mutate } = useSWR(
    ["sessions", userId],
    () => listSessions(userId),
    {
      dedupingInterval: 0,
      shouldRetryOnError: false,
      // Solo las sesiones abiertas necesitan actualizar el listado periódicamente.
      refreshInterval: (data) => data?.results.some(
        ({ status }) => status === "waiting" || status === "active"
      ) ? 10_000 : 0,
    },
  );

  return (
    <section className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="section-title">{t("mine")}</h2>
        <Button type="button" variant="outline" disabled={isValidating} onClick={/* Solicita otra consulta sin cambiar de página. */ () => void mutate()}>
          {t("refresh")}
        </Button>
      </div>
      {/* Se distingue un error de consulta de una lista vacía válida. */}
      {error ? (
        <p role="alert" className="text-sm text-destructive">
          {errorMessage(error instanceof ApiError ? error.code : "unknown")}
        </p>
      ) : isLoading || !data ? (
        <p role="status">{t("loadingList")}</p>
      ) : data.results.length === 0 ? (
        <p className="border border-dashed border-border p-7 text-sm text-muted-foreground">{t("noSessions")}</p>
      ) : (
        <ul className="grid gap-2">
          {data.results.map(({ id, players, status, progress, scores }) => (
            <li key={id}>
              <Link href={`/sessions/${encodeURIComponent(id)}`}
                className="flex items-center justify-between gap-3 border border-border bg-card p-4 transition-transform hover:-translate-y-0.5 hover:bg-muted motion-reduce:transform-none">
                <div className="min-w-0">
                  <p className="truncate font-medium">
                    {players.map(({ nick, seat, automatic }) => {
                      // El API puede omitir el nick; el asiento sigue identificando al jugador.
                      const name = automatic ? t("automaticPlayer") : nick || t("player", { number: seat + 1 });
                      const points = scores.find(score => score.seat === seat)?.points;
                      return players.length === 2 && points !== undefined ? `${name} (${points})` : name;
                    }).join(" · ")}
                  </p>
                  <p className="text-sm text-muted-foreground">
                    {t(status)} · {t("games", { count: progress.total })}
                  </p>
                  <p className="font-mono text-xs text-muted-foreground">#{id.slice(0, 8)}</p>
                </div>
                <ChevronRight className="size-5 shrink-0" />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
