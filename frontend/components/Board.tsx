import { Button } from "@/components/ui/button";
import type { Game } from "@/games";

type BoardCell<Action> = {
  row: number;
  column: number;
  label: string;
  content: string;
  color?: string;
  action?: Action;
};

type ColumnControl<Action> = {
  column: number;
  label: string;
  content: string;
  enabled: boolean;
  action: Action;
};

type BoardProps<Action> = {
  game: Game;
  rows: number;
  columns: number;
  cells: BoardCell<Action>[];
  controls?: ColumnControl<Action>[];
  onAction: (action: Action) => void;
};

// El tablero común dibuja celdas y controles de cualquier motor con las acciones ya autorizadas.
export function Board<Action>({ game, rows, columns, cells, controls, onAction }: BoardProps<Action>) {
  const gridTemplateColumns = `repeat(${columns}, minmax(0, 1fr))`;
  // Ordena por coordenadas para mantener el mismo orden de lectura visual y accesible.
  const orderedCells = [...cells].sort((a, b) => a.row - b.row || a.column - b.column);
  const connect = game === "connect4";

  return (
    <div className="mx-auto w-full max-w-[530px] space-y-3">
      {/* Solo algunos motores ofrecen controles de columna; Memoria actúa sobre las celdas. */}
      {controls?.length ? (
        <div className="grid gap-1 sm:gap-2" style={{ gridTemplateColumns }}>
          {[...controls].sort((a, b) => a.column - b.column).map((control) => (
            <Button key={control.column} variant="outline" aria-label={control.label}
              className="min-h-11 min-w-0 px-0" style={{ gridColumn: control.column + 1, gridRow: 1 }}
              disabled={!control.enabled} onClick={/* Envía la acción de columna que proporcionó el adaptador. */ () => onAction(control.action)}>
              {control.content}
            </Button>
          ))}
        </div>
      ) : null}

      <div
        className={`grid gap-1.5 sm:gap-2 ${connect ? "rounded-lg bg-primary p-2 shadow-[0_6px_#142e72] sm:p-3" : ""}`}
        style={{ gridTemplateColumns, gridTemplateRows: `repeat(${rows}, minmax(0, 1fr))` }}
      >
        {orderedCells.map(({ row, column, label, content, color, action }) => {
          // CSS Grid cuenta desde uno, mientras las coordenadas del API empiezan en cero.
          const position = {
            gridRow: row + 1, gridColumn: column + 1,
            ...(connect ? { backgroundColor: color, color: color === "#d97706" ? "#18243c" : "white" } : { color }),
          };
          const key = `${row}:${column}`;
          // Cuatro en línea usa fichas circulares; Memoria distingue cartas ocultas y reveladas.
          const cellClass = connect
            ? "grid aspect-square place-items-center rounded-full bg-[#193779] text-xl font-bold shadow-inner sm:text-3xl"
            : `grid aspect-[1.15] place-items-center rounded border text-xl font-bold sm:aspect-[1.3] sm:text-3xl ${color ? "border-border bg-card" : "border-primary bg-primary text-white shadow-[0_3px_#142e72]"}`;

          // Sin acción autorizada, la celda se muestra como contenido, no como botón enfocable.
          if (action === undefined) return (
            <div key={key} role="img" aria-label={label} className={cellClass} style={position}>{content}</div>
          );
          return (
            <button key={key} type="button" aria-label={label}
              className={`${cellClass} min-h-11 transition-transform hover:-translate-y-1 active:scale-[.98] motion-reduce:transform-none`}
              style={position} onClick={/* En Memoria, el clic envía la acción de revelar asociada a esa celda. */ () => onAction(action)}>{content}</button>
          );
        })}
      </div>
    </div>
  );
}
