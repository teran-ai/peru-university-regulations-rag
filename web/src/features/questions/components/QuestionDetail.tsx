import Link from "next/link";

import type { Chunk, CorpusDoc, Question } from "@/shared/data/schema";
import { SEGMENT_LABELS, TYPE_LABELS } from "@/shared/lib/labels";
import { answerBlocks } from "@/shared/lib/text";
import { ExternalLink, PregeneratedNotice, Section, Tag, VerdictBadge, cx } from "@/shared/ui";

type Props = {
  question: Question;
  chunks: Record<string, Chunk>;
  corpus: CorpusDoc[];
  generatedOn: string;
  prevId?: number;
  nextId?: number;
};

function AnswerText({ text }: { text: string }) {
  return (
    <div className="space-y-3 leading-relaxed">
      {answerBlocks(text).map((b, i) =>
        b.kind === "paragraph" ? (
          <p key={i}>{b.text}</p>
        ) : (
          <ul key={i} className="list-disc space-y-2 pl-5">
            {b.items.map((item, j) => (
              <li key={j}>{item}</li>
            ))}
          </ul>
        ),
      )}
    </div>
  );
}

const anchor = (chunkId: string) => `fragmento-${chunkId}`;

export function QuestionDetail({ question: q, chunks, corpus, generatedOn, prevId, nextId }: Props) {
  const docs = new Map(corpus.map((d) => [d.doc_id, d]));
  const graded = q.grade.status === "inherited";
  return (
    <article>
      <nav aria-label="Ruta" className="mb-4 text-sm">
        <Link href="/explorador/" className="text-accent underline underline-offset-2">
          ← Todas las preguntas
        </Link>
      </nav>

      <header className="mb-6 border-b border-line pb-6">
        <p className="font-mono text-sm text-muted">Pregunta #{q.id}</p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-balance sm:text-3xl">{q.question}</h1>
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <VerdictBadge verdict={q.grade.verdict} />
          <Tag>{TYPE_LABELS[q.type]}</Tag>
          <Tag>{SEGMENT_LABELS[q.segment]}</Tag>
        </div>
      </header>

      <PregeneratedNotice date={generatedOn} />

      <Section title="Respuesta del sistema" id="respuesta">
        <div className="rounded-lg border border-line bg-surface p-5">
          <AnswerText text={q.answer} />
        </div>
        <p className="mt-2 text-sm text-muted">
          Las citas y las notas de vigencia las arma el código a partir de la metadata de cada fragmento; el modelo no
          puede inventar una referencia que no recibió.
        </p>
      </Section>

      <Section title="Citas" id="citas">
        {q.citations.length === 0 ? (
          <p className="text-muted">La respuesta no cita ningún fragmento.</p>
        ) : (
          <ul className="flex flex-wrap gap-2">
            {q.citations.map((c) => (
              <li key={c.chunk_id}>
                <a
                  href={`#${anchor(c.chunk_id)}`}
                  className="inline-block rounded border border-accent/40 bg-accent-soft px-2 py-1 text-sm text-accent hover:underline"
                >
                  {c.citation.replace(/^\(|\)$/g, "")}
                </a>
              </li>
            ))}
          </ul>
        )}
      </Section>

      <Section title={`Fragmentos recuperados (${q.retrieved.length})`} id="fragmentos">
        <p className="mb-4 text-sm text-muted">
          En el orden en que los recibió el modelo: los 8 primeros tras el reranker y el tope de 4 por documento; los
          marcados como “extra” son los que habría dejado entrar un tope de 6.
        </p>
        <ol className="space-y-3">
          {q.retrieved.map((r) => {
            const c = chunks[r.chunk_id];
            const doc = docs.get(c.doc_id);
            return (
              <li
                key={r.chunk_id}
                id={anchor(r.chunk_id)}
                className={cx(
                  "scroll-mt-4 rounded-lg border bg-surface p-4",
                  r.cited ? "border-accent/60" : "border-line",
                )}
              >
                <details>
                  <summary className="cursor-pointer list-none">
                    <span className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-sm text-muted">
                        {r.rank}. [{r.label}]
                      </span>
                      <span className="font-medium">{c.citation.replace(/^\(|\)$/g, "")}</span>
                      {r.cited && <Tag tone="accent">Citado</Tag>}
                      {r.extra && <Tag>Extra</Tag>}
                      {!c.in_force && <Tag>Derogado</Tag>}
                      <span className="ml-auto font-mono text-xs text-muted">
                        score {r.score.toFixed(3)}
                      </span>
                    </span>
                    <span className="mt-1 block text-sm text-muted">
                      {c.heading} · pág. {c.page === c.page_end ? c.page : `${c.page}–${c.page_end}`}
                      <span className="text-accent"> · ver texto</span>
                    </span>
                  </summary>
                  <div className="mt-3 border-t border-line pt-3">
                    {c.note && (
                      <p className="mb-2 rounded bg-sunken px-3 py-2 text-sm">
                        <strong>Nota:</strong> {c.note}
                      </p>
                    )}
                    <p className="text-sm leading-relaxed whitespace-pre-line">{c.text}</p>
                    {c.excerpt && (
                      <p className="mt-2 text-sm text-muted">
                        Extracto: el documento indica “Prohibida la reproducción total o parcial”, así que la demo
                        solo muestra el inicio del fragmento.
                      </p>
                    )}
                    {doc && (
                      <p className="mt-2 text-sm">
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

      <Section title="Evaluación de esta pregunta" id="evaluacion">
        <dl className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-lg border border-line bg-surface p-4 sm:col-span-2">
            <dt className="text-sm font-medium text-muted">Respuesta esperada (verificada a mano contra la norma)</dt>
            <dd className="mt-1">{q.expected_answer}</dd>
          </div>
          <div className="rounded-lg border border-line bg-surface p-4">
            <dt className="text-sm font-medium text-muted">Fuentes esperadas</dt>
            <dd className="mt-1 text-sm">
              {q.expected_sources.length ? q.expected_sources.join(" · ") : "Ninguna (fuera de alcance)"}
            </dd>
            {q.checks.sources_not_retrieved.length > 0 && (
              <dd className="mt-2 text-sm text-fail">
                No recuperadas: {q.checks.sources_not_retrieved.join(" · ")}
              </dd>
            )}
          </div>
          <div className="rounded-lg border border-line bg-surface p-4">
            <dt className="text-sm font-medium text-muted">Calificación manual</dt>
            <dd className="mt-1 flex items-center gap-2">
              <VerdictBadge verdict={q.grade.verdict} />
            </dd>
            <dd className="mt-2 text-sm text-muted">
              {graded
                ? "Misma respuesta, palabra por palabra, que la calificada a mano en la evaluación."
                : "La respuesta cambió respecto de la calificada: pendiente de calificar."}
            </dd>
            <dd className="mt-2 text-sm text-muted">
              Controles automáticos: {q.checks.failed.length ? `fallan ${q.checks.failed.join(", ")}` : "todos pasan"}
            </dd>
          </div>
        </dl>
      </Section>

      <nav aria-label="Otras preguntas" className="mt-12 flex justify-between border-t border-line pt-6 text-sm">
        {prevId ? (
          <Link href={`/explorador/${prevId}/`} className="text-accent underline underline-offset-2">
            ← Pregunta #{prevId}
          </Link>
        ) : (
          <span />
        )}
        {nextId && (
          <Link href={`/explorador/${nextId}/`} className="text-accent underline underline-offset-2">
            Pregunta #{nextId} →
          </Link>
        )}
      </nav>
    </article>
  );
}
