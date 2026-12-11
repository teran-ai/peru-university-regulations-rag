import type { DemoData } from "@/shared/data/load";
import type { Decision, Tally } from "@/shared/data/schema";
import { DECISION_LABELS, SEGMENT_LABELS, TYPE_LABELS } from "@/shared/lib/labels";
import { percent } from "@/shared/lib/text";
import { Card, Section, cx } from "@/shared/ui";

const DECISION_STYLE: Record<Decision, string> = {
  adopted: "border-ok/40 bg-ok-soft text-ok",
  rejected: "border-fail/40 bg-fail-soft text-fail",
  reverted: "border-partial/40 bg-partial-soft text-partial",
  reference: "border-line bg-sunken text-muted",
  confirmation: "border-accent/40 bg-accent-soft text-accent",
};

const th = "px-3 py-2 text-left font-medium";
const td = "px-3 py-2 align-top";

function TallyRow({ label, t }: { label: string; t: Tally }) {
  return (
    <tr className="border-t border-line">
      <th scope="row" className={cx(td, "text-left font-normal")}>
        {label}
      </th>
      <td className={cx(td, "text-right tabular-nums")}>{t.questions}</td>
      <td className={cx(td, "text-right tabular-nums")}>
        {t.ok} <span className="text-muted">({percent(t.ok, t.questions)})</span>
      </td>
      <td className={cx(td, "text-right tabular-nums")}>{t.partial}</td>
      <td className={cx(td, "text-right tabular-nums")}>{t.fail}</td>
    </tr>
  );
}

function TallyTable({ caption, rows }: { caption: string; rows: [string, Tally][] }) {
  return (
    <div className="overflow-x-auto rounded-lg border border-line bg-surface">
      <table className="w-full min-w-[32rem] text-sm">
        <caption className="px-3 pt-3 text-left font-medium">{caption}</caption>
        <thead className="text-muted">
          <tr>
            <th scope="col" className={th}>
              Conjunto
            </th>
            <th scope="col" className={cx(th, "text-right")}>
              Preguntas
            </th>
            <th scope="col" className={cx(th, "text-right")}>
              ✅ Acierto
            </th>
            <th scope="col" className={cx(th, "text-right")}>
              ⚠️ Parcial
            </th>
            <th scope="col" className={cx(th, "text-right")}>
              ❌ Fallo
            </th>
          </tr>
        </thead>
        <tbody>
          {rows.map(([label, t]) => (
            <TallyRow key={label} label={label} t={t} />
          ))}
        </tbody>
      </table>
    </div>
  );
}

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
  return (
    <>
      <Section title="Metodología" id="metodologia">
        <ul className="grid gap-4 md:grid-cols-2">
          {METHOD.map((m) => (
            <li key={m.title}>
              <Card className="h-full">
                <h3 className="font-semibold">{m.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted">{m.body}</p>
              </Card>
            </li>
          ))}
        </ul>
      </Section>

      <Section title="Resultados de la configuración actual" id="resultados">
        <div className="space-y-6">
          <TallyTable
            caption="Set de desarrollo (calificación manual)"
            rows={[
              ...Object.entries(dev.by_segment).map(
                ([k, t]) => [SEGMENT_LABELS[k as keyof typeof SEGMENT_LABELS] ?? k, t] as [string, Tally],
              ),
              ["Total", dev],
            ]}
          />
          <TallyTable
            caption="Set ciego (corrida única; solo cifras agregadas)"
            rows={[
              ["Sin solapes con el desarrollo", blind.no_overlap],
              ["Total", blind],
            ]}
          />
          <p className="text-sm text-muted">
            Controles automáticos en el desarrollo: {automatic.all_checks_ok} de {automatic.questions} respuestas pasan
            todos; {automatic.sources_retrieved} de {automatic.sources_expected} fuentes esperadas (
            {percent(automatic.sources_retrieved, automatic.sources_expected)}) llegan a los fragmentos que recibe el modelo (top-{data.meta.config.top_k} + hasta{" "}
            {data.meta.config.max_extra_chunks} extras).
          </p>
          <details className="rounded-lg border border-line bg-surface p-4">
            <summary className="cursor-pointer font-medium">Desarrollo por tipo de pregunta</summary>
            <div className="mt-3">
              <TallyTable
                caption="Por tipo"
                rows={Object.entries(dev.by_type).map(
                  ([k, t]) => [TYPE_LABELS[k as keyof typeof TYPE_LABELS] ?? k, t] as [string, Tally],
                )}
              />
            </div>
          </details>
        </div>
      </Section>

      <Section title="Experimentos, adoptados y descartados" id="experimentos">
        <p className="mb-4 max-w-3xl text-muted">
          Un cambio a la vez, cada uno en su propia variante, y el valor por defecto solo cambia si mejora. Lo que no
          se adopta queda como opción apagada y registrado.
        </p>
        <div className="overflow-x-auto rounded-lg border border-line bg-surface">
          <table className="w-full min-w-[48rem] text-sm">
            <caption className="sr-only">Experimentos con su métrica antes y después y la decisión</caption>
            <thead className="text-muted">
              <tr>
                <th scope="col" className={th}>
                  Fecha
                </th>
                <th scope="col" className={th}>
                  Experimento
                </th>
                <th scope="col" className={th}>
                  Medido en
                </th>
                <th scope="col" className={th}>
                  Antes → después
                </th>
                <th scope="col" className={th}>
                  Decisión
                </th>
              </tr>
            </thead>
            <tbody>
              {data.experiments.map((e) => (
                <tr key={e.id} className="border-t border-line">
                  <td className={cx(td, "whitespace-nowrap tabular-nums text-muted")}>{e.date}</td>
                  <th scope="row" className={cx(td, "text-left font-normal")}>
                    <span className="font-medium">{e.name}</span>
                    <span className="block text-muted">{e.change}</span>
                  </th>
                  <td className={td}>
                    {e.questions}
                    <span className="block text-muted">{e.metric}</span>
                  </td>
                  <td className={cx(td, "tabular-nums")}>
                    {e.before} → <strong className="font-semibold">{e.after}</strong>
                  </td>
                  <td className={td}>
                    <span
                      className={cx(
                        "inline-block rounded-full border px-2 py-0.5 text-xs font-medium whitespace-nowrap",
                        DECISION_STYLE[e.decision],
                      )}
                    >
                      {DECISION_LABELS[e.decision]}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="mt-3 text-sm text-muted">
          Calificación manual expresada como aciertos / parciales / fallos. Detalle de cada experimento en{" "}
          <code className="font-mono">docs/log.md</code> del repositorio.
        </p>
      </Section>
    </>
  );
}
