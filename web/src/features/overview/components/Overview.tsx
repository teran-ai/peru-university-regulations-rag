import Link from "next/link";
import type { CSSProperties, ReactNode } from "react";

import type { DemoData } from "@/shared/data";
import { Container, ExternalLink, PregeneratedNotice, Section } from "@/shared/ui";
import { CountUp } from "@/shared/ui/CountUp";
import { PageTransition } from "@/shared/ui/PageTransition";

import { PeruMap, type MapQuery } from "./PeruMap";

/** A piece of text; `k` pairs a student's words with the norm's words that mean the same (1, 2, 3…). */
type Span = { t: string; k?: number };

// Real pairs from the public set: the words a student uses vs. the words of the norm (checked against the chunks).
const VOCABULARY_GAP: { id: number; student: Span[]; norm: Span[]; source: string; pairs: string[] }[] = [
  {
    id: 30,
    student: [
      { t: "Me " },
      { t: "jalaron en la sustentación", k: 1 },
      { t: "… ¿Puedo " },
      { t: "reclamar", k: 2 },
      { t: " para que " },
      { t: "me cambien la nota", k: 3 },
      { t: "?" },
    ],
    norm: [
      { t: "La " },
      { t: "calificación otorgada por el jurado de la sustentación", k: 1 },
      { t: ", no es " },
      { t: "impugnable", k: 2 },
      { t: " ni " },
      { t: "revisable", k: 3 },
    ],
    source: "Reglamento GyT UTP v13, art. 59",
    pairs: ["jalaron → calificación", "reclamar → impugnable", "cambien la nota → revisable"],
  },
  {
    id: 36,
    student: [
      { t: "¿Esa " },
      { t: "licencia", k: 1 },
      { t: " " },
      { t: "se vence", k: 2 },
      { t: " y la tienen que renovar, o " },
      { t: "ya no caduca", k: 2 },
      { t: "?" },
    ],
    norm: [
      { t: "La " },
      { t: "autorización otorgada mediante el licenciamiento", k: 1 },
      { t: " por la SUNEDU es " },
      { t: "de carácter permanente", k: 2 },
    ],
    source: "Ley 30220, art. 13",
    pairs: ["licencia → autorización", "se vence / caduca → de carácter permanente"],
  },
];

const STACK = [
  ["Fragmentación", "Un artículo por fragmento, con su ruta (capítulo › artículo), vigencia y notas de derogación"],
  ["Embeddings", "BAAI/bge-m3 (multilingüe) en Chroma, local"],
  ["Reranker", "BAAI/bge-reranker-v2-m3 sobre 50 candidatos"],
  ["LLM", "gemma4:26b en Ollama, temperatura 0, seed fija"],
  ["Citas", "El modelo cita y el código reescribe cada referencia en su forma exacta, desde la metadata del fragmento"],
  ["Evaluación", "45 preguntas verificadas a mano + set ciego, calificación manual ✅ / ⚠️ / ❌"],
] as const;

// Real questions the hero map cycles through: a UTP rule, a SUNEDU licence and a repealed provision.
const MAP_QUESTION_IDS = [30, 36, 12];

/** Dot index of each retrieved chunk: chunk ids are "<doc_id>-<n>", n from 1, and dots follow meta.json corpus order. */
function mapQueries(data: DemoData, topK: number): MapQuery[] {
  const offsets = new Map<string, { start: number; size: number }>();
  let start = 0;
  for (const doc of data.meta.corpus) {
    offsets.set(doc.doc_id, { start, size: doc.chunks });
    start += doc.chunks;
  }
  const toDot = (chunkId: string) => {
    const cut = chunkId.lastIndexOf("-");
    const doc = offsets.get(chunkId.slice(0, cut));
    const n = Number(chunkId.slice(cut + 1));
    return doc && n >= 1 && n <= doc.size ? doc.start + n - 1 : undefined;
  };
  return MAP_QUESTION_IDS.flatMap((id) => {
    const q = data.questions.find((item) => item.id === id);
    if (!q) return [];
    const lit = q.retrieved
      .filter((r) => !r.extra)
      .slice(0, topK)
      .map((r) => toDot(r.chunk_id))
      .filter((dot): dot is number => dot !== undefined);
    return [{ id, question: q.question, lit }];
  });
}

function Highlight({ spans, tone }: { spans: Span[]; tone: "student" | "norm" }) {
  return spans.map((s, i) =>
    s.k ? (
      <mark
        key={i}
        className={
          tone === "student"
            ? "rounded-sm bg-transparent text-fg underline decoration-bronze decoration-wavy decoration-1 underline-offset-[5px]"
            : "rounded-sm bg-accent-soft px-0.5 text-fg ring-1 ring-accent/25"
        }
      >
        {s.t}
        <sup className="ml-0.5 font-mono text-[0.6rem] text-accent">{s.k}</sup>
      </mark>
    ) : (
      <span key={i}>{s.t}</span>
    ),
  );
}

function Metric({ children, label, hint, i }: { children: ReactNode; label: string; hint: ReactNode; i: number }) {
  return (
    <div
      className="reveal group relative flex flex-col overflow-hidden rounded-card border border-line bg-surface p-6 shadow-card transition duration-300 hover:-translate-y-0.5 hover:border-line-strong hover:shadow-lift"
      style={{ "--i": i } as CSSProperties}
    >
      <span
        aria-hidden="true"
        className="absolute inset-x-0 top-0 h-0.5 origin-left scale-x-0 bg-accent transition-transform duration-500 group-hover:scale-x-100"
      />
      <dt className="eyebrow order-2 mt-4 text-[0.68rem]">{label}</dt>
      <dd className="figure order-1 text-5xl sm:text-6xl">{children}</dd>
      <dd className="order-3 mt-2 text-sm leading-snug text-muted">{hint}</dd>
    </div>
  );
}

export function Overview({ data }: { data: DemoData }) {
  const { development: dev, blind, automatic } = data.evaluation;
  const topK = data.meta.config.top_k;
  const totalChunks = data.meta.corpus.reduce((sum, doc) => sum + doc.chunks, 0);
  const maxChunks = Math.max(...data.meta.corpus.map((doc) => doc.chunks));
  const adopted = data.experiments.filter((e) => e.decision === "adopted").length;
  const discarded = data.experiments.filter((e) => e.decision === "rejected" || e.decision === "reverted").length;
  const sourcesPct = Math.round((automatic.sources_retrieved / automatic.sources_expected) * 100);
  const devSplit = [
    { n: dev.ok, cls: "bg-ok-fill", label: "aciertos" },
    { n: dev.partial, cls: "bg-partial-fill", label: "parciales" },
    { n: dev.fail, cls: "bg-fail-fill", label: "fallos" },
  ];

  return (
    <PageTransition>
      {/* ── Hero ─────────────────────────────────────────────────────────── */}
      <div className="relative isolate overflow-hidden border-b border-line">
        <div aria-hidden="true" className="andean-lattice-ink absolute inset-0 -z-10" />
        <div
          aria-hidden="true"
          className="absolute top-1/3 right-[8%] -z-10 size-[28rem] rounded-full bg-accent/10 blur-[110px]"
        />
        <Container className="grid items-center gap-x-8 gap-y-10 pt-14 pb-16 sm:pt-20 lg:grid-cols-[1.3fr_1fr] lg:pb-24">
          <div>
            <p className="eyebrow rise flex items-center gap-2">
              <span aria-hidden="true" className="h-px w-6 bg-accent" />
              RAG · evaluado a mano · 100 % local
            </p>
            <h1
              className="display rise mt-6 text-[2.35rem] text-balance sm:text-6xl lg:text-[4.1rem]"
              style={{ "--i": 1 } as CSSProperties}
            >
              Preguntas de estudiantes, respondidas con la <em>norma exacta</em>
            </h1>
            <p className="measure rise mt-6 text-lg leading-relaxed text-muted" style={{ "--i": 2 } as CSSProperties}>
              Un sistema de búsqueda y respuesta (RAG) sobre la Ley Universitaria 30220, los reglamentos de SUNEDU y el
              reglamento de grados y títulos de una universidad. Las respuestas citan la norma y el artículo, y todo
              se midió con un set de evaluación verificado a mano.
            </p>
            <div className="rise mt-8 flex flex-wrap gap-3" style={{ "--i": 3 } as CSSProperties}>
              <Link
                href="/explorador/"
                className="group inline-flex items-center gap-2 rounded-full bg-accent px-6 py-3 font-medium text-accent-fg shadow-card transition hover:shadow-lift"
              >
                Explorar las {dev.questions} preguntas
                <span aria-hidden="true" className="transition-transform group-hover:translate-x-1">
                  →
                </span>
              </Link>
              <Link
                href="/evaluacion/"
                className="inline-flex items-center rounded-full border border-line-strong bg-surface/60 px-6 py-3 font-medium backdrop-blur transition hover:border-fg"
              >
                Ver la evaluación
              </Link>
            </div>
          </div>
          <div className="rise lg:col-start-2 lg:row-span-2 lg:row-start-1" style={{ "--i": 2 } as CSSProperties}>
            <PeruMap chunks={totalChunks} topK={topK} queries={mapQueries(data, topK)} />
          </div>
          <div className="rise max-w-2xl lg:-mt-2" style={{ "--i": 4 } as CSSProperties}>
            <PregeneratedNotice date={data.meta.generated_on} />
          </div>
        </Container>
      </div>

      <Container className="pt-20 sm:pt-28">
        {/* ── Metrics ────────────────────────────────────────────────────── */}
        <Section
          title={
            <>
              Medido, no <em>prometido</em>
            </>
          }
          eyebrow="01 · Métricas clave"
          id="metricas"
          lead="Cada respuesta se calificó a mano contra el texto de la norma. Las cifras son de la configuración que está publicada."
        >
          <dl className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Metric
              i={0}
              label="Aciertos · desarrollo"
              hint={
                <>
                  <span className="mt-1 mb-2 flex h-2 gap-0.5 overflow-hidden rounded-full bg-sunken" aria-hidden="true">
                    {devSplit.map((s) => (
                      <span key={s.label} className={s.cls} style={{ width: `${(s.n / dev.questions) * 100}%` }} />
                    ))}
                  </span>
                  {dev.ok} aciertos · {dev.partial} parciales · {dev.fail} fallos
                </>
              }
            >
              <CountUp value={dev.ok} />
              <span className="text-[0.5em] text-muted">/{dev.questions}</span>
            </Metric>
            <Metric
              i={1}
              label="Aciertos en preguntas ciegas nuevas"
              hint={`en las preguntas ciegas que no se parecen a ninguna del set de desarrollo (${blind.ok} / ${blind.questions} con todas las ciegas)`}
            >
              <CountUp value={blind.no_overlap.ok} />
              <span className="text-[0.5em] text-muted">/{blind.no_overlap.questions}</span>
            </Metric>
            <Metric
              i={2}
              label="Fuentes esperadas recuperadas"
              hint={`${automatic.sources_retrieved} de ${automatic.sources_expected} en lo que recibe el modelo (top-${topK} + extras)`}
            >
              <CountUp value={sourcesPct} />
              <span className="text-[0.5em] text-muted">%</span>
            </Metric>
            <Metric
              i={3}
              label="Experimentos registrados"
              hint={`${adopted} adoptados · ${discarded} descartados o revertidos, con sus cifras`}
            >
              <CountUp value={data.experiments.length} />
            </Metric>
          </dl>
        </Section>

        {/* ── The problem: before / after ────────────────────────────────── */}
        <Section
          title={
            <>
              El estudiante no habla como <em>la norma</em>
            </>
          }
          eyebrow="02 · El problema"
          id="problema"
          lead="Un buscador por palabras falla cuando la pregunta y el artículo no comparten vocabulario. El RAG busca por significado (embeddings) y reordena con un reranker para encontrar el artículo correcto aunque no repita las palabras de la pregunta."
        >
          <ol className="grid gap-6">
            {VOCABULARY_GAP.map((ex, n) => (
              <li
                key={ex.id}
                className="reveal grid overflow-hidden rounded-card border border-line bg-surface shadow-card md:grid-cols-[1fr_auto_1fr]"
              >
                {/* Before: how the student asks */}
                <div className="p-6 sm:p-8">
                  <p className="eyebrow">Pregunta del estudiante</p>
                  <p className="mt-4 text-xl leading-relaxed sm:text-2xl">
                    “<Highlight spans={ex.student} tone="student" />”
                  </p>
                </div>

                {/* The bridge */}
                <div
                  aria-hidden="true"
                  className="flex items-center justify-center gap-3 border-y border-dashed border-line bg-sunken/60 px-6 py-3 md:flex-col md:border-x md:border-y-0 md:px-4 md:py-6"
                >
                  <span className="h-px w-10 bg-line-strong md:h-10 md:w-px" />
                  <span className="grid size-9 place-items-center rounded-full bg-accent font-mono text-sm text-accent-fg shadow-card">
                    <span className="rotate-90 md:rotate-0">→</span>
                  </span>
                  <span className="h-px w-10 bg-line-strong md:h-10 md:w-px" />
                </div>

                {/* After: what the norm says */}
                <div className="flex flex-col bg-sunken/40 p-6 sm:p-8">
                  <p className="eyebrow">Texto de la norma</p>
                  <blockquote className="mt-4 text-xl leading-snug font-medium sm:text-2xl">
                    “<Highlight spans={ex.norm} tone="norm" />”
                  </blockquote>
                  <p className="mt-4 font-mono text-xs text-muted">{ex.source}</p>
                </div>

                {/* Footer: the pairs and the link, each on its own line */}
                <div className="flex flex-col gap-4 border-t border-line px-6 py-4 sm:px-8 md:col-span-3 md:flex-row md:items-center md:justify-between">
                  <p className="text-sm text-muted">
                    <span className="sr-only">Ejemplo {n + 1}. Equivalencias: </span>
                    {ex.pairs.map((p, i) => (
                      <span key={p} className="mr-4 inline-block font-mono text-xs">
                        <sup className="mr-1 text-accent">{i + 1}</sup>
                        {p}
                      </span>
                    ))}
                  </p>
                  <Link
                    href={`/explorador/${ex.id}/`}
                    className="group inline-flex shrink-0 items-center gap-2 text-sm font-medium text-accent"
                  >
                    Ver la respuesta #{ex.id}
                    <span aria-hidden="true" className="transition-transform group-hover:translate-x-1">
                      →
                    </span>
                  </Link>
                </div>
              </li>
            ))}
          </ol>
        </Section>

        {/* ── Stack ──────────────────────────────────────────────────────── */}
        <Section
          title={
            <>
              Todo corre en <em>una computadora</em>
            </>
          }
          eyebrow="03 · Stack"
          id="stack"
          lead={
            <>
              Sin APIs externas: modelos de Hugging Face y Ollama en una GPU local. Detalle del flujo en{" "}
              <Link href="/como-funciona/" className="text-accent underline underline-offset-4">
                Cómo funciona
              </Link>
              .
            </>
          }
        >
          <dl className="grid gap-px overflow-hidden rounded-card border border-line bg-line sm:grid-cols-2 lg:grid-cols-3">
            {STACK.map(([term, desc], i) => (
              <div key={term} className="reveal bg-surface p-6 transition-colors hover:bg-raised">
                <dt className="flex items-baseline gap-3">
                  <span className="font-mono text-xs text-bronze">{String(i + 1).padStart(2, "0")}</span>
                  <span className="display text-lg">{term}</span>
                </dt>
                <dd className="mt-2 text-sm leading-relaxed text-muted">{desc}</dd>
              </div>
            ))}
          </dl>
        </Section>

        {/* ── Corpus ─────────────────────────────────────────────────────── */}
        <Section
          title={
            <>
              Cuatro normas <em>públicas</em>
            </>
          }
          eyebrow="04 · Corpus"
          id="corpus"
          lead={`${totalChunks} fragmentos indexados, uno por artículo. Cada norma enlaza a su fuente oficial.`}
        >
          <ul className="divide-y divide-line overflow-hidden rounded-card border border-line bg-surface shadow-card">
            {data.meta.corpus.map((doc) => (
              <li key={doc.doc_id} className="reveal grid gap-3 p-5 sm:grid-cols-[1fr_12rem_auto] sm:items-center sm:gap-6 sm:p-6">
                <div>
                  <p className="font-medium">{doc.document}</p>
                  <p className="mt-1 text-sm text-muted">
                    {doc.issuer} · versión {doc.version_date}
                    {doc.excerpt_only && " · en la demo solo se muestran extractos"}
                  </p>
                </div>
                <div className="flex items-center gap-3">
                  <span className="sr-only">{doc.chunks} fragmentos</span>
                  <span className="h-1.5 flex-1 overflow-hidden rounded-full bg-sunken" aria-hidden="true">
                    <span
                      className="block h-full rounded-full bg-accent"
                      style={{ width: `${(doc.chunks / maxChunks) * 100}%` }}
                    />
                  </span>
                  <span className="w-10 text-right font-mono text-sm tabular-nums" aria-hidden="true">
                    {doc.chunks}
                  </span>
                </div>
                <ExternalLink href={doc.url}>Fuente oficial</ExternalLink>
              </li>
            ))}
          </ul>
        </Section>

        {/* ── Closing call to action ─────────────────────────────────────── */}
        <section
          aria-label="Explorar"
          className="reveal relative isolate mt-24 overflow-hidden rounded-card border border-line bg-surface p-8 shadow-card sm:p-12"
        >
          <div aria-hidden="true" className="andean-lattice-ink absolute inset-0 -z-10" />
          <p className="eyebrow">Pruébalo</p>
          <p className="display mt-3 max-w-2xl text-3xl text-balance sm:text-4xl">
            Abre una pregunta y sigue cada cita hasta <em>el artículo</em> que la respalda.
          </p>
          <Link
            href="/explorador/"
            className="group mt-8 inline-flex items-center gap-2 rounded-full bg-accent px-6 py-3 font-medium text-accent-fg shadow-card transition hover:shadow-lift"
          >
            Ir al explorador
            <span aria-hidden="true" className="transition-transform group-hover:translate-x-1">
              →
            </span>
          </Link>
        </section>
      </Container>
    </PageTransition>
  );
}
