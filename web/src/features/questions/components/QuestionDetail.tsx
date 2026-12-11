import Link from "next/link";
import type { CSSProperties, ReactNode } from "react";

import type { Chunk, CorpusDoc, Question } from "@/shared/data/schema";
import { CHECK_LABELS, SEGMENT_LABELS, TYPE_LABELS, headingLabel } from "@/shared/lib/labels";
import { answerBlocks, splitCitations } from "@/shared/lib/text";
import { Chevron, ExternalLink, PregeneratedNotice, Section, Tag, VerdictBadge, cx } from "@/shared/ui";

type Props = {
  question: Question;
  chunks: Record<string, Chunk>;
  corpus: CorpusDoc[];
  generatedOn: string;
  prevId?: number;
  nextId?: number;
};

const anchor = (chunkId: string) => `fragmento-${chunkId}`;
const bare = (citation: string) => citation.replace(/^\(|\)$/g, "");

/** Answer text with each citation turned into a link to its fragment in the ranking below. */
function AnswerText({ text, refs }: { text: string; refs: Question["citations"] }) {
  const inline = (line: string) =>
    splitCitations(line, refs).map((part, i) =>
      part.chunkId ? (
        <a
          key={i}
          href={`#${anchor(part.chunkId)}`}
          className="mx-0.5 rounded-md bg-accent-soft box-decoration-clone px-1.5 py-0.5 font-mono text-[0.8em] text-accent ring-1 ring-accent/30 transition hover:ring-accent"
        >
          {part.text}
        </a>
      ) : (
        <span key={i}>{part.text}</span>
      ),
    );
  return (
    <div className="space-y-4 text-[1.05rem] leading-relaxed">
      {answerBlocks(text).map((b, i) =>
        b.kind === "paragraph" ? (
          <p
            key={i}
            className={cx(
              // both are added by the code after the model's text: validity notes and the closing notice
              b.text.startsWith("Nota (") && "rounded-lg bg-partial-soft px-4 py-3 text-sm",
              b.text.startsWith("Información referencial") && "border-t border-line pt-4 text-sm text-muted",
            )}
          >
            {inline(b.text)}
          </p>
        ) : (
          <ul key={i} className="space-y-2.5">
            {b.items.map((item, j) => (
              <li key={j} className="relative pl-5">
                <span aria-hidden="true" className="absolute top-[0.7em] left-0 size-1.5 rounded-full bg-accent" />
                {inline(item)}
              </li>
            ))}
          </ul>
        ),
      )}
    </div>
  );
}

function SideCard({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="rounded-card border border-line bg-surface p-5 shadow-card">
      <h2 className="eyebrow text-[0.68rem]">{title}</h2>
      <div className="mt-3">{children}</div>
    </div>
  );
}

export function QuestionDetail({ question: q, chunks, corpus, generatedOn, prevId, nextId }: Props) {
  const docs = new Map(corpus.map((d) => [d.doc_id, d]));
  const graded = q.grade.status === "inherited";
  const topScore = Math.max(...q.retrieved.map((r) => r.score), 0.0001);
  const refs = q.retrieved.map((r) => ({ citation: chunks[r.chunk_id].citation, chunk_id: r.chunk_id }));
  const rank = new Map(q.retrieved.map((r) => [r.chunk_id, r.rank]));
  const missing = new Set(q.checks.sources_not_retrieved);

  return (
    <article>
      <nav aria-label="Ruta" className="mb-6 text-sm">
        <Link href="/explorador/" className="group inline-flex items-center gap-2 text-muted transition-colors hover:text-fg">
          <span aria-hidden="true" className="transition-transform group-hover:-translate-x-0.5">
            ←
          </span>
          Todas las preguntas
        </Link>
      </nav>

      <header className="mb-10 border-b border-line pb-10">
        <p className="eyebrow rise flex flex-wrap items-center gap-x-2 gap-y-1">
          <span aria-hidden="true" className="h-px w-6 bg-accent" />
          Pregunta #{q.id} · {TYPE_LABELS[q.type]} · {SEGMENT_LABELS[q.segment].split(" ")[0]}
        </p>
        <h1 className="display rise mt-4 max-w-4xl text-2xl leading-tight text-balance sm:text-[2rem]" style={{ "--i": 1 } as CSSProperties}>
          “{q.question}”
        </h1>
        <div className="rise mt-6 flex flex-wrap items-center gap-2" style={{ "--i": 2 } as CSSProperties}>
          <VerdictBadge verdict={q.grade.verdict} />
          <Tag>{TYPE_LABELS[q.type]}</Tag>
          <Tag>{SEGMENT_LABELS[q.segment]}</Tag>
        </div>
      </header>

      <div className="grid gap-8 lg:grid-cols-[minmax(0,1fr)_19rem]">
        {/* ── Main column ───────────────────────────────────────────────── */}
        <div className="min-w-0">
          <section aria-labelledby="respuesta-titulo">
            <div className="relative overflow-hidden rounded-card border border-line bg-surface p-6 shadow-card sm:p-8">
              <span aria-hidden="true" className="absolute inset-x-0 top-0 h-0.5 bg-accent" />
              <h2 id="respuesta-titulo" className="eyebrow flex items-center gap-2">
                <span aria-hidden="true" className="size-1.5 rounded-full bg-accent" />
                Respuesta del sistema
              </h2>
              <div className="mt-5">
                <AnswerText text={q.answer} refs={refs} />
              </div>
            </div>
            <p className="mt-3 text-sm text-muted">
              Las citas resaltadas llevan a su fragmento. El modelo las escribe y el código las pasa a su forma exacta
              con la metadata del fragmento recuperado.
            </p>
          </section>

          <div className="mt-8">
            <PregeneratedNotice date={generatedOn} />
          </div>
        </div>

        {/* ── Side column ───────────────────────────────────────────────── */}
        <aside className="grid gap-4 lg:sticky lg:top-24 lg:self-start" aria-label="Resumen de la evaluación">
          <SideCard title="Calificación manual">
            <div className="flex items-center gap-2">
              <VerdictBadge verdict={q.grade.verdict} />
            </div>
            <p className="mt-3 text-sm leading-relaxed text-muted">
              {graded
                ? "Misma respuesta, palabra por palabra, que la calificada a mano en la evaluación."
                : "La respuesta cambió respecto de la calificada: pendiente de calificar."}
            </p>
          </SideCard>
          <SideCard title={`Citas (${q.citations.length})`}>
            {q.citations.length ? (
              <ul className="grid gap-1.5">
                {q.citations.map((c) => (
                  <li key={c.chunk_id}>
                    <a
                      href={`#${anchor(c.chunk_id)}`}
                      className="group flex items-center justify-between gap-2 rounded-lg px-2 py-1.5 font-mono text-xs text-accent transition-colors hover:bg-accent-soft"
                    >
                      {bare(c.citation)}
                      <span className="shrink-0 text-muted">n.º {rank.get(c.chunk_id)}</span>
                    </a>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted">La respuesta no cita ningún fragmento.</p>
            )}
          </SideCard>
          <SideCard title="Fuentes esperadas">
            {q.expected_sources.length ? (
              <ul className="grid gap-2 text-sm">
                {q.expected_sources.map((s) => {
                  const found = !missing.has(s);
                  return (
                    <li key={s} className="flex items-start gap-2">
                      <span
                        aria-hidden="true"
                        className={cx(
                          "mt-0.5 grid size-4 shrink-0 place-items-center rounded-full text-[0.6rem]",
                          found ? "bg-ok-soft text-ok" : "bg-fail-soft text-fail",
                        )}
                      >
                        {found ? "✓" : "✕"}
                      </span>
                      <span>
                        {s}
                        <span className="sr-only">{found ? " (recuperada)" : " (no recuperada)"}</span>
                      </span>
                    </li>
                  );
                })}
              </ul>
            ) : (
              <p className="text-sm text-muted">Ninguna: la pregunta está fuera del alcance del corpus.</p>
            )}
          </SideCard>
          <SideCard title="Controles automáticos">
            <div className="text-sm">
              {q.checks.failed.length ? (
                <ul className="grid gap-1.5">
                  {[...new Set(q.checks.failed.map((name) => CHECK_LABELS[name] ?? name))].map((label) => (
                    <li key={label} className="flex items-start gap-2">
                      <span aria-hidden="true" className="mt-1.5 size-1.5 shrink-0 rounded-full bg-fail-fill" />
                      {label}
                    </li>
                  ))}
                </ul>
              ) : (
                <span className="text-ok">Todos pasan</span>
              )}
            </div>
            <p className="mt-2 text-xs text-muted">Orientan; la nota final es humana.</p>
          </SideCard>
        </aside>
      </div>

      {/* ── Ranking ───────────────────────────────────────────────────── */}
      <Section
        eyebrow={`Ranking · ${q.retrieved.length} fragmentos`}
        title={
          <>
            Lo que recibió <em>el modelo</em>
          </>
        }
        id="fragmentos"
        lead="En el orden en que llegaron al modelo: los 8 primeros tras el reranker y el tope de 4 por documento; los “extra” son los que habría dejado entrar un tope de 6. La barra compara cada score con el del primero."
      >
        <ol className="grid gap-3">
          {q.retrieved.map((r) => {
            const c = chunks[r.chunk_id];
            const doc = docs.get(c.doc_id);
            return (
              <li
                key={r.chunk_id}
                id={anchor(r.chunk_id)}
                className={cx(
                  "chunk reveal scroll-mt-24 rounded-card border bg-surface shadow-card transition",
                  r.cited ? "border-accent/50" : "border-line",
                  r.extra && "border-dashed",
                )}
              >
                <details open={r.cited} className="group">
                  <summary className="grid cursor-pointer list-none grid-cols-[2.75rem_1fr] gap-x-4 gap-y-2 p-4 sm:grid-cols-[3.25rem_1fr_11rem] sm:items-center sm:p-5">
                    <span
                      className={cx(
                        "figure row-span-2 grid size-11 place-items-center rounded-xl text-lg sm:row-span-1 sm:size-12",
                        r.cited ? "bg-accent text-accent-fg" : "bg-sunken text-muted",
                      )}
                    >
                      {r.rank}
                    </span>
                    <span className="min-w-0">
                      <span className="flex flex-wrap items-center gap-2">
                        <span className="font-medium">{bare(c.citation)}</span>
                        {r.cited && <Tag tone="accent">Citado</Tag>}
                        {r.extra && <Tag>Extra</Tag>}
                        {!c.in_force && <Tag>Derogado</Tag>}
                      </span>
                      <span className="mt-1 block truncate text-sm text-muted">
                        [{r.label}] {headingLabel(c.heading)} · pág. {c.page === c.page_end ? c.page : `${c.page}–${c.page_end}`}
                      </span>
                    </span>
                    <span className="col-start-2 flex items-center gap-3 sm:col-start-auto">
                      <span aria-hidden="true" className="h-1.5 flex-1 overflow-hidden rounded-full bg-sunken">
                        <span
                          className={cx("bar-grow block h-full rounded-full", r.cited ? "bg-accent" : "bg-line-strong")}
                          style={{ width: `${Math.max(4, (r.score / topScore) * 100)}%` }}
                        />
                      </span>
                      <span className="w-12 text-right font-mono text-xs text-muted">{r.score.toFixed(3)}</span>
                      <Chevron className="transition-transform group-open:rotate-180" />
                    </span>
                  </summary>
                  <div className="border-t border-line px-5 pt-4 pb-5 sm:pl-[5.5rem]">
                    {c.note && (
                      <p className="mb-3 rounded-lg bg-partial-soft px-3 py-2 text-sm text-fg">
                        <strong className="text-partial">Nota:</strong> {c.note}
                      </p>
                    )}
                    <p className="text-sm leading-relaxed whitespace-pre-line text-muted">{c.text}</p>
                    {c.excerpt && (
                      <p className="mt-3 text-xs text-muted">
                        Extracto: el documento indica “Prohibida la reproducción total o parcial”, así que la demo solo
                        muestra el inicio del fragmento.
                      </p>
                    )}
                    {doc && (
                      <p className="mt-3 text-sm">
                        <ExternalLink href={doc.url}>Documento oficial: {doc.document}</ExternalLink>
                      </p>
                    )}
                  </div>
                </details>
              </li>
            );
          })}
        </ol>
      </Section>

      {/* ── Expected answer ───────────────────────────────────────────── */}
      <Section
        eyebrow="Evaluación"
        title={
          <>
            Lo que <em>debía</em> responder
          </>
        }
        id="evaluacion"
      >
        <blockquote className="reveal rounded-card border border-line bg-sunken/60 p-6 leading-relaxed sm:p-8">
          <p className="eyebrow mb-3 text-[0.68rem]">Respuesta esperada · verificada a mano contra la norma</p>
          {q.expected_answer}
        </blockquote>
      </Section>

      <nav aria-label="Otras preguntas" className="mt-16 grid gap-4 sm:grid-cols-2">
        {prevId ? (
          <Link
            href={`/explorador/${prevId}/`}
            className="group rounded-card border border-line bg-surface p-5 shadow-card transition hover:-translate-y-0.5 hover:border-line-strong"
          >
            <span className="eyebrow text-[0.68rem]">← Anterior</span>
            <span className="mt-1 block font-medium">Pregunta #{prevId}</span>
          </Link>
        ) : (
          <span />
        )}
        {nextId && (
          <Link
            href={`/explorador/${nextId}/`}
            className="group rounded-card border border-line bg-surface p-5 text-right shadow-card transition hover:-translate-y-0.5 hover:border-line-strong"
          >
            <span className="eyebrow text-[0.68rem]">Siguiente →</span>
            <span className="mt-1 block font-medium">Pregunta #{nextId}</span>
          </Link>
        )}
      </nav>
    </article>
  );
}
