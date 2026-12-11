import Link from "next/link";

import type { DemoData } from "@/shared/data";
import { percent } from "@/shared/lib/text";
import { Card, ExternalLink, PregeneratedNotice, Section, Stat, Tag } from "@/shared/ui";

// Real pairs from the public set: the words a student uses vs. the words of the norm (checked against the chunks).
const VOCABULARY_GAP = [
  {
    id: 30,
    student: "Me jalaron en la sustentación… ¿Puedo reclamar para que me cambien la nota?",
    norm: "La calificación otorgada por el jurado de la sustentación, no es impugnable ni revisable",
    source: "Reglamento GyT UTP v13, art. 59",
  },
  {
    id: 36,
    student: "¿Esa licencia se vence y la tienen que renovar, o ya no caduca?",
    norm: "La autorización otorgada mediante el licenciamiento por la SUNEDU es de carácter permanente",
    source: "Ley 30220, art. 13",
  },
];

const STACK = [
  ["Fragmentación", "Un artículo por fragmento, con su ruta (capítulo › artículo), vigencia y notas de derogación"],
  ["Embeddings", "BAAI/bge-m3 (multilingüe) en Chroma, local"],
  ["Reranker", "BAAI/bge-reranker-v2-m3 sobre 50 candidatos"],
  ["LLM", "gemma4:26b en Ollama, temperatura 0, seed fija"],
  ["Citas", "Armadas por código desde la metadata, nunca escritas libremente por el modelo"],
  ["Evaluación", "45 preguntas verificadas a mano + set ciego, calificación manual ✅ / ⚠️ / ❌"],
] as const;

export function Overview({ data }: { data: DemoData }) {
  const { development: dev, blind, automatic } = data.evaluation;
  return (
    <>
      <header className="mb-10">
        <p className="mb-3 text-sm font-medium text-accent">RAG local y evaluado · 100 % local</p>
        <h1 className="max-w-3xl text-3xl font-semibold tracking-tight text-balance sm:text-5xl">
          Preguntas de estudiantes, respondidas con la norma exacta
        </h1>
        <p className="mt-4 max-w-3xl text-lg text-muted">
          Un sistema de búsqueda y respuesta (RAG) sobre la Ley Universitaria 30220, los reglamentos de SUNEDU y el
          reglamento de grados y títulos de una universidad. Cada afirmación lleva su cita (norma + artículo) y todo se
          midió con un set de evaluación verificado a mano.
        </p>
        <div className="mt-6 flex flex-wrap gap-3">
          <Link
            href="/explorador/"
            className="rounded-md bg-accent px-4 py-2 font-medium text-accent-fg hover:opacity-90"
          >
            Explorar las 45 preguntas
          </Link>
          <Link
            href="/evaluacion/"
            className="rounded-md border border-line bg-surface px-4 py-2 font-medium hover:bg-sunken"
          >
            Ver la evaluación
          </Link>
        </div>
      </header>

      <PregeneratedNotice date={data.meta.generated_on} />

      <Section title="Métricas clave" id="metricas">
        <dl className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <Stat
            value={`${dev.ok} / ${dev.questions}`}
            label="Aciertos (desarrollo)"
            hint={`${dev.partial} parciales · ${dev.fail} fallos, calificación manual`}
          />
          <Stat
            value={`${blind.no_overlap.ok} / ${blind.no_overlap.questions}`}
            label="Aciertos en preguntas ciegas nuevas"
            hint={`en las preguntas ciegas que no se parecen a ninguna del set de desarrollo (${blind.ok} / ${blind.questions} con todas las ciegas)`}
          />
          <Stat
            value={percent(automatic.sources_retrieved, automatic.sources_expected)}
            label="Fuentes esperadas recuperadas"
            hint={`${automatic.sources_retrieved} de ${automatic.sources_expected} en lo que recibe el modelo (top-${data.meta.config.top_k} + extras)`}
          />
          <Stat value={data.experiments.length} label="Experimentos registrados" hint="adoptados y descartados" />
        </dl>
      </Section>

      <Section title="El problema: el estudiante no habla como la norma" id="problema">
        <p className="mb-4 max-w-3xl text-muted">
          Un buscador por palabras falla cuando la pregunta y el artículo no comparten vocabulario. El RAG busca por
          significado (embeddings) y reordena con un reranker para encontrar el artículo correcto aunque no repita
          ninguna palabra de la pregunta.
        </p>
        <ul className="grid gap-4 md:grid-cols-2">
          {VOCABULARY_GAP.map((ex) => (
            <li key={ex.id}>
              <Card className="h-full">
                <p className="text-xs font-medium tracking-wide text-muted uppercase">Pregunta</p>
                <p className="mt-1">“{ex.student}”</p>
                <p className="mt-4 text-xs font-medium tracking-wide text-muted uppercase">Texto de la norma</p>
                <blockquote className="mt-1 border-l-2 border-accent pl-3 text-muted">“{ex.norm}”</blockquote>
                <p className="mt-3 text-sm">
                  <Tag>{ex.source}</Tag>
                </p>
                <p className="mt-4 border-t border-line pt-3 text-sm">
                  <Link href={`/explorador/${ex.id}/`} className="text-accent underline underline-offset-2">
                    Ver la respuesta #{ex.id}
                  </Link>
                </p>
              </Card>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Stack" id="stack">
        <dl className="grid gap-x-6 gap-y-3 sm:grid-cols-[10rem_1fr]">
          {STACK.map(([term, desc]) => (
            <div key={term} className="contents">
              <dt className="font-medium">{term}</dt>
              <dd className="text-muted">{desc}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-4 text-sm text-muted">
          Sin APIs externas: modelos de Hugging Face y Ollama en una GPU local. Detalle del flujo en{" "}
          <Link href="/como-funciona/" className="text-accent underline underline-offset-2">
            Cómo funciona
          </Link>
          .
        </p>
      </Section>

      <Section title="Corpus" id="corpus">
        <ul className="divide-y divide-line rounded-lg border border-line bg-surface">
          {data.meta.corpus.map((doc) => (
            <li key={doc.doc_id} className="flex flex-col gap-1 p-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <p className="font-medium">{doc.document}</p>
                <p className="text-sm text-muted">
                  {doc.issuer} · versión {doc.version_date} · {doc.chunks} fragmentos
                  {doc.excerpt_only && " · en la demo solo se muestran extractos"}
                </p>
              </div>
              <ExternalLink href={doc.url}>Fuente oficial</ExternalLink>
            </li>
          ))}
        </ul>
      </Section>
    </>
  );
}
