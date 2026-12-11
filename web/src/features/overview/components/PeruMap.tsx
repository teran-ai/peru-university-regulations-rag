import type { CSSProperties } from "react";

import { DOT_RADIUS, DOTS, LIT, MAP_HEIGHT, MAP_WIDTH } from "./peru-dots";

/**
 * Peru drawn with one dot per indexed chunk (331). On load, eight of them light up one after another: the top-8 a
 * question brings back. Pure SVG + CSS (globals.css: .dot-lit, .dot-ping); static under prefers-reduced-motion.
 */
export function PeruMap({ chunks, topK }: { chunks: number; topK: number }) {
  const lit = new Map(LIT.slice(0, topK).map((index, order) => [index, order]));
  return (
    <figure className="relative mx-auto w-full max-w-[15rem] sm:max-w-[25rem]">
      <svg
        viewBox={`0 0 ${MAP_WIDTH} ${MAP_HEIGHT}`}
        role="img"
        aria-labelledby="peru-map-title"
        className="h-auto w-full overflow-visible"
      >
        <title id="peru-map-title">
          {`Silueta del Perú formada por ${chunks} puntos, uno por fragmento de norma indexado; ${topK} de ellos se encienden como los fragmentos que recupera una pregunta.`}
        </title>
        {DOTS.map(([x, y], i) => {
          const order = lit.get(i);
          if (order === undefined) {
            return <circle key={i} cx={x} cy={y} r={DOT_RADIUS} className="fill-dot" />;
          }
          const style = { "--i": order, "--r0": `${DOT_RADIUS}px` } as CSSProperties;
          return (
            <g key={i}>
              <circle cx={x} cy={y} r={DOT_RADIUS} className="dot-ping" style={style} />
              <circle cx={x} cy={y} r={DOT_RADIUS} className="dot-lit" style={style} />
            </g>
          );
        })}
      </svg>
      <figcaption className="mt-4 flex items-center justify-center gap-4 font-mono text-[0.7rem] text-muted">
        <span className="inline-flex items-center gap-1.5">
          <span aria-hidden="true" className="size-2 rounded-full bg-dot ring-1 ring-line-strong" />
          {chunks} fragmentos
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span aria-hidden="true" className="size-2 rounded-full bg-accent" />
          top-{topK} de una pregunta
        </span>
      </figcaption>
    </figure>
  );
}
