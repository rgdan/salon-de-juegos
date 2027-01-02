import { request } from "./client";

import type { GameAction, Game } from "@/games";

type Seat = 0 | 1;
type Score = { seat: Seat; points: number };

export type RoundConfig =
  | { game: "memory"; config: { pairs: 6 | 8 } }
  | { game: "connect4"; config: { tokens: "sun_moon" | "circle_diamond"; rows?: number; columns?: number; to_win?: number } };

export type Cell = {
  row: number;
  column: number;
  state: "hidden" | "revealed" | "matched" | "empty" | "filled";
  appearance: { color: string; symbol: string } | null;
};

type Result = { outcome: "win" | "draw"; winner_seat: Seat | null };

// El listado muestra metadatos y puntuación sin cargar el tablero de cada partida.
export type SessionSummary = {
  id: string;
  revision: number;
  status: "waiting" | "active" | "suspended" | "cancelled" | "finished";
  players: { seat: Seat; nick: string | null; automatic?: boolean }[];
  progress: { index: number; total: number };
  scores: Score[];
  result: Result | null;
};

// La vista de una sesión contiene exclusivamente lo visible para el asiento autenticado.
export type SessionProjection = SessionSummary & {
  code: string | null;
  phase: "playing" | "between_rounds" | null;
  viewer_seat: Seat;
  next_game: Game | null;
  round: {
    game: Game;
    // Las rondas creadas antes de poder elegir el tamaño pueden omitir las dimensiones y el objetivo de victoria.
    config: { pairs?: 6 | 8; tokens?: "sun_moon" | "circle_diamond"; rows?: number; columns?: number; to_win?: number };
    step: "play" | "hide_pending" | "over";
    turn: Seat | null;
    score: Score[] | null;
    result: (Result & { points: Score[] }) | null;
    available_actions: GameAction[];
    board: {
      rows: number;
      columns: number;
      cells: Cell[];
      controls: { type: "drop"; column: number; enabled: boolean }[] | null;
    };
  } | null;
};

export type SessionMode = "two_players" | "solo";

// Sin modo, el servidor espera a un segundo jugador; el modo individual coloca al rival automático.
export function createSession(rounds: RoundConfig[], mode: SessionMode = "two_players") {
  return request<SessionProjection>("/sessions/", mode === "solo" ? { rounds, mode } : { rounds });
}

export function joinSession(code: string) {
  return request<SessionProjection>("/sessions/join/", { code });
}

export function listSessions(userId: string) {
  return request<{ results: SessionSummary[] }>("/sessions/", undefined, "GET", userId);
}

export function getSession(id: string, userId: string) {
  return request<SessionProjection>(`/sessions/${encodeURIComponent(id)}/`, undefined, "GET", userId);
}

type MoveResponse = SessionProjection & {
  intermediate_rounds?: NonNullable<SessionProjection["round"]>[];
};

// La revisión identifica el estado que vio el jugador al elegir su acción.
export function submitMove(id: string, revision: number, action: GameAction, userId: string) {
  return request<MoveResponse>(`/sessions/${encodeURIComponent(id)}/moves/`, { revision, action }, "POST", userId);
}

export type LifecycleAction = "suspend" | "resume" | "cancel" | "advance";

export function sessionAction(id: string, revision: number, type: LifecycleAction, userId: string) {
  return request<SessionProjection>(`/sessions/${encodeURIComponent(id)}/actions/`, { revision, type }, "POST", userId);
}
