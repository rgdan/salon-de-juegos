import type { GameAdapter } from "./index";

export type Connect4Action = { type: "drop"; column: number };

// El API entrega color y símbolo como palabras (`amber`, `sun`...). Aquí se convierten en lo que
// se dibuja: el símbolo siempre acompaña al color para distinguir las fichas sin depender de él.
const GLYPHS: Record<string, string> = { sun: "☀", moon: "☾", circle: "●", diamond: "◆" };
const COLORS: Record<string, string> = {
  amber: "#d97706",
  indigo: "#4f46e5",
  red: "#dc2626",
  purple: "#9333ea",
};

// Ficha de cada asiento según el estilo de la partida; coincide con el motor del backend.
const STYLES = {
  sun_moon: ["sun", "moon"],
  circle_diamond: ["circle", "diamond"],
} as const;

export type TokenStyle = keyof typeof STYLES;

export function playerToken(tokens: string | undefined, seat: number) {
  const style = STYLES[tokens as TokenStyle];
  const symbol = style?.[seat === 0 ? 0 : 1];
  const color = symbol ? COLORS[({ sun: "amber", moon: "indigo", circle: "red", diamond: "purple" } as const)[symbol]] : undefined;
  return symbol ? { symbol, glyph: GLYPHS[symbol], color } : null;
}

export const connect4: GameAdapter = (board, actions, t) => {
  const fullColumns = new Set(
    board.cells.filter(({ row, state }) => row === 0 && state === "filled").map(({ column }) => column),
  );

  return {
    cells: board.cells.map(({ row, column, state, appearance }) => {
      const symbol = appearance?.symbol;
      const name = symbol && symbol in GLYPHS ? t(symbol) : symbol;
      return {
        row,
        column,
        label: t("cell", { row: row + 1, column: column + 1, value: name ?? t(state) }),
        content: (symbol && GLYPHS[symbol]) ?? symbol ?? "",
        color: appearance ? (COLORS[appearance.color] ?? appearance.color) : undefined,
      };
    }),
    controls: board.controls?.map(({ column, enabled }) => {
      const full = fullColumns.has(column);
      return {
        column,
        label: full ? t("columnFull", { column: column + 1 }) : t("drop", { column: column + 1 }),
        content: full ? "×" : "↓",
        enabled: !full && enabled && actions.some((action) => action.type === "drop" && action.column === column),
        action: { type: "drop", column },
      };
    }) ?? [],
    extra: [],
  };
};
