import { request } from "./client";

export type GameAction =
  | { type: "reveal"; row: number; column: number }
  | { type: "hide_pair" }
  | { type: "drop"; column: number };

type Seat = 0 | 1;
type Game = "memory" | "connect4";

type Cell = {
  row: number;
  column: number;
  state: "hidden" | "revealed" | "matched" | "empty" | "filled";
  appearance: { color: string; symbol: string } | null;
};

type Result = { outcome: "win" | "draw"; winner_seat: Seat | null };

export type SessionProjection = {
  id: string;
  code: string | null;
  revision: number;
  status: "waiting" | "active" | "suspended" | "cancelled" | "finished";
  phase: "playing" | "between_rounds" | null;
  viewer_seat: Seat;
  round: {
    game: Game;
    step: "play" | "hide_pending" | "over";
    turn: Seat | null;
    result: Result | null;
    available_actions: GameAction[];
    board: {
      rows: number;
      columns: number;
      cells: Cell[];
      controls: { type: "drop"; column: number; enabled: boolean }[] | null;
    };
  } | null;
  result: Result | null;
};

export function getSession(id: string) {
  return request<SessionProjection>(`/sessions/${encodeURIComponent(id)}/`);
}

export function submitMove(id: string, revision: number, action: GameAction) {
  return request<SessionProjection>(`/sessions/${encodeURIComponent(id)}/moves/`, { revision, action });
}
