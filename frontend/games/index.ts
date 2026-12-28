import type { ComponentProps } from "react";
import type { Board } from "@/components/Board";
import type { SessionProjection } from "@/lib/api/sessions";
import { memory, type MemoryAction } from "./memory";
import { connect4, type Connect4Action } from "./connect4";

export type GameAction = MemoryAction | Connect4Action;
export type Game = "memory" | "connect4";

type Round = NonNullable<SessionProjection["round"]>;
type BoardProps = ComponentProps<typeof Board<GameAction>>;
type Translate = (key: string, values?: Record<string, string | number>) => string;

// Los adaptadores convierten la vista autorizada del servidor al tablero común, sin decidir las reglas.
export type GameAdapter = (
  board: Round["board"],
  actions: GameAction[],
  translate: Translate,
) => {
  cells: BoardProps["cells"];
  controls: BoardProps["controls"];
  extra: { action: GameAction; label: string }[];
};

export const gameAdapters: Record<Game, GameAdapter> = { memory, connect4 };
