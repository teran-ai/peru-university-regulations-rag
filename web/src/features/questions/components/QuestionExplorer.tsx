"use client";

import Link from "next/link";
import { useId, useMemo, useState } from "react";

import { QUESTION_TYPES, VERDICTS } from "@/shared/data/schema";
import { TYPE_LABELS, VERDICT_LABELS } from "@/shared/lib/labels";
import { Tag, VerdictBadge } from "@/shared/ui";

import { EMPTY_FILTERS, filterQuestions, type Filters, type QuestionSummary } from "../model";

const field =
  "w-full rounded-md border border-line bg-surface px-3 py-2 text-sm text-fg placeholder:text-muted";

export function QuestionExplorer({ items, docs }: { items: QuestionSummary[]; docs: string[] }) {
  const [filters, setFilters] = useState<Filters>(EMPTY_FILTERS);
  const results = useMemo(() => filterQuestions(items, filters), [items, filters]);
  const id = useId();
  const set = (patch: Partial<Filters>) => setFilters((f) => ({ ...f, ...patch }));
  const active = JSON.stringify(filters) !== JSON.stringify(EMPTY_FILTERS);

  return (
    <div>
      <form
        role="search"
        aria-label="Filtrar preguntas"
        onSubmit={(e) => e.preventDefault()}
        className="grid gap-3 rounded-lg border border-line bg-sunken p-4 sm:grid-cols-2 lg:grid-cols-4"
      >
        <div className="sm:col-span-2 lg:col-span-1">
          <label htmlFor={`${id}-q`} className="mb-1 block text-sm font-medium">
            Buscar
          </label>
          <input
            id={`${id}-q`}
            type="search"
            value={filters.query}
            onChange={(e) => set({ query: e.target.value })}
            placeholder="p. ej. tesis, diploma, 30"
            className={field}
          />
        </div>
        <div>
          <label htmlFor={`${id}-t`} className="mb-1 block text-sm font-medium">
            Tipo
          </label>
          <select
            id={`${id}-t`}
            value={filters.type}
            onChange={(e) => set({ type: e.target.value as Filters["type"] })}
            className={field}
          >
            <option value="">Todos</option>
            {QUESTION_TYPES.map((t) => (
              <option key={t} value={t}>
                {TYPE_LABELS[t]}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor={`${id}-v`} className="mb-1 block text-sm font-medium">
            Calificación
          </label>
          <select
            id={`${id}-v`}
            value={filters.verdict}
            onChange={(e) => set({ verdict: e.target.value as Filters["verdict"] })}
            className={field}
          >
            <option value="">Todas</option>
            {[...VERDICTS, "none" as const].map((v) => (
              <option key={v} value={v}>
                {VERDICT_LABELS[v]}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor={`${id}-d`} className="mb-1 block text-sm font-medium">
            Norma citada
          </label>
          <select
            id={`${id}-d`}
            value={filters.doc}
            onChange={(e) => set({ doc: e.target.value })}
            className={field}
          >
            <option value="">Cualquiera</option>
            {docs.map((d) => (
              <option key={d} value={d}>
                {d}
              </option>
            ))}
          </select>
        </div>
      </form>

      <div className="mt-4 flex items-center justify-between text-sm text-muted">
        <p aria-live="polite">
          {results.length} de {items.length} preguntas
        </p>
        {active && (
          <button
            type="button"
            onClick={() => setFilters(EMPTY_FILTERS)}
            className="rounded px-2 py-1 text-accent underline underline-offset-2"
          >
            Limpiar filtros
          </button>
        )}
      </div>

      {results.length === 0 ? (
        <p className="mt-6 rounded-lg border border-dashed border-line p-6 text-center text-muted">
          Ninguna pregunta coincide con los filtros.
        </p>
      ) : (
        <ul className="mt-3 divide-y divide-line rounded-lg border border-line bg-surface">
          {results.map((q) => (
            <li key={q.id}>
              <Link
                href={`/explorador/${q.id}/`}
                className="flex flex-col gap-2 p-4 hover:bg-sunken sm:flex-row sm:items-start sm:justify-between"
              >
                <span>
                  <span className="mr-2 font-mono text-sm text-muted">#{q.id}</span>
                  {q.question}
                </span>
                <span className="flex shrink-0 flex-wrap items-center gap-2">
                  <Tag>{TYPE_LABELS[q.type]}</Tag>
                  <VerdictBadge verdict={q.verdict} />
                </span>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
