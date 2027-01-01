import { useTranslations } from "next-intl";
import { useId } from "react";
import type { MemorySize } from "@/lib/api/sessions";

export function memorySummary(size: MemorySize, t: ReturnType<typeof useTranslations<"Lobby">>) {
  const cards = size.rows * size.columns;
  const board = t("boardSize", size);
  const count = t("cards", { count: cards });
  return cards % 2 ? `${board} · ${count}` : `${board} · ${count} · ${t("pairs", { count: cards / 2 })}`;
}

type Props = { size: MemorySize; number: number; onChange: (size: MemorySize) => void };

export function MemorySizeFields({ size, number, onChange }: Props) {
  const t = useTranslations("Lobby");
  const hint = useId();
  const odd = size.rows * size.columns % 2 !== 0;
  return (
    <div className="grid min-w-0 grid-cols-2 gap-3 sm:col-span-2">
      {(["rows", "columns"] as const).map(field => (
        <label key={field} className="grid min-w-0 gap-1.5 text-sm font-semibold">
          <span>{t(field === "rows" ? "boardRows" : "boardColumns")} <span className="sr-only">{number}</span></span>
          <select className="field" value={size[field]} aria-invalid={odd} aria-describedby={hint}
            onChange={event => onChange({ ...size, [field]: Number(event.target.value) })}>
            {[3, 4, 5, 6].map(n => <option key={n} value={n}>{n}</option>)}
          </select>
        </label>
      ))}
      <p id={hint} role="status" className={`col-span-full text-sm ${odd ? "font-semibold text-destructive" : "text-muted-foreground"}`}>
        {memorySummary(size, t)}{odd && ` — ${t("oddBoard")}`}
      </p>
    </div>
  );
}
