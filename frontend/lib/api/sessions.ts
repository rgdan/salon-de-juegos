import { request } from "./client";

import type { GameAction, Game } from "@/games";

type Seat = 0 | 1;
type Score = { seat: Seat; points: number };

export type RoundConfig =
  | { game: "memory"; config: { pairs: 6 | 8 } }
  | { game: "connect4"; config: { tokens: "sun_moon" | "circle_diamond" } };

export type Cell = {
  row: number;
  column: number;
  state: "hidden" | "revealed" | "matched" | "empty" | "filled";
  appearance: { color: string; symbol: string } | null;
};

type Result = { outcome: "win" | "draw"; winner_seat: Seat | null };

export type SessionSummary = {
  id: string;
  revision: number;
  status: "waiting" | "active" | "suspended" | "cancelled" | "finished";
  players: { seat: Seat; nick: string | null }[];
  progress: { index: number; total: number };
  scores: Score[];
  result: Result | null;
};

export type SessionProjection = SessionSummary & {
  code: string | null;
  phase: "playing" | "between_rounds" | null;
  viewer_seat: Seat;
  next_game: Game | null;
  round: {
    game: Game;
    config: { pairs?: 6 | 8; tokens?: "sun_moon" | "circle_diamond" };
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

export function createSession(rounds: RoundConfig[]) {
  return request<SessionProjection>("/sessions/", { rounds });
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

export function submitMove(id: string, revision: number, action: GameAction, userId: string) {
  return request<SessionProjection>(`/sessions/${encodeURIComponent(id)}/moves/`, { revision, action }, "POST", userId);
}

export function advanceSession(id: string, revision: number, userId: string) {
  return request<SessionProjection>(
    `/sessions/${encodeURIComponent(id)}/actions/`,
    { revision, type: "advance" },
    "POST",
    userId,
  );
}

export type LifecycleAction = "suspend" | "resume" | "cancel";

export function sessionAction(id: string, revision: number, type: LifecycleAction, userId: string) {
  return request<SessionProjection>(`/sessions/${encodeURIComponent(id)}/actions/`, { revision, type }, "POST", userId);
}
