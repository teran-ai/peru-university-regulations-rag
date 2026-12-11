// Closed value lists of the data contract. Apart from schema.ts so client components can use them without bundling zod.

export const QUESTION_TYPES = [
  "ley",
  "sunedu",
  "utp",
  "derogated",
  "validity",
  "cross_doc",
  "out_of_scope",
  "partial",
] as const;
export const VERDICTS = ["ok", "partial", "fail"] as const;
export const DECISIONS = ["adopted", "rejected", "reverted", "reference", "confirmation"] as const;
