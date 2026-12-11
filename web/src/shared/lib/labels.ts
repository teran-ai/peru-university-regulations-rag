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
