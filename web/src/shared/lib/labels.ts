import type { Decision, QuestionType, Verdict } from "@/shared/data/schema";

export const TYPE_LABELS: Record<QuestionType, string> = {
  ley: "Ley 30220",
  sunedu: "SUNEDU",
  utp: "Reglamento UTP",
  derogated: "Norma derogada",
  validity: "Vigencia",
  cross_doc: "Varias normas",
  out_of_scope: "Fuera de alcance",
  partial: "Cobertura parcial",
};

export const VERDICT_LABELS: Record<Verdict | "none", string> = {
  ok: "Acierto",
  partial: "Parcial",
  fail: "Fallo",
  none: "Sin calificar",
};

export const DECISION_LABELS: Record<Decision, string> = {
  adopted: "Adoptado",
  rejected: "Descartado",
  reverted: "Revertido",
  reference: "Referencia",
  confirmation: "Confirmación",
};

export const SEGMENT_LABELS = {
  "v1": "v1 (18, usadas para ajustar)",
  "v2-nuevas": "v2-nuevas (27, nunca vistas al congelar)",
} as const;

/** Names of eval/compare.py checks. The raw and full variants look at the answer before and after the code's notes. */
export const CHECK_LABELS: Record<string, string> = {
  "must_say(full)": "Falta un término obligatorio",
  "must_say(raw)": "Falta un término obligatorio",
  "must_not_say(full)": "Aparece un término prohibido",
  "must_not_say(raw)": "Aparece un término prohibido",
  retrieval: "Una fuente esperada no se recuperó",
  citation: "Una fuente esperada no se citó",
  coverage: "La cobertura declarada no es la esperada",
};

/** The chunker writes these two marks in English inside the fragment path; the demo shows them in Spanish. */
export function headingLabel(heading: string): string {
  return heading.replace("amended by", "modificado por").replace("incorporated by", "incorporado por");
}
