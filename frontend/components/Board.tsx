import { Button } from "@/components/ui/button";

type BoardCell<Action> = {
  row: number;
  column: number;
  label: string;
  content: string;
  action?: Action;
};

type BoardProps<Action> = {
  rows: number;
  columns: number;
  cells: BoardCell<Action>[];
  onAction: (action: Action) => void;
};

export function Board<Action>({ rows, columns, cells, onAction }: BoardProps<Action>) {
  return (
    <div
      className="grid gap-2"
      style={{
        gridTemplateColumns: `repeat(${columns}, minmax(0, 1fr))`,
        gridTemplateRows: `repeat(${rows}, minmax(0, 1fr))`,
      }}
    >
      {cells.map(({ row, column, label, content, action }) => {
        const position = { gridRow: row + 1, gridColumn: column + 1 };
        const key = `${row}:${column}`;

        if (action === undefined) {
          return (
            <div
              key={key}
              role="img"
              aria-label={label}
              className="grid aspect-square place-items-center rounded-lg bg-muted"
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
  );
}
