import Link from "next/link";

import type { Meta } from "@/shared/data/schema";
import { Card, Section } from "@/shared/ui";

type Step = { title: string; detail: string; tag?: string };

function Flow({ label, steps }: { label: string; steps: Step[] }) {
  return (
    <ol aria-label={label} className="flex flex-col gap-0">
      {steps.map((s, i) => (
        <li key={s.title} className="flex flex-col items-stretch">
          <div className="flex gap-4 rounded-lg border border-line bg-surface p-4">
            <span
              aria-hidden="true"
              className="flex size-8 shrink-0 items-center justify-center rounded-full bg-accent font-mono text-sm text-accent-fg"
            >
              {i + 1}
            </span>
            <div>
              <p className="font-semibold">
                {s.title}
                {s.tag && (
                  <span className="ml-2 rounded border border-line bg-sunken px-1.5 py-0.5 text-xs font-normal text-muted">
                    {s.tag}
                  </span>
                )}
              </p>
              <p className="mt-1 text-sm leading-relaxed text-muted">{s.detail}</p>
            </div>
          </div>
          {i < steps.length - 1 && (
            <span aria-hidden="true" className="mx-auto h-6 w-px bg-line" />
          )}
        </li>
      ))}
    </ol>
  );
}

export function Pipeline({ meta }: { meta: Meta }) {
  const c = meta.config;
  const ingest: Step[] = [
    {
      title: "Ingesta",
      detail: `${meta.corpus.length} PDF oficiales leídos con pdfplumber, columna por columna; se quitan encabezados, pies y marcadores de nota.`,
    },
    {
      title: "Fragmentación por artículo",
      detail:
        "Un artículo = un fragmento, con su ruta (capítulo › artículo), página, vigencia y la nota de la norma que lo derogó o modificó. Los artículos largos se parten por numeral.",
    },
    {
      title: "Embeddings",
      detail: `Cada fragmento se convierte en un vector con ${meta.embedding_model} y se guarda en Chroma, en disco local.`,
      tag: "una vez",
    },
  ];
  const query: Step[] = [
    {
      title: "Pregunta del estudiante",
      detail: "En lenguaje cotidiano, sin el vocabulario de la norma.",
    },
    {
      title: `${c.rerank_candidates} candidatos por significado`,
      detail: `La pregunta se convierte en vector con el mismo modelo y se traen los ${c.rerank_candidates} fragmentos más cercanos.`,
    },
    {
      title: "Reranker",
      detail: `${meta.reranker_model} lee cada par (pregunta, fragmento) y los reordena por relevancia real.`,
    },
    {
      title: `Top-${c.top_k} con tope de ${c.max_per_doc} por documento`,
      detail: `Se quedan los ${c.top_k} mejores, con un máximo de ${c.max_per_doc} del mismo documento para que una pregunta sobre la ley no se responda solo con el reglamento de la universidad. Después se agregan hasta ${c.max_extra_chunks} fragmentos extra que habría dejado entrar un tope de ${c.extra_cap}.`,
    },
    {
      title: "Respuesta del LLM",
      detail: `${meta.llm} en Ollama, temperatura ${c.temperature}, seed ${c.seed}. El prompt exige citar cada afirmación, decir “los documentos no cubren” cuando no hay respaldo y avisar si algo está derogado.`,
    },
    {
      title: "Citas y notas por código",
      detail:
        "El código reemplaza cada cita por la referencia exacta (norma + artículo + versión) desde la metadata, agrega las notas de vigencia de los fragmentos citados y el aviso final. El modelo no puede inventar una cita.",
    },
  ];

  return (
    <>
      <Section title="Pipeline" id="pipeline">
        <div className="grid gap-8 lg:grid-cols-[1fr_1.4fr]">
          <div>
            <h3 className="mb-3 text-sm font-medium tracking-wide text-muted uppercase">Preparación del corpus</h3>
            <Flow label="Preparación del corpus" steps={ingest} />
          </div>
          <div>
            <h3 className="mb-3 text-sm font-medium tracking-wide text-muted uppercase">Cada pregunta</h3>
            <Flow label="Cada pregunta" steps={query} />
          </div>
        </div>
      </Section>

      <Section title="Decisiones que se midieron" id="decisiones">
        <ul className="grid gap-4 md:grid-cols-2">
          <li>
            <Card className="h-full">
              <h3 className="font-semibold">Por qué un reranker</h3>
              <p className="mt-2 text-sm text-muted">
                Los embeddings acercan significado, pero el reranker decide mejor entre fragmentos parecidos. En la
                línea base de 18 preguntas dio 16 aciertos frente a 15 sin él (cada configuración ganó una pregunta
                distinta); quedó por defecto y el tope por documento corrigió su punto débil.
              </p>
            </Card>
          </li>
          <li>
            <Card className="h-full">
              <h3 className="font-semibold">Por qué no se enriquecieron los fragmentos</h3>
              <p className="mt-2 text-sm text-muted">
                Agregar contexto escrito por el LLM a cada fragmento (Contextual Retrieval) se probó dos veces y
                nunca recuperó más fuentes que sin él (en el mejor caso, las mismas): el prefijo empuja el encabezado “Artículo N” fuera de la ventana de 512 tokens
                del reranker. Quedó apagado.
              </p>
            </Card>
          </li>
        </ul>
        <p className="mt-4 text-sm text-muted">
          Todas las cifras, en{" "}
          <Link href="/evaluacion/#experimentos" className="text-accent underline underline-offset-2">
            la tabla de experimentos
          </Link>
          .
        </p>
      </Section>

      <Section title="Límites" id="limites">
        <ul className="list-disc space-y-2 pl-5 text-muted">
          <li>Solo responde sobre los {meta.corpus.length} documentos del corpus; lo demás debe ser “no cubren”.</li>
          <li>Es información referencial: no reemplaza el texto oficial ni la asesoría legal.</li>
          <li>
            Las respuestas de esta demo son fijas. Con temperatura 0 la salida de Ollama no es idéntica bit a bit entre
            procesos; por eso cada nota se hereda solo si la respuesta es idéntica a la calificada.
          </li>
        </ul>
      </Section>
    </>
  );
}
