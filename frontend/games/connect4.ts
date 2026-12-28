import type { GameAdapter } from "./index";

export type Connect4Action = { type: "drop"; column: number };

// El símbolo acompaña al color para distinguir las fichas con independencia de la percepción del color.
const GLYPHS: Record<string, string> = { sun: "☀", moon: "☾", circle: "●", diamond: "◆" };
const COLORS: Record<string, string> = {
  amber: "#d97706",
  indigo: "#4f46e5",
  red: "#dc2626",
  purple: "#9333ea",
};

// El orden de los dos símbolos debe coincidir con los asientos del motor.
const STYLES = {
  sun_moon: ["sun", "moon"],
  circle_diamond: ["circle", "diamond"],
} as const;

export type TokenStyle = keyof typeof STYLES;

// El marcador usa la misma ficha que representa al asiento dentro del tablero.
export function playerToken(tokens: string | undefined, seat: number) {
  const style = STYLES[tokens as TokenStyle];
  const symbol = style?.[seat === 0 ? 0 : 1];
  const color = symbol ? COLORS[({ sun: "amber", moon: "indigo", circle: "red", diamond: "purple" } as const)[symbol]] : undefined;
  return symbol ? { symbol, glyph: GLYPHS[symbol], color } : null;
}

// Traduce fichas y columnas de la proyección al tablero compartido.
export const connect4: GameAdapter = (board, actions, t) => {
  // Sin espacios en la fila superior, la columna ya no admite una ficha.
  const fullColumns = new Set(
    board.cells.filter(({ row, state }) => row === 0 && state === "filled").map(({ column }) => column),
  );

  // Las fichas visibles se traducen por color y símbolo para dibujar y anunciar cada celda.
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
        // Además del espacio disponible debe existir la acción autorizada por Django.
        enabled: !full && enabled && actions.some((action) => action.type === "drop" && action.column === column),
        action: { type: "drop", column },
      };
    }) ?? [],
    extra: [],
  };
};
