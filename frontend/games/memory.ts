import type { GameAdapter } from "./index";

export type MemoryAction =
  | { type: "reveal"; row: number; column: number }
  | { type: "hide_pair" };

const SYMBOLS: Record<string, string> = {
  circle: "●", triangle: "▲", square: "■", star: "★",
  diamond: "◆", cross: "✚", heart: "♥", hexagon: "⬢",
  letter_a: "A", letter_b: "B", letter_c: "C", letter_d: "D", letter_e: "E",
  letter_f: "F", letter_g: "G", letter_h: "H", letter_j: "J", letter_k: "K",
};
const COLORS: Record<string, string> = {
  red: "#dc2626", blue: "#2563eb", green: "#15803d", amber: "#b45309",
  purple: "#7e22ce", teal: "#0f766e", orange: "#c2410c", pink: "#be185d",
};

// La apariencia está filtrada por el servidor; cada carta ofrece solo las acciones autorizadas.
export const memory: GameAdapter = (board, actions, t) => ({
  cells: board.cells.map(({ row, column, state, appearance }) => {
    // Las cartas ocultas no revelan apariencia, ni siquiera en la descripción accesible.
    const visible = (state === "revealed" || state === "matched") && appearance;
    const symbol = visible ? SYMBOLS[appearance.symbol] ?? appearance.symbol : "?";
    const value = visible ? t("memoryCard", {
      state: t(state),
      color: t(appearance.color),
      symbol: appearance.symbol.startsWith("letter_") ? t("letter", { symbol }) : t(appearance.symbol),
    }) : t("hidden");
    return {
      row,
      column,
      label: t("cell", { row: row + 1, column: column + 1, value }),
      content: symbol,
      revealed: state === "revealed",
      matched: state === "matched",
      color: visible ? COLORS[appearance.color] ?? appearance.color : undefined,
      // El control solo es interactivo si el servidor incluyó reveal para esa posición.
      action: actions.find((action) => action.type === "reveal" && action.row === row && action.column === column),
    };
  }),
  controls: [],
  // Ocultar el par fallido es una acción aparte del tablero.
  extra: actions.filter((action) => action.type === "hide_pair").map((action) => ({
    action,
    label: t("hidePair"),
  })),
});
