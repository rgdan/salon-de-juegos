import type { GameAdapter } from "./index";

export type MemoryAction =
  | { type: "reveal"; row: number; column: number }
  | { type: "hide_pair" };

export const memory: GameAdapter = (board, actions, t) => ({
  cells: board.cells.map(({ row, column, state, appearance }) => ({
    row,
    column,
    label: t("cell", { row: row + 1, column: column + 1, value: appearance?.symbol ?? t(state) }),
    content: appearance?.symbol ?? (state === "hidden" ? "?" : ""),
    color: appearance?.color,
    action: actions.find((action) => action.type === "reveal" && action.row === row && action.column === column),
  })),
  controls: [],
  extra: actions.filter((action) => action.type === "hide_pair").map((action) => ({
    action,
    label: t("hidePair"),
  })),
});
