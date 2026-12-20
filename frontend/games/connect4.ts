import type { GameAdapter } from "./index";

export type Connect4Action = { type: "drop"; column: number };

export const connect4: GameAdapter = (board, actions, t) => ({
  cells: board.cells.map(({ row, column, state, appearance }) => ({
    row,
    column,
    label: t("cell", { row: row + 1, column: column + 1, value: appearance?.symbol ?? t(state) }),
    content: appearance?.symbol ?? "",
    color: appearance?.color,
  })),
  controls: board.controls?.map(({ column, enabled }) => ({
    column,
    label: t("drop", { column: column + 1 }),
    content: "↓",
    enabled: enabled && actions.some((action) => action.type === "drop" && action.column === column),
    action: { type: "drop", column },
  })) ?? [],
  extra: [],
});
