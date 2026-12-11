"use client";

import Link from "next/link";
import { useEffect, useState, type CSSProperties } from "react";

import { DOT_RADIUS, DOTS, MAP_HEIGHT, MAP_WIDTH } from "./peru-dots";

/** One real question of the public set and the dots of the chunks it brought back (its top-k). */
export type MapQuery = { id: number; question: string; lit: number[] };

const CYCLE_MS = 5200;

/**
 * Peru drawn with one dot per indexed chunk, in corpus order. It cycles through a few real questions and lights the
 * chunks the system retrieved for each one. Pauses on hover/focus; never cycles under prefers-reduced-motion
 * (the visitor can still switch questions with the buttons).
 */
export function PeruMap({ chunks, topK, queries }: { chunks: number; topK: number; queries: MapQuery[] }) {
  const [active, setActive] = useState(0);
  const [paused, setPaused] = useState(false);
  const [first, setFirst] = useState(true);

  useEffect(() => {
    if (paused || queries.length < 2 || window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const timer = window.setTimeout(() => {
      setFirst(false);
      setActive((i) => (i + 1) % queries.length);
    }, CYCLE_MS + (first ? 900 : 0));
    return () => window.clearTimeout(timer);
  }, [active, paused, first, queries.length]);

  const query = queries[active];
  const lit = new Map(query.lit.map((dot, order) => [dot, order]));
  // the first set waits for the hero to settle; later sets light up right away
  const base = first ? 600 : 0;

  return (
    <figure
      className="relative mx-auto w-full max-w-[16rem] sm:max-w-[25rem]"
      onMouseEnter={() => setPaused(true)}
      onMouseLeave={() => setPaused(false)}
      onFocus={() => setPaused(true)}
      onBlur={() => setPaused(false)}
    >
      <svg viewBox={`0 0 ${MAP_WIDTH} ${MAP_HEIGHT}`} aria-hidden="true" className="h-auto w-full overflow-visible">
        {DOTS.map(([x, y], i) => {
          const order = lit.get(i);
          if (order === undefined) return <circle key={i} cx={x} cy={y} r={DOT_RADIUS} className="fill-dot" />;
          const style = { "--i": order, "--r0": `${DOT_RADIUS}px`, "--base": `${base}ms` } as CSSProperties;
          return (
            <g key={`${active}-${i}`}>
              <circle cx={x} cy={y} r={DOT_RADIUS} className="dot-ping" style={style} />
              <circle cx={x} cy={y} r={DOT_RADIUS} className="dot-lit" style={style} />
            </g>
          );
        })}
      </svg>

      <figcaption className="mt-5">
        <p className="sr-only">
          Silueta del Perú formada por {chunks} puntos, uno por fragmento de norma indexado. Se encienden los {topK}{" "}
          fragmentos que el sistema recuperó para una pregunta real del set.
        </p>
        <div aria-live="polite" className="min-h-[4.75rem] rounded-card border border-line bg-surface/70 p-3 backdrop-blur">
          <p className="eyebrow flex items-center gap-2 text-[0.62rem]">
            <span aria-hidden="true" className="size-1.5 rounded-full bg-accent" />
            Top-{topK} de la pregunta #{query.id}
          </p>
          <p className="mt-1.5 line-clamp-2 text-sm leading-snug">
            <Link href={`/explorador/${query.id}/`} className="transition-colors hover:text-accent">
              “{query.question}”
            </Link>
          </p>
        </div>
        <div className="mt-3 flex items-center justify-between gap-3 font-mono text-[0.68rem] text-muted">
          <span className="inline-flex items-center gap-1.5">
            <span aria-hidden="true" className="size-2 rounded-full bg-dot ring-1 ring-line-strong" />
            {chunks} fragmentos
          </span>
          <span className="flex items-center gap-1" role="group" aria-label="Elegir pregunta de ejemplo">
            {queries.map((q, i) => (
              <button
                key={q.id}
                type="button"
                onClick={() => {
                  setFirst(false);
                  setActive(i);
                }}
                aria-pressed={i === active}
                aria-label={`Pregunta #${q.id}`}
                className="grid h-6 min-w-6 place-items-center px-1"
              >
                <span
                  aria-hidden="true"
                  className={`block h-2 rounded-full transition-all duration-500 ${
                    i === active ? "w-6 bg-accent" : "w-2 bg-line-strong hover:bg-muted"
                  }`}
                />
              </button>
            ))}
          </span>
        </div>
      </figcaption>
    </figure>
  );
}
