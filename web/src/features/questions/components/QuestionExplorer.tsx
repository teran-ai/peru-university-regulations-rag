"use client";

import Link from "next/link";
import { useId, useMemo, useState } from "react";

import { QUESTION_TYPES, VERDICTS, type Verdict } from "@/shared/data/schema";
import { TYPE_LABELS, VERDICT_LABELS } from "@/shared/lib/labels";
import { Tag, VerdictBadge, cx } from "@/shared/ui";

import { EMPTY_FILTERS, filterQuestions, type Filters, type QuestionSummary } from "../model";

const select =
  "h-full w-full appearance-none rounded-xl border border-line bg-surface py-2.5 pr-9 pl-3.5 text-sm text-fg transition-colors hover:border-line-strong";

const VERDICT_TONE: Record<Verdict | "none", string> = {
  ok: "bg-ok",
  partial: "bg-partial",
  fail: "bg-fail",
  none: "bg-line-strong",
};

function Chevron() {
  return (
    <svg
      aria-hidden="true"
      viewBox="0 0 12 8"
      className="pointer-events-none absolute top-1/2 right-3.5 w-3 -translate-y-1/2 text-muted"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
    >
      <path d="M1 1.5l5 5 5-5" />
    </svg>
  );
}

export function QuestionExplorer({ items, docs }: { items: QuestionSummary[]; docs: string[] }) {
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const results = useMemo(() => filterQuestions(items, filters), [items, filters]);
  // chip counts follow every filter except the grade itself
  const counts = useMemo(() => {
    const base = filterQuestions(items, { ...filters, verdict: "" });
    const by = (v: Verdict | "none") => base.filter((q) => (q.verdict ?? "none") === v).length;
    return { all: base.length, ok: by("ok"), partial: by("partial"), fail: by("fail"), none: by("none") };
  }, [items, filters]);
  const id = useId();
  const set = (patch: Partial<Filters>) => setFilters((f) => ({ ...f, ...patch }));
  const active = JSON.stringify(filters) !== JSON.stringify(EMPTY_FILTERS);
  const chips: { value: Filters["verdict"]; label: string; count: number }[] = [
    { value: "", label: "Todas", count: counts.all },
    ...VERDICTS.map((v) => ({ value: v, label: VERDICT_LABELS[v], count: counts[v] })),
    ...(counts.none ? [{ value: "none" as const, label: VERDICT_LABELS.none, count: counts.none }] : []),
  ];

  return (
    <div>
      <form
        role="search"
        aria-label="Filtrar preguntas"
        onSubmit={(e) => e.preventDefault()}
        className="rounded-card border border-line bg-surface/80 p-4 shadow-card backdrop-blur sm:p-5"
      >
        <div className="grid gap-3 lg:grid-cols-[1.6fr_1fr_1fr]">
          <div className="relative">
            <label htmlFor={`${id}-q`} className="sr-only">
              Buscar
            </label>
            <svg
              aria-hidden="true"
              viewBox="0 0 24 24"
              className="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-muted"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <circle cx="11" cy="11" r="7" />
              <path d="m20 20-3.5-3.5" />
            </svg>
            <input
              id={`${id}-q`}
              type="search"
              value={filters.query}
              onChange={(e) => set({ query: e.target.value })}
              placeholder="Busca por palabra o número: tesis, diploma, 30…"
              className="w-full rounded-xl border border-line bg-bg py-3 pr-4 pl-11 text-fg transition-colors placeholder:text-muted hover:border-line-strong focus:border-accent"
            />
          </div>
          <div className="relative">
            <Chevron />
            <label htmlFor={`${id}-t`} className="sr-only">
              Tipo
            </label>
            <select
              id={`${id}-t`}
              value={filters.type}
              onChange={(e) => set({ type: e.target.value as Filters["type"] })}
              className={select}
            >
              <option value="">Todos los tipos</option>
              {QUESTION_TYPES.map((t) => (
                <option key={t} value={t}>
                  {TYPE_LABELS[t]}
                </option>
              ))}
            </select>
          </div>
          <div className="relative">
            <Chevron />
            <label htmlFor={`${id}-d`} className="sr-only">
              Norma citada
            </label>
            <select
              id={`${id}-d`}
              value={filters.doc}
              onChange={(e) => set({ doc: e.target.value })}
              className={select}
            >
              <option value="">Cualquier norma citada</option>
              {docs.map((d) => (
                <option key={d} value={d}>
                  {d}
                </option>
              ))}
            </select>
          </div>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2" role="group" aria-label="Calificación">
          {chips.map((c) => {
            const on = filters.verdict === c.value;
            return (
              <button
                key={c.value || "all"}
                type="button"
                aria-pressed={on}
                onClick={() => set({ verdict: c.value })}
                className={cx(
                  "inline-flex items-center gap-2 rounded-full border px-3.5 py-1.5 text-sm transition",
                  on
                    ? "border-fg bg-fg text-bg"
                    : "border-line text-muted hover:border-line-strong hover:text-fg",
                )}
              >
                {c.value && (
                  <span aria-hidden="true" className={cx("size-2 rounded-full", VERDICT_TONE[c.value])} />
                )}
                {c.label}
                <span className={cx("font-mono text-xs", on ? "text-bg/70" : "text-muted")}>{c.count}</span>
              </button>
            );
          })}
        </div>
      </form>

      <div className="mt-6 flex min-h-9 items-center justify-between text-sm text-muted">
        <p aria-live="polite">
          <span className="font-medium text-fg">{results.length}</span> de {items.length} preguntas
        </p>
        {active && (
          <button
            type="button"
            onClick={() => setFilters(EMPTY_FILTERS)}
            className="rounded-full px-3 py-1.5 text-accent transition-colors hover:bg-accent-soft"
          >
            Limpiar filtros
          </button>
        )}
      </div>

      {results.length === 0 ? (
        <p className="mt-4 rounded-card border border-dashed border-line-strong p-10 text-center text-muted">
          Ninguna pregunta coincide con los filtros.
        </p>
      ) : (
        <ul className="mt-3 grid gap-4 md:grid-cols-2">
          {results.map((q) => {
            const v = q.verdict ?? "none";
            return (
              <li key={q.id}>
                <Link
                  href={`/explorador/${q.id}/`}
                  className="group relative flex h-full flex-col overflow-hidden rounded-card border border-line bg-surface p-5 shadow-card transition duration-300 hover:-translate-y-0.5 hover:border-line-strong hover:shadow-lift sm:p-6"
                >
                  <span aria-hidden="true" className={cx("absolute inset-y-0 left-0 w-1 opacity-70", VERDICT_TONE[v])} />
                  <span className="flex items-center justify-between gap-3">
                    <span className="font-mono text-xs text-bronze">
                      #{String(q.id).padStart(2, "0")}
                      <span className="text-muted"> · {TYPE_LABELS[q.type]}</span>
                    </span>
                    <VerdictBadge verdict={q.verdict} />
                  </span>
                  <span className="mt-3 line-clamp-4 leading-relaxed text-fg">{q.question}</span>
                  <span className="mt-auto flex flex-wrap items-center gap-1.5 pt-5">
                    {q.docs.length === 0 && <span className="text-xs text-muted">Sin citas</span>}
                    {q.docs.map((d) => (
                      <Tag key={d}>{d}</Tag>
                    ))}
                    <span
                      aria-hidden="true"
                      className="ml-auto text-accent opacity-0 transition duration-300 group-hover:translate-x-0.5 group-hover:opacity-100"
                    >
                      →
                    </span>
                  </span>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
