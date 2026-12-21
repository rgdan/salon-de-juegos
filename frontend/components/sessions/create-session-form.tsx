"use client";

import { ArrowDown, ArrowUp, Plus, Trash2 } from "lucide-react";
import { useTranslations } from "next-intl";
import { useRef, useState, type SubmitEvent } from "react";
import { Button } from "@/components/ui/button";
import { createSession, type RoundConfig } from "@/lib/api/sessions";
import type { Admission } from "./use-session-admission";

const MIN_ROUNDS = 2;
const MAX_ROUNDS = 20;
const options: RoundConfig[] = [
  { game: "memory", config: { pairs: 6 } },
  { game: "memory", config: { pairs: 8 } },
  { game: "connect4", config: { tokens: "sun_moon" } },
  { game: "connect4", config: { tokens: "circle_diamond" } },
];

type Props = { admission: Admission; onCancel: () => void };

export function CreateSessionForm({ admission, onCancel }: Props) {
  const t = useTranslations("Lobby");
  const gameName = useTranslations("Session");
  const { sending, submit, error, clearError } = admission;
  const [rounds, setRounds] = useState([
    { id: 0, option: 0 },
    { id: 1, option: 2 },
  ]);
  const nextId = useRef(2);

  function update(next: typeof rounds) {
    clearError();
    setRounds(next);
  }

  function move(index: number, offset: -1 | 1) {
    const next = [...rounds];
    const [item] = next.splice(index, 1);
    next.splice(index + offset, 0, item);
    update(next);
  }

  function create(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault();
    if (rounds.length < MIN_ROUNDS || rounds.length > MAX_ROUNDS) return;
    void submit(() => createSession(rounds.map(({ option }) => options[option])));
  }

  return (
    <form onSubmit={create} aria-busy={sending} className="rounded-xl border bg-card p-5 shadow-sm">
      <fieldset disabled={sending} className="min-w-0 space-y-4">
        <legend className="text-lg font-semibold">{t("title")}</legend>
        <p className="text-sm text-muted-foreground">
          {t("range", { min: MIN_ROUNDS, max: MAX_ROUNDS })}
        </p>
        <ol className="divide-y">
          {rounds.map(({ id, option }, index) => {
            const number = index + 1;
            return (
              <li key={id} className="flex flex-wrap items-center gap-2 py-2">
                <label className="flex min-w-0 flex-[1_1_16rem] items-center gap-2 text-sm">
                  <span className="sr-only">{t("round", { number })}</span>
                  <span aria-hidden className="w-5 text-right tabular-nums">{number}.</span>
                  <select
                    className="h-10 min-w-0 flex-1 rounded-lg border bg-background px-2"
                    value={option}
                    onChange={(event) => {
                      const next = [...rounds];
                      next[index] = { id, option: Number(event.target.value) };
                      update(next);
                    }}
                  >
                    {options.map((item, value) => (
                      <option key={value} value={value}>
                        {gameName(item.game)} · {item.game === "memory"
                          ? t("pairs", { count: item.config.pairs })
                          : t(item.config.tokens)}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="ml-auto flex gap-1">
                  <Button type="button" variant="ghost" size="icon" aria-label={t("up", { number })}
                    disabled={index === 0} onClick={() => move(index, -1)}>
                    <ArrowUp />
                  </Button>
                  <Button type="button" variant="ghost" size="icon" aria-label={t("down", { number })}
                    disabled={index === rounds.length - 1} onClick={() => move(index, 1)}>
                    <ArrowDown />
                  </Button>
                  <Button type="button" variant="ghost" size="icon" aria-label={t("remove", { number })}
                    disabled={rounds.length === MIN_ROUNDS} onClick={() => update(rounds.filter(row => row.id !== id))}>
                    <Trash2 />
                  </Button>
                </div>
              </li>
            );
          })}
        </ol>
        <Button type="button" variant="outline" className="w-full" disabled={rounds.length === MAX_ROUNDS}
          onClick={() => update([...rounds, { id: nextId.current++, option: 0 }])}>
          <Plus /> {t("add")}
        </Button>
        {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
        <div className="flex flex-wrap justify-end gap-2">
          <Button type="button" variant="ghost" onClick={onCancel}>{t("cancel")}</Button>
          <Button type="submit" disabled={sending}>{sending ? t("creating") : t("create")}</Button>
        </div>
      </fieldset>
    </form>
  );
}
