import type { ReactNode } from "react";

import type { Verdict } from "@/shared/data/schema";
import { VERDICT_LABELS } from "@/shared/lib/labels";

function cx(...classes: (string | false | null | undefined)[]) {
  return classes.filter(Boolean).join(" ");
}

export function Container({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cx("mx-auto w-full max-w-5xl px-4 sm:px-6", className)}>{children}</div>;
}

export function PageHeader({ title, lead }: { title: string; lead?: ReactNode }) {
  return (
    <header className="mb-8 border-b border-line pb-6">
      <h1 className="text-3xl font-semibold tracking-tight text-balance sm:text-4xl">{title}</h1>
      {lead && <p className="mt-3 max-w-3xl text-lg text-muted">{lead}</p>}
    </header>
  );
}

export function Section({
  title,
  id,
  children,
}: {
  title: string;
  id?: string;
  children: ReactNode;
}) {
  const headingId = id ? `${id}-titulo` : undefined;
  return (
    <section id={id} aria-labelledby={headingId} className="mt-12 first:mt-0">
      <h2 id={headingId} className="mb-4 text-xl font-semibold tracking-tight">
        {title}
      </h2>
      {children}
    </section>
  );
}

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cx("rounded-lg border border-line bg-surface p-4 sm:p-5", className)}>
      {children}
    </div>
  );
}

/** The fixed notice the demo shows wherever answers appear. */
export function PregeneratedNotice({ date }: { date?: string }) {
  return (
    <aside
      aria-label="Aviso"
      className="rounded-lg border border-accent/40 bg-accent-soft px-4 py-3 text-sm"
    >
      <strong className="font-semibold">Respuestas pregeneradas con el sistema corriendo localmente.</strong>{" "}
      Esta página no consulta ningún modelo: muestra lo que el RAG respondió en una computadora local (Ollama, sin APIs
      externas){date ? `, el ${formatDate(date)}` : ""}. Es información referencial; verifica siempre el texto oficial
      vigente.
    </aside>
  );
}

const VERDICT_STYLE: Record<Verdict | "none", { cls: string; icon: string }> = {
  ok: { cls: "bg-ok-soft text-ok border-ok/40", icon: "✓" },
  partial: { cls: "bg-partial-soft text-partial border-partial/40", icon: "◐" },
  fail: { cls: "bg-fail-soft text-fail border-fail/40", icon: "✕" },
  none: { cls: "bg-sunken text-muted border-line", icon: "?" },
};

/** Manual grade: icon + word, never color alone. */
export function VerdictBadge({ verdict }: { verdict: Verdict | null }) {
  const key = verdict ?? "none";
  const { cls, icon } = VERDICT_STYLE[key];
  return (
    <span
      className={cx(
        "inline-flex shrink-0 items-center gap-1 rounded-full border px-2 py-0.5 text-xs font-medium",
        cls,
      )}
    >
      <span aria-hidden="true">{icon}</span>
      {VERDICT_LABELS[key]}
    </span>
  );
}

export function Tag({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "accent" }) {
  return (
    <span
      className={cx(
        "inline-flex items-center rounded border px-1.5 py-0.5 text-xs",
        tone === "accent"
          ? "border-accent/40 bg-accent-soft text-accent"
          : "border-line bg-sunken text-muted",
      )}
    >
      {children}
    </span>
  );
}

export function Stat({ value, label, hint }: { value: ReactNode; label: string; hint?: string }) {
  return (
    <div className="rounded-lg border border-line bg-surface p-4">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="mt-1 text-2xl font-semibold tabular-nums">{value}</dd>
      {hint && <dd className="mt-1 text-xs text-muted">{hint}</dd>}
    </div>
  );
}

export function ExternalLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="text-accent underline decoration-accent/40 underline-offset-2 hover:decoration-accent"
    >
      {children}
      <span className="sr-only"> (se abre en una pestaña nueva)</span>
    </a>
  );
}

export function formatDate(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString("es-PE", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
}

export { cx };
