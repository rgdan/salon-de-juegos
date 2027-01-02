"use client";

import { ArrowDown, ArrowUp, ArrowLeft, Plus, X } from "lucide-react";
import { useTranslations } from "next-intl";
import { useRef, useState, type SubmitEvent } from "react";
import { Button } from "@/components/ui/button";
import { createSession, type MemorySize, type RoundConfig } from "@/lib/api/sessions";
import { MemorySizeFields, memorySummary } from "./memory-size-fields";
import type { Admission } from "./use-session-admission";

const MIN_ROUNDS = 2;
const MAX_ROUNDS = 20;
// El servidor valida el tamaño de Conecta N; estas reglas solo avisan antes de enviar.
const MIN_SIZE = 3;
const MAX_SIZE = 20;
const DEFAULT_ROWS = "6";
const DEFAULT_COLUMNS = "7";
// Sin un objetivo elegido, la cadena clásica es de cuatro salvo en 3 × 3.
function winningLength(rows: string, columns: string, toWin: string | null) {
  return toWin ?? (Number(rows) === 3 && Number(columns) === 3 ? "3" : "4");
}

const tokenStyles = ["sun_moon", "circle_diamond"] as const;
type PlanRound = {
  id: number;
  game: RoundConfig["game"];
  memorySize: MemorySize;
  tokens: typeof tokenStyles[number];
  rows: string;
  columns: string;
  toWin: string | null;
};

function newRound(id: number, game: PlanRound["game"] = "memory"): PlanRound {
  return {
    id, game, memorySize: { rows: 3, columns: 4 },
    tokens: "sun_moon", rows: DEFAULT_ROWS, columns: DEFAULT_COLUMNS, toWin: null,
  };
}

// Los campos se guardan como texto para poder borrarlos mientras se escribe.
function sizeError(rows: string, columns: string, toWin: string | null): "sizeRange" | "chainRange" | null {
  const sizes = [rows, columns].map((value) => (value.trim() === "" ? NaN : Number(value)));
  if (sizes.some((size) => !Number.isInteger(size) || size < MIN_SIZE || size > MAX_SIZE)) return "sizeRange";
  const chain = Number(winningLength(rows, columns, toWin));
  return !Number.isInteger(chain) || chain < MIN_SIZE || chain > Math.max(...sizes) ? "chainRange" : null;
}
type Props = { admission: Admission; onCancel: () => void };

// El anfitrión prepara un plan ordenado de rondas; el servidor crea las partidas cuando se necesitan.
export function CreateSessionForm({ admission, onCancel }: Props) {
  const t = useTranslations("Lobby");
  const gameName = useTranslations("Session");
  const { sending, submit, error, clearError } = admission;
  // En modo individual el rival es automático y todas las rondas son de Conecta N.
  const [solo, setSolo] = useState(false);
  const [converted, setConverted] = useState(false);
  const [rounds, setRounds] = useState<PlanRound[]>([
    newRound(0), newRound(1, "connect4"),
  ]);
  // Los IDs locales permanecen estables al añadir, eliminar y reordenar rondas.
  const nextId = useRef(2);

  // Cualquier cambio del plan invalida el error de un envío anterior.
  function update(next: PlanRound[]) {
    clearError();
    setRounds(next);
  }

  const sizeProblem = rounds.some(({ game, memorySize, rows, columns, toWin }) =>
    game === "memory" ? memorySize.rows * memorySize.columns % 2 !== 0 : sizeError(rows, columns, toWin)
  );

  // Al elegir al rival automático, las rondas de Memoria pasan a Conecta N y se avisa del cambio.
  function chooseMode(next: boolean) {
    if (next === solo) return;
    clearError();
    setSolo(next);
    const hadMemory = next && rounds.some(({ game }) => game === "memory");
    setConverted(hadMemory);
    if (hadMemory) setRounds(rounds.map((row) => row.game === "memory" ? { ...row, game: "connect4" } : row));
  }

  // Mueve la ronda completa para conservar su configuración al reordenar.
  function move(index: number, offset: -1 | 1) {
    const next = [...rounds];
    const [item] = next.splice(index, 1);
    next.splice(index + offset, 0, item);
    update(next);
  }

  // El API recibe el plan en el orden elegido, sin los IDs que solo usa React.
  function create(event: SubmitEvent<HTMLFormElement>) {
    // Se evita el envío HTML tradicional porque la sesión se crea mediante el API.
    event.preventDefault();
    if (rounds.length < MIN_ROUNDS || rounds.length > MAX_ROUNDS || sizeProblem) return;
    const plan = rounds.map(({ game, memorySize, tokens, rows, columns, toWin }): RoundConfig => {
      if (game === "memory") return { game, config: memorySize };
      return { game, config: { tokens, rows: Number(rows), columns: Number(columns), to_win: Number(winningLength(rows, columns, toWin)) } };
    });
    void submit(() => createSession(plan, solo ? "solo" : "two_players"));
  }

  // Conserva las configuraciones existentes al cambiar la cantidad de rondas.
  function resize(count: number) {
    update(Array.from({ length: count }, (_, index) => rounds[index] ?? newRound(nextId.current++, solo ? "connect4" : "memory")));
  }

  return (
    <>
      <Button variant="outline" disabled={sending} onClick={onCancel}><ArrowLeft /> {gameName("back")}</Button>
      <header className="my-7 space-y-3">
        <h1 className="page-title">{t("setupHeadline")}</h1>
        <p className="text-muted-foreground">{t("setupIntro")}</p>
      </header>
      <form onSubmit={create} aria-busy={sending}>
        <fieldset disabled={sending} className="grid min-w-0 items-start gap-7 lg:grid-cols-[minmax(0,1fr)_320px]">
          <legend className="sr-only">{t("title")}</legend>
          <div className="grid min-w-0 gap-6">
            {/* Dos jugadores sigue disponible; contra la computadora solo ofrece Conecta N. */}
            <section className="grid gap-3">
              <h2 className="section-title">{t("players")}</h2>
              <div className="grid gap-2 sm:grid-cols-2">
                <Button variant="outline" aria-pressed={!solo} onClick={() => chooseMode(false)}
                  className={`min-h-16 justify-between whitespace-normal font-semibold ${solo ? "" : "border-2 border-primary bg-memory"}`}>
                  {t("twoPlayers")} <span>1 vs 2</span>
                </Button>
                <Button variant="outline" aria-pressed={solo} onClick={() => chooseMode(true)}
                  className={`min-h-16 justify-between whitespace-normal font-semibold ${solo ? "border-2 border-primary bg-memory" : ""}`}>
                  <span>{t("computer")}</span> <span>1 vs PC</span>
                </Button>
              </div>
              {converted && <p role="status" className="text-sm font-semibold">{t("soloOnlyConnect")}</p>}
            </section>
            <section className="grid gap-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <h2 className="section-title">{t("lineup")}</h2>
                <label className="flex items-center gap-2 text-sm font-semibold">
                  {t("roundCount")}
                  <select className="field w-20" value={rounds.length} onChange={/* Convierte el valor HTML a número y conserva las rondas que caben en el nuevo tamaño. */ (event) => resize(Number(event.target.value))}>
                    {Array.from({ length: MAX_ROUNDS - MIN_ROUNDS + 1 }, (_, i) => i + MIN_ROUNDS).map(n => <option key={n} value={n}>{n}</option>)}
                  </select>
                </label>
              </div>
              <p className="text-muted-foreground">{t("range", { min: MIN_ROUNDS, max: MAX_ROUNDS })}</p>
              <ol className="grid gap-3">
                {rounds.map(({ id, game, memorySize, tokens, rows, columns, toWin }, index) => {
                  const number = index + 1;
                  const memory = game === "memory";
                  const problem = memory ? null : sizeError(rows, columns, toWin);
                  const change = (fields: Partial<PlanRound>) =>
                    update(rounds.map((row, i) => i === index ? { ...row, ...fields } : row));
                  const setSize = (field: "rows" | "columns" | "toWin", value: string) => change({ [field]: value });
                  return (
                    <li key={id} className={`grid min-w-0 grid-cols-[2.25rem_minmax(0,1fr)] items-start gap-3 border border-border p-3 sm:grid-cols-[3rem_minmax(0,1fr)_auto] sm:p-4 ${memory ? "bg-memory" : "bg-connect"}`}>
                      <span className="text-3xl font-black tracking-tight sm:text-4xl" aria-hidden="true">{String(number).padStart(2, "0")}</span>
                      <div className="grid min-w-0 gap-3 sm:grid-cols-2">
                        <label className="grid min-w-0 gap-1.5 text-sm font-semibold">
                          <span>{t("game")} <span className="sr-only">{number}</span></span>
                          <select className="field" value={game} onChange={event => change({ game: !solo && event.target.value === "memory" ? "memory" : "connect4" })}>
                            <option value="memory" disabled={solo}>{gameName("memory")}</option>
                            <option value="connect4">{gameName("connect4")}</option>
                          </select>
                        </label>
                        {memory ? (
                          <MemorySizeFields size={memorySize} number={number} onChange={size => change({ memorySize: size })} />
                        ) : (
                          <label className="grid min-w-0 gap-1.5 text-sm font-semibold">
                            {t("tokenStyle")}
                            <select className="field" value={tokens} onChange={event => change({ tokens: tokenStyles[event.target.selectedIndex] })}>
                              {tokenStyles.map(style => <option key={style} value={style}>{t(style)}</option>)}
                            </select>
                          </label>
                        )}
                        {!memory && (
                          <div className="grid min-w-0 grid-cols-2 gap-3 sm:col-span-2 sm:grid-cols-3">
                            {([["rows", "boardRows", rows], ["columns", "boardColumns", columns]] as const).map(([field, label, value]) => (
                              <label key={field} className="grid min-w-0 gap-1.5 text-sm font-semibold">
                                <span>{t(label)} <span className="sr-only">{number}</span></span>
                                <input className="field" type="number" inputMode="numeric" min={MIN_SIZE} max={MAX_SIZE} step={1} value={value}
                                  aria-invalid={problem !== null} aria-describedby={`size-${id}`}
                                  onChange={/* El texto se conserva tal cual; el servidor decide si el tamaño es válido. */ (event) => setSize(field, event.target.value)} />
                              </label>
                            ))}
                            <label className="col-span-2 grid min-w-0 gap-1.5 text-sm font-semibold sm:col-span-1">
                              <span>{t("chainLength")} <span className="sr-only">{number}</span></span>
                              <input className="field" type="number" inputMode="numeric" min={MIN_SIZE} max={Math.max(Number(rows), Number(columns)) || MAX_SIZE} step={1}
                                value={winningLength(rows, columns, toWin)} aria-invalid={problem === "chainRange"} aria-describedby={`size-${id}`}
                                onChange={(event) => setSize("toWin", event.target.value)} />
                            </label>
                            <p id={`size-${id}`} role={problem ? "alert" : undefined}
                              className={`col-span-full text-sm ${problem ? "font-semibold text-destructive" : "text-muted-foreground"}`}>
                              {t(problem ?? "sizeHint", { min: MIN_SIZE, max: MAX_SIZE, chain: Math.max(Number(rows), Number(columns)) })}
                            </p>
                          </div>
                        )}
                      </div>
                      {/* El orden del plan se cambia por posición; los límites impiden salir de la lista. */}
                      <div className="col-start-2 flex justify-end gap-1 sm:col-start-3 sm:flex-col">
                        <Button variant="outline" size="icon" aria-label={t("up", { number })} disabled={index === 0} onClick={() => move(index, -1)}><ArrowUp /></Button>
                        <Button variant="outline" size="icon" aria-label={t("down", { number })} disabled={index === rounds.length - 1} onClick={() => move(index, 1)}><ArrowDown /></Button>
                        <Button variant="outline" size="icon" aria-label={t("remove", { number })} disabled={rounds.length === MIN_ROUNDS} onClick={() => update(rounds.filter(row => row.id !== id))}><X /></Button>
                      </div>
                    </li>
                  );
                })}
              </ol>
              {/* Las rondas nuevas respetan el modo de juego y su configuración inicial. */}
              <Button variant="outline" className="w-full min-h-11" disabled={rounds.length === MAX_ROUNDS} onClick={() => update([...rounds, newRound(nextId.current++, solo ? "connect4" : "memory")])}><Plus /> {t("add")}</Button>
            </section>
          </div>
          {/* El resumen lee el mismo plan editable y refleja sus cambios antes de enviarlo. */}
          <aside className="grid gap-4 bg-foreground p-6 text-background lg:sticky lg:top-5">
            <p className="text-xs font-bold tracking-widest">{t("summary").toUpperCase()}</p>
            <h2 className="section-title">{t("rounds", { count: rounds.length })}</h2>
            <p className="text-sm font-semibold">{solo ? t("computer") : t("twoPlayers")}</p>
            <ol className="grid max-h-80 list-inside list-decimal gap-2 overflow-auto text-sm">
              {rounds.map(({ id, game, memorySize, tokens, rows, columns, toWin }) => {
                const description = game === "memory"
                  ? memorySummary(memorySize, t)
                  : `${t(tokens)} · ${t("boardSize", { rows, columns })} · ${t("chainGoal", { count: winningLength(rows, columns, toWin) })}`;
                return <li key={id}>{gameName(game)} · {description}</li>;
              })}
            </ol>
            {error && <p role="alert" className="bg-connect p-3 text-sm text-foreground">{error}</p>}
            <Button type="submit" variant="outline" className="min-h-11 w-full text-foreground" disabled={sending || sizeProblem}>{sending ? t("creating") : t("create")} ↗</Button>
            <p className="text-sm">{t(solo ? "soloHint" : "inviteHint")}</p>
          </aside>
        </fieldset>
      </form>
    </>
  );
}
