import Link from "next/link";

import type { Meta } from "@/shared/data/schema";
import { Card, Section } from "@/shared/ui";

type Step = { title: string; detail: string; tag?: string; chips?: string[] };

/**
 * A vertical flow that lights up step by step while it scrolls through the viewport: the rail fills and each node
 * turns on as it enters (CSS scroll timelines, globals.css .flow-*). Without support, or with reduced motion,
 * everything is shown lit.
 */
function Flow({ label, steps, start = 1 }: { label: string; steps: Step[]; start?: number }) {
  return (
    <ol aria-label={label} className="flow relative grid gap-5 pl-14 sm:pl-20">
      <span aria-hidden="true" className="absolute top-3 bottom-3 left-[1.15rem] w-0.5 rounded-full bg-line sm:left-[1.65rem]" />
      <span
        aria-hidden="true"
        className="flow-rail absolute top-3 bottom-3 left-[1.15rem] w-0.5 origin-top rounded-full bg-gradient-to-b from-accent via-accent to-accent/40 sm:left-[1.65rem]"
      />
      {steps.map((s, i) => (
        <li key={s.title} className="flow-step relative">
          <span
            aria-hidden="true"
            className="flow-node figure absolute top-4 -left-14 grid size-10 place-items-center rounded-full border-2 border-accent bg-accent text-sm text-accent-fg shadow-card sm:-left-20 sm:size-14 sm:text-base"
          >
            {String(start + i).padStart(2, "0")}
          </span>
          <div className="reveal rounded-card border border-line bg-surface p-5 shadow-card transition hover:border-line-strong sm:p-6">
            <h3 className="flex flex-wrap items-center gap-2 font-semibold">
              {s.title}
              {s.tag && (
                <span className="rounded-full border border-line px-2 py-0.5 font-mono text-[0.65rem] font-normal text-muted">
                  {s.tag}
                </span>
              )}
            </h3>
            <p className="mt-2 text-sm leading-relaxed text-muted">{s.detail}</p>
            {s.chips && (
              <p className="mt-4 flex flex-wrap gap-1.5">
                {s.chips.map((chip) => (
                  <span
                    key={chip}
                    className="rounded-md border border-line bg-sunken px-2 py-0.5 font-mono text-[0.7rem] text-fg/80"
                  >
                    {chip}
                  </span>
                ))}
              </p>
            )}
          </div>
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
      chips: [`${meta.corpus.length} PDF oficiales`, "pdfplumber"],
    },
    {
      title: "Fragmentación por artículo",
      detail:
        "Un artículo = un fragmento, con su ruta (capítulo › artículo), página, vigencia y la nota de la norma que lo derogó o modificó. Los artículos largos se parten por numeral.",
      chips: [`${meta.corpus.reduce((n, d) => n + d.chunks, 0)} fragmentos`, "vigencia + derogación"],
    },
    {
      title: "Embeddings",
      detail: `Cada fragmento se convierte en un vector con ${meta.embedding_model} y se guarda en Chroma, en disco local.`,
      tag: "una vez",
      chips: [meta.embedding_model, "Chroma · local"],
    },
  ];
  const query: Step[] = [
    {
      title: "Pregunta del estudiante",
      detail: "En lenguaje cotidiano, sin el vocabulario de la norma.",
      chips: ["lenguaje cotidiano"],
    },
    {
      title: `${c.rerank_candidates} candidatos por significado`,
      detail: `La pregunta se convierte en vector con el mismo modelo y se traen los ${c.rerank_candidates} fragmentos más cercanos.`,
      chips: [`candidatos = ${c.rerank_candidates}`, meta.embedding_model],
    },
    {
      title: "Reranker",
      detail: `${meta.reranker_model} lee cada par (pregunta, fragmento) y los reordena por relevancia real.`,
      chips: [meta.reranker_model],
    },
    {
      title: `Top-${c.top_k} con tope de ${c.max_per_doc} por documento`,
      detail: `Se quedan los ${c.top_k} mejores, con un máximo de ${c.max_per_doc} del mismo documento para que una pregunta sobre la ley no se responda solo con el reglamento de la universidad. Después se agregan hasta ${c.max_extra_chunks} fragmentos extra que habría dejado entrar un tope de ${c.extra_cap}.`,
      chips: [`top_k = ${c.top_k}`, `max_per_doc = ${c.max_per_doc}`, `extra_cap = ${c.extra_cap}`, `max_extra = ${c.max_extra_chunks}`],
    },
    {
      title: "Respuesta del LLM",
      detail: `${meta.llm} en Ollama, temperatura ${c.temperature}, seed ${c.seed}. El prompt exige citar cada afirmación, decir “los documentos no cubren” cuando no hay respaldo y avisar si algo está derogado.`,
      chips: [meta.llm, `temperatura ${c.temperature}`, `seed ${c.seed}`, "Ollama"],
    },
    {
      title: "Citas y notas por código",
      detail:
        "El código compara cada cita del modelo con los fragmentos recuperados y la reescribe en su forma exacta (norma + artículo + versión); después agrega las notas de vigencia de lo citado y el aviso final. Una cita que no coincide con ningún fragmento queda tal como la escribió el modelo, sin enlace.",
      chips: ["norma + artículo + versión", "notas de vigencia"],
    },
  ];

  return (
    <>
      <Section
        eyebrow="01 · Una vez"
        title={
          <>
            Preparar <em>el corpus</em>
          </>
        }
        id="pipeline"
        lead="Los PDF oficiales se convierten en fragmentos con metadata y se indexan en disco. Se repite solo si cambian los documentos."
      >
        <Flow label="Preparación del corpus" steps={ingest} />
      </Section>

      <Section
        eyebrow="02 · En cada pregunta"
        title={
          <>
            De la pregunta a <em>la cita exacta</em>
          </>
        }
        id="consulta"
        lead="Baja con el scroll: cada paso se enciende cuando llega a la pantalla."
      >
        <Flow label="Cada pregunta" steps={query} start={ingest.length + 1} />
      </Section>

      <Section
        eyebrow="03 · Decisiones"
        title={
          <>
            Lo que <em>se midió</em> antes de decidir
          </>
        }
        id="decisiones"
      >
        <ul className="grid gap-4 md:grid-cols-2">
          <li>
            <Card className="h-full">
              <h3 className="display text-xl">Por qué un reranker</h3>
              <p className="mt-2 text-sm text-muted">
                Los embeddings acercan significado, pero el reranker decide mejor entre fragmentos parecidos. En la
                línea base de 18 preguntas dio 16 aciertos frente a 15 sin él (cada configuración ganó una pregunta
                distinta); quedó por defecto y el tope por documento corrigió su punto débil.
              </p>
            </Card>
          </li>
          <li>
            <Card className="h-full">
              <h3 className="display text-xl">Por qué no se enriquecieron los fragmentos</h3>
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

      <Section eyebrow="04 · Límites" title="Lo que no hace" id="limites">
        <ul className="grid gap-3 text-muted [&>li]:relative [&>li]:rounded-card [&>li]:border [&>li]:border-line [&>li]:bg-surface [&>li]:p-5 [&>li]:pl-12 [&>li]:before:absolute [&>li]:before:top-[1.6rem] [&>li]:before:left-5 [&>li]:before:size-2 [&>li]:before:rounded-full [&>li]:before:bg-accent">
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
