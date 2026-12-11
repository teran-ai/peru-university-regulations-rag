import type { CSSProperties } from "react";

import type { DemoData } from "@/shared/data/load";
import type { Decision } from "@/shared/data/schema";
import { DECISION_LABELS, TYPE_LABELS } from "@/shared/lib/labels";
import { percent } from "@/shared/lib/text";
import { Section, VerdictBar, cx } from "@/shared/ui";
import { CountUp } from "@/shared/ui/CountUp";

const DECISION_STYLE: Record<Decision, { badge: string; dot: string }> = {
  adopted: { badge: "border-ok/40 bg-ok-soft text-ok", dot: "bg-ok ring-ok/25" },
  rejected: { badge: "border-fail/40 bg-fail-soft text-fail", dot: "bg-fail ring-fail/25" },
  reverted: { badge: "border-partial/40 bg-partial-soft text-partial", dot: "bg-partial ring-partial/25" },
  reference: { badge: "border-line bg-sunken text-muted", dot: "bg-line-strong ring-line/40" },
  confirmation: { badge: "border-accent/40 bg-accent-soft text-accent", dot: "bg-accent ring-accent/25" },
};

const DECISION_ICON: Record<Decision, string> = {
  adopted: "✓",
  rejected: "✕",
  reverted: "↺",
  reference: "◇",
  confirmation: "★",
};

const METHOD = [
  {
    title: "Set sin sesgo",
    body: "45 preguntas con respuesta y fuentes verificadas a mano contra el texto de las normas. Las 18 de v1 se usaron para ajustar el sistema; las 27 de v2 las redactó un LLM desde las normas, sin correr el RAG, se revisaron a mano y se congelaron antes de que el sistema las viera, con voz de estudiante y evitando el vocabulario del artículo (un chequeo automático avisa si una pregunta copia 4 o más palabras seguidas de su fuente). Desde el congelamiento solo se corrigen errores de verificación, nunca una pregunta porque el sistema falla.",
  },
  {
    title: "Piso de ruido",
    body: "Antes de comparar experimentos se midió cuánto cambia el sistema solo: 3 corridas idénticas no cambiaron ninguna de las 45 filas, y reformular el prompt con otras palabras cambió los controles de 1 (la búsqueda también varía levemente entre procesos). Por eso un experimento cuenta como mejora solo si gana 3 o más filas netas, confirmadas a mano.",
  },
  {
    title: "Calificación manual",
    body: "Cada respuesta se califica a mano: acierto, parcial o fallo. Decir “los documentos no cubren” cuando el dato sí está en el corpus es un fallo, aunque suene prudente. Respuestas idénticas reciben la misma nota. Los controles automáticos (términos obligatorios, fuentes recuperadas y citadas) orientan, pero la nota final es humana.",
  },
  {
    title: "Set ciego",
    body: "15 preguntas nuevas, redactadas por una sesión aislada que solo tenía el corpus, con el criterio de decisión fijado antes de correr. Una sola corrida: ya está consumido y no se publica para no contaminar evaluaciones futuras. El próximo set ciego vive fuera del repositorio.",
  },
];

export function Evaluation({ data }: { data: DemoData }) {
  const { development: dev, blind, automatic } = data.evaluation;
  const c = data.meta.config;
  const counts = (d: Decision) => data.experiments.filter((e) => e.decision === d).length;
  const headline = [
    { value: dev.ok, of: dev.questions, label: "aciertos en desarrollo", hint: "calificación manual" },
    {
      value: blind.no_overlap.ok,
      of: blind.no_overlap.questions,
      label: "aciertos en preguntas ciegas nuevas",
      hint: `${blind.ok} / ${blind.questions} con todas las ciegas`,
    },
    {
      value: automatic.sources_retrieved,
      of: automatic.sources_expected,
      label: "fuentes esperadas recuperadas",
      hint: `${percent(automatic.sources_retrieved, automatic.sources_expected)} en lo que recibe el modelo`,
    },
  ];

  return (
    <>
      <dl className="grid gap-4 sm:grid-cols-3">
        {headline.map((h, i) => (
          <div
            key={h.label}
            className="reveal flex flex-col rounded-card border border-line bg-surface p-6 shadow-card"
            style={{ "--i": i } as CSSProperties}
          >
            <dt className="eyebrow order-2 mt-4 text-[0.68rem]">{h.label}</dt>
            <dd className="figure order-1 text-5xl">
              <CountUp value={h.value} />
              <span className="text-[0.5em] text-muted">/{h.of}</span>
            </dd>
            <dd className="order-3 mt-1 text-sm text-muted">{h.hint}</dd>
          </div>
        ))}
      </dl>

      <Section
        eyebrow="01 · Metodología"
        title={
          <>
            Cómo se <em>midió</em>
          </>
        }
        id="metodologia"
      >
        <ol className="grid gap-4 md:grid-cols-2">
          {METHOD.map((m, i) => (
            <li
              key={m.title}
              className="reveal relative overflow-hidden rounded-card border border-line bg-surface p-6 shadow-card sm:p-7"
            >
              <span aria-hidden="true" className="figure absolute top-5 right-6 text-5xl text-line">
                {String(i + 1).padStart(2, "0")}
              </span>
              <h3 className="display text-xl">{m.title}</h3>
              <p className="mt-3 text-sm leading-relaxed text-muted">{m.body}</p>
            </li>
          ))}
        </ol>
      </Section>

      <Section
        eyebrow="02 · Resultados"
        title={
          <>
            La configuración <em>publicada</em>
          </>
        }
        id="resultados"
        lead="Cada barra es una calificación manual: verde acierto, ámbar parcial, rojo fallo; las cifras van siempre al lado."
      >
        <div className="grid gap-6">
          <div className="reveal rounded-card border border-line bg-surface p-6 shadow-card sm:p-8">
            <h3 className="display text-lg">Set de desarrollo</h3>
            <div className="mt-6 grid gap-5">
              <VerdictBar label="v1 · 18 usadas para ajustar" tally={dev.by_segment["v1"]} />
              <VerdictBar label="v2 · 27 nunca vistas al congelar" tally={dev.by_segment["v2-nuevas"]} />
              <div className="border-t border-line pt-5">
                <VerdictBar label="Total" tally={dev} emphasis />
              </div>
            </div>
          </div>
          <div className="reveal rounded-card border border-line bg-surface p-6 shadow-card sm:p-8">
            <h3 className="display text-lg">Set ciego</h3>
            <p className="mt-1 text-sm text-muted">Corrida única; solo cifras agregadas, las preguntas no se publican.</p>
            <div className="mt-6 grid gap-5">
              <VerdictBar label="Sin solapes con el desarrollo" tally={blind.no_overlap} emphasis />
              <VerdictBar label="Total" tally={blind} />
            </div>
          </div>
          <p className="text-sm text-muted">
            Controles automáticos en el desarrollo: {automatic.all_checks_ok} de {automatic.questions} respuestas pasan
            todos; {automatic.sources_retrieved} de {automatic.sources_expected} fuentes esperadas (
            {percent(automatic.sources_retrieved, automatic.sources_expected)}) llegan a los fragmentos que recibe el
            modelo (top-{c.top_k} + hasta {c.max_extra_chunks} extras).
          </p>
          <details className="group reveal rounded-card border border-line bg-surface shadow-card">
            <summary className="flex cursor-pointer list-none items-center justify-between p-5 font-medium sm:p-6">
              Desarrollo por tipo de pregunta
              <span aria-hidden="true" className="text-muted transition-transform group-open:rotate-180">
                ⌄
              </span>
            </summary>
            <div className="grid gap-4 border-t border-line p-5 sm:p-6">
              {Object.entries(dev.by_type).map(([k, t]) => (
                <VerdictBar key={k} label={TYPE_LABELS[k as keyof typeof TYPE_LABELS] ?? k} tally={t} />
              ))}
            </div>
          </details>
        </div>
      </Section>

      <Section
        eyebrow={`03 · Experimentos · ${counts("adopted")} adoptados · ${counts("rejected") + counts("reverted")} descartados o revertidos`}
        title={
          <>
            Lo que se probó, <em>también lo que no funcionó</em>
          </>
        }
        id="experimentos"
        lead="Un cambio a la vez, cada uno en su propia variante; el valor por defecto solo cambia si mejora. Lo que no se adopta queda como opción apagada y registrado."
      >
        <ol className="relative grid gap-4 before:absolute before:top-2 before:bottom-2 before:left-[0.6rem] before:w-px before:bg-gradient-to-b before:from-accent/60 before:via-line-strong before:to-transparent sm:before:left-[8.6rem]">
          {data.experiments.map((e) => {
            const st = DECISION_STYLE[e.decision];
            return (
              <li key={e.id} className="reveal relative grid gap-2 pl-9 sm:grid-cols-[7.5rem_1fr] sm:gap-10 sm:pl-0">
                <time dateTime={e.date} className="pt-4 font-mono text-xs text-muted sm:text-right">
                  {e.date}
                </time>
                <span
                  aria-hidden="true"
                  className={cx(
                    "absolute top-[1.15rem] left-[0.25rem] size-3 rounded-full ring-4 sm:left-[8.25rem]",
                    st.dot,
                  )}
                />
                <div className="rounded-card border border-line bg-surface p-5 shadow-card transition hover:border-line-strong sm:p-6">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <h3 className="font-semibold">{e.name}</h3>
                    <span
                      className={cx(
                        "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium whitespace-nowrap",
                        st.badge,
                      )}
                    >
                      <span aria-hidden="true">{DECISION_ICON[e.decision]}</span>
                      {DECISION_LABELS[e.decision]}
                    </span>
                  </div>
                  <p className="mt-2 text-sm leading-relaxed text-muted">{e.change}</p>
                  <div className="mt-4 flex flex-wrap items-center gap-x-3 gap-y-1 font-mono text-sm">
                    {e.before && e.before !== "—" && (
                      <>
                        <span className="text-muted">{e.before}</span>
                        <span aria-hidden="true" className="text-accent">
                          →
                        </span>
                        <span className="sr-only">después:</span>
                      </>
                    )}
                    <strong className="font-semibold">{e.after}</strong>
                  </div>
                  <p className="mt-1 text-xs text-muted">
                    {e.questions} · {e.metric}
                  </p>
                </div>
              </li>
            );
          })}
        </ol>
        <p className="mt-6 text-sm text-muted">
          Calificación manual expresada como aciertos / parciales / fallos. Detalle de cada experimento en{" "}
          <code className="font-mono">docs/log.md</code> del repositorio.
        </p>
      </Section>
    </>
  );
}
