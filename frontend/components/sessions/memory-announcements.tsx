import { useLayoutEffect, useRef } from "react";
import type { GameAdapter } from "@/games";

type Props = { cells: ReturnType<GameAdapter>["cells"] };

export function MemoryAnnouncements({ cells }: Props) {
  const region = useRef<HTMLDivElement>(null);
  const previous = useRef<Map<string, boolean> | null>(null);

  useLayoutEffect(() => {
    const visible = new Map<string, boolean>();
    const changes: string[] = [];
    for (const { row, column, label, revealed, matched } of cells) {
      if (!revealed && !matched) continue;
      const key = `${row}:${column}`;
      visible.set(key, !!matched);
      // Al reabrir, solo se anuncian las cartas que siguen reveladas.
      if (previous.current ? previous.current.get(key) !== !!matched : revealed) changes.push(label);
    }
    // Al ocultar el par, se borra el anuncio anterior antes de pintar el tablero.
    if (region.current && (changes.length || visible.size < (previous.current?.size ?? 0))) {
      region.current.textContent = changes.join(". ");
    }
    previous.current = visible;
  }, [cells]);

  return <div ref={region} className="sr-only" role="status" aria-live="polite" aria-atomic="true" />;
}
