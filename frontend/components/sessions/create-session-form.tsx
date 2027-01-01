"use client";

import { ArrowDown, ArrowUp, ArrowLeft, Plus, X } from "lucide-react";
import { useTranslations } from "next-intl";
import { useRef, useState, type SubmitEvent } from "react";
import { Button } from "@/components/ui/button";
import { createSession, type RoundConfig } from "@/lib/api/sessions";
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

type PlanRound = { id: number; option: number; rows: string; columns: string; toWin: string | null };

// Los campos se guardan como texto para poder borrarlos mientras se escribe.
function sizeError(rows: string, columns: string, toWin: string | null): "sizeRange" | "chainRange" | null {
  const sizes = [rows, columns].map((value) => (value.trim() === "" ? NaN : Number(value)));
  if (sizes.some((size) => !Number.isInteger(size) || size < MIN_SIZE || size > MAX_SIZE)) return "sizeRange";
  const chain = Number(winningLength(rows, columns, toWin));
  return !Number.isInteger(chain) || chain < MIN_SIZE || chain > Math.max(...sizes) ? "chainRange" : null;
}
// El catálogo enumera las configuraciones que acepta actualmente el API.
const FIRST_CONNECT_OPTION = 2;
const options: RoundConfig[] = [
  { game: "memory", config: { pairs: 6 } },
  { game: "memory", config: { pairs: 8 } },
  { game: "connect4", config: { tokens: "sun_moon" } },
  { game: "connect4", config: { tokens: "circle_diamond" } },
];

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
    { id: 0, option: 0, rows: DEFAULT_ROWS, columns: DEFAULT_COLUMNS, toWin: null },
    { id: 1, option: 2, rows: DEFAULT_ROWS, columns: DEFAULT_COLUMNS, toWin: null },
  ]);
  // Los IDs locales permanecen estables al añadir, eliminar y reordenar rondas.
  const nextId = useRef(2);

  // Cualquier cambio del plan invalida el error de un envío anterior.
  function update(next: PlanRound[]) {
    clearError();
    setRounds(next);
  }

  // Una ronda nueva empieza con el tablero clásico, aunque luego cambie de juego.
  function newRound(option: number): PlanRound {
    // Memoria no se juega contra el rival automático.
    if (solo && options[option].game === "memory") option = FIRST_CONNECT_OPTION;
    return { id: nextId.current++, option, rows: DEFAULT_ROWS, columns: DEFAULT_COLUMNS, toWin: null };
  }

  // Solo las rondas de Conecta N tienen tamaño que revisar.
  const sizeProblem = rounds.some(({ option, rows, columns, toWin }) => options[option].game === "connect4" && sizeError(rows, columns, toWin));

  // Al elegir al rival automático, las rondas de Memoria pasan a Conecta N y se avisa del cambio.
  function chooseMode(next: boolean) {
    if (next === solo) return;
    clearError();
    setSolo(next);
    const hadMemory = next && rounds.some(({ option }) => options[option].game === "memory");
    setConverted(hadMemory);
    if (hadMemory) setRounds(rounds.map((row) => options[row.option].game === "memory" ? { ...row, option: FIRST_CONNECT_OPTION } : row));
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
    // El tamaño elegido viaja dentro de la configuración de cada ronda de Conecta N.
    const plan = rounds.map(({ option, rows, columns, toWin }): RoundConfig => {
      const item = options[option];
      return item.game === "connect4" ? { ...item, config: { ...item.config, rows: Number(rows), columns: Number(columns), to_win: Number(winningLength(rows, columns, toWin)) } } : item;
    });
    void submit(() => createSession(plan, solo ? "solo" : "two_players"));
  }

  // Conserva las configuraciones existentes al cambiar la cantidad de rondas.
  function resize(count: number) {
    update(Array.from({ length: count }, (_, index) => rounds[index] ?? newRound(0)));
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
                {rounds.map(({ id, option, rows, columns, toWin }, index) => {
                  const number = index + 1;
                  const selected = options[option];
                  const memory = selected.game === "memory";
                  const problem = memory ? null : sizeError(rows, columns, toWin);
                  // Cada ronda conserva sus propias medidas al editar otra.
                  const setSize = (field: "rows" | "columns" | "toWin", value: string) => update(rounds.map((row, i) => i === index ? { ...row, [field]: value } : row));
                  // Solo reemplaza la configuración de la fila que se está editando.
                  const choose = (value: number) => update(rounds.map((row, i) => i === index ? { ...row, option: value } : row));
                  return (
                    <li key={id} className={`grid min-w-0 grid-cols-[2.25rem_minmax(0,1fr)] items-start gap-3 border border-border p-3 sm:grid-cols-[3rem_minmax(0,1fr)_auto] sm:p-4 ${memory ? "bg-memory" : "bg-connect"}`}>
                      <span className="text-3xl font-black tracking-tight sm:text-4xl" aria-hidden="true">{String(number).padStart(2, "0")}</span>
                      <div className="grid min-w-0 gap-3 sm:grid-cols-2">
                        <label className="grid min-w-0 gap-1.5 text-sm font-semibold">
                          <span>{t("game")} <span className="sr-only">{number}</span></span>
                          <select className="field" value={selected.game} onChange={/* Cambiar de juego selecciona su primera configuración válida. */ (event) => choose(event.target.value === "memory" ? 0 : 2)}>
                            <option value="memory" disabled={solo}>{gameName("memory")}</option>
                            <option value="connect4">{gameName("connect4")}</option>
                          </select>
                        </label>
                        <label className="grid min-w-0 gap-1.5 text-sm font-semibold">
                          {memory ? t("pairCount") : t("tokenStyle")}
                          <select className="field" value={option} onChange={/* El selector entrega el índice de una configuración del juego actual. */ (event) => choose(Number(event.target.value))}>
                            {options.map((item, value) => item.game === selected.game && (
                              <option key={value} value={value}>{item.game === "memory" ? t("pairs", { count: item.config.pairs }) : t(item.config.tokens)}</option>
                            ))}
                          </select>
                        </label>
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
                        {/* Los tamaños personalizados de Memoria aún no forman parte del contrato del API. */}
                        {memory && <Button variant="outline" disabled className="justify-between whitespace-normal sm:col-span-2">
                          <span>{t("customSize")}</span><small>{t("soon")}</small>
                        </Button>}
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
              {/* Añadir una ronda usa Memoria de seis pares como configuración inicial. */}
              <Button variant="outline" className="w-full min-h-11" disabled={rounds.length === MAX_ROUNDS} onClick={() => update([...rounds, newRound(0)])}><Plus /> {t("add")}</Button>
            </section>
          </div>
          {/* El resumen lee el mismo plan editable y refleja sus cambios antes de enviarlo. */}
          <aside className="grid gap-4 bg-foreground p-6 text-background lg:sticky lg:top-5">
            <p className="text-xs font-bold tracking-widest">{t("summary").toUpperCase()}</p>
            <h2 className="section-title">{t("rounds", { count: rounds.length })}</h2>
            <p className="text-sm font-semibold">{solo ? t("computer") : t("twoPlayers")}</p>
            <ol className="grid max-h-80 list-inside list-decimal gap-2 overflow-auto text-sm">
              {rounds.map(({ id, option, rows, columns, toWin }) => {
                const item = options[option];
                return <li key={id}>{gameName(item.game)} · {item.game === "memory" ? t("pairs", { count: item.config.pairs }) : `${t(item.config.tokens)} · ${t("boardSize", { rows, columns })} · ${t("chainGoal", { count: winningLength(rows, columns, toWin) })}`}</li>;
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
