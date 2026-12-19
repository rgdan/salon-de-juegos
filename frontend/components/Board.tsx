import { Button } from "@/components/ui/button";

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
  rows: number;
  columns: number;
  cells: BoardCell<Action>[];
  controls?: ColumnControl<Action>[];
  onAction: (action: Action) => void;
};

export function Board<Action>({ rows, columns, cells, controls, onAction }: BoardProps<Action>) {
  const gridTemplateColumns = `repeat(${columns}, minmax(0, 1fr))`;
  const orderedCells = [...cells].sort((a, b) => a.row - b.row || a.column - b.column);

  return (
    <div className="space-y-1 sm:space-y-2">
      {controls?.length ? (
        <div className="grid gap-1 sm:gap-2" style={{ gridTemplateColumns }}>
          {[...controls].sort((a, b) => a.column - b.column).map((control) => (
            <Button
              key={control.column}
              type="button"
              variant="outline"
              aria-label={control.label}
              className="h-11 min-w-0 px-0"
              style={{ gridColumn: control.column + 1, gridRow: 1 }}
              disabled={!control.enabled}
              onClick={() => onAction(control.action)}
            >
              {control.content}
            </Button>
          ))}
        </div>
      ) : null}

      <div
        className="grid gap-1 sm:gap-2"
        style={{
          gridTemplateColumns,
          gridTemplateRows: `repeat(${rows}, minmax(0, 1fr))`,
        }}
      >
        {orderedCells.map(({ row, column, label, content, color, action }) => {
          const position = { gridRow: row + 1, gridColumn: column + 1, color };
          const key = `${row}:${column}`;

          if (action === undefined) {
            return (
              <div
                key={key}
                role="img"
                aria-label={label}
                className="grid aspect-square place-items-center rounded-lg bg-muted text-lg"
                style={position}
              >
                {content}
              </div>
            );
          }

          return (
            <Button
              key={key}
              type="button"
              variant="outline"
              aria-label={label}
              className="aspect-square h-auto w-full text-lg"
              style={position}
              onClick={() => onAction(action)}
            >
              {content}
            </Button>
          );
        })}
      </div>
    </div>
  );
}
