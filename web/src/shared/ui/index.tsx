import type { ReactNode } from "react";

import type { Verdict } from "@/shared/data/schema";
import { VERDICT_LABELS } from "@/shared/lib/labels";

function cx(...classes: (string | false | null | undefined)[]) {
  return classes.filter(Boolean).join(" ");
}

export function Container({ children, className }: { children: ReactNode; className?: string }) {
  return <div className={cx("mx-auto w-full max-w-6xl px-5 sm:px-8", className)}>{children}</div>;
}

export function PageHeader({ title, lead }: { title: string; lead?: ReactNode }) {
  return (
    <header className="mb-10 border-b border-line pb-8">
      <h1 className="display text-5xl text-balance sm:text-6xl">{title}</h1>
      {lead && <p className="measure mt-4 text-lg text-muted">{lead}</p>}
    </header>
  );
}

export function Section({
  title,
  id,
  eyebrow,
  lead,
  children,
}: {
  /** May hold an <em> for the italic accent of the display face. */
  title: ReactNode;
  id?: string;
  /** Small mono kicker above the title, e.g. "01 · El problema". */
  eyebrow?: string;
  lead?: ReactNode;
  children: ReactNode;
}) {
  const headingId = id ? `${id}-titulo` : undefined;
  return (
    <section id={id} aria-labelledby={headingId} className="mt-20 first:mt-0 sm:mt-28">
      <div className="reveal mb-8">
        {eyebrow && <p className="eyebrow mb-3">{eyebrow}</p>}
        <h2 id={headingId} className="display text-4xl text-balance sm:text-5xl">
          {title}
        </h2>
        {lead && <p className="measure mt-4 text-muted">{lead}</p>}
      </div>
      {children}
    </section>
  );
}

export function Card({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cx("rounded-card border border-line bg-surface p-5 shadow-card sm:p-6", className)}>
      {children}
    </div>
  );
}

/** The fixed notice the demo shows wherever answers appear. */
export function PregeneratedNotice({ date }: { date?: string }) {
  return (
    <aside
      aria-label="Aviso"
      className="flex gap-3 rounded-card border border-accent/30 bg-accent-soft/60 px-4 py-3 text-sm leading-relaxed"
    >
      <span aria-hidden="true" className="mt-1.5 size-2 shrink-0 rounded-full bg-accent" />
      <p>
        <strong className="font-semibold">Respuestas pregeneradas con el sistema corriendo localmente.</strong>{" "}
        <span className="text-muted">
          Esta página no consulta ningún modelo: muestra lo que el RAG respondió en una computadora local (Ollama, sin
          APIs externas){date ? `, el ${formatDate(date)}` : ""}. Es información referencial; verifica siempre el texto
          oficial vigente.
        </span>
      </p>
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
        "inline-flex shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        cls,
      )}
    >
      <span aria-hidden="true" className="grid size-3.5 place-items-center rounded-full bg-current/15 text-[0.6rem] leading-none">
        {icon}
      </span>
      {VERDICT_LABELS[key]}
    </span>
  );
}

export function Tag({ children, tone = "neutral" }: { children: ReactNode; tone?: "neutral" | "accent" }) {
  return (
    <span
      className={cx(
        "inline-flex items-center rounded-md border px-2 py-0.5 font-mono text-xs",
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
    <div className="rounded-card border border-line bg-surface p-5 shadow-card">
      <dt className="text-sm text-muted">{label}</dt>
      <dd className="display mt-2 text-5xl tabular-nums">{value}</dd>
      {hint && <dd className="mt-2 text-xs text-muted">{hint}</dd>}
    </div>
  );
}

export function ExternalLink({ href, children }: { href: string; children: ReactNode }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="text-accent underline decoration-accent/40 underline-offset-4 transition-colors hover:decoration-accent"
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
