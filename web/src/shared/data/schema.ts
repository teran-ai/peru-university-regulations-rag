import { z } from "zod";

// Contract of data/*.json, written by scripts/export_demo.py (SCHEMA_VERSION). Change both together.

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

const tally = z.object({
  questions: z.number().int(),
  ok: z.number().int(),
  partial: z.number().int(),
  fail: z.number().int(),
});
const graded = tally.extend({ to_grade: z.number().int() });

export const metaSchema = z.object({
  schema_version: z.literal(1),
  generated_on: z.string(),
  commit: z.string(),
  llm: z.string(),
  embedding_model: z.string(),
  reranker_model: z.string(),
  config: z.object({
    top_k: z.number().int(),
    rerank_candidates: z.number().int(),
    max_per_doc: z.number().int(),
    extra_cap: z.number().int(),
    max_extra_chunks: z.number().int(),
    names_guard: z.boolean(),
    query_rewrite: z.boolean(),
    enrich_v2: z.string(),
    temperature: z.number(),
    seed: z.number().int(),
    num_ctx: z.number().int(),
  }),
  grade_sources: z.array(z.string()),
  wall_time_s: z.number(),
  corpus: z.array(
    z.object({
      doc_id: z.string(),
      document: z.string(),
      short: z.string(),
      issuer: z.string(),
      version_date: z.string(),
      in_force: z.boolean(),
      scope: z.string(),
      url: z.url(),
      chunks: z.number().int(),
      excerpt_only: z.boolean(),
    }),
  ),
});

export const questionSchema = z.object({
  id: z.number().int(),
  question: z.string(),
  type: z.enum(QUESTION_TYPES),
  segment: z.enum(["v1", "v2-nuevas"]),
  expected_answer: z.string(),
  expected_sources: z.array(z.string()),
  answer: z.string(),
  answer_llm: z.string(),
  coverage: z.enum(["none", "partial", "full"]),
  citations: z.array(z.object({ citation: z.string(), chunk_id: z.string() })),
  retrieved: z.array(
    z.object({
      rank: z.number().int(),
      label: z.string(),
      chunk_id: z.string(),
      score: z.number(),
      cited: z.boolean(),
      extra: z.boolean(),
    }),
  ),
  checks: z.object({
    failed: z.array(z.string()),
    retrieval_recall: z.number().nullable(),
    citation_recall: z.number().nullable(),
    sources_not_retrieved: z.array(z.string()),
    must_say_missing: z.array(z.string()),
    coverage_ok: z.boolean(),
  }),
  grade: z.object({
    verdict: z.enum(VERDICTS).nullable(),
    status: z.enum(["inherited", "to_grade"]),
    source: z.string().nullable(),
  }),
  timings: z.object({ search_s: z.number(), generate_s: z.number() }),
  prompt_tokens: z.number().int(),
});

export const chunkSchema = z.object({
  chunk_id: z.string(),
  doc_id: z.string(),
  citation: z.string(),
  heading: z.string(),
  article: z.string(),
  page: z.number().int(),
  page_end: z.number().int(),
  in_force: z.boolean(),
  note: z.string(),
  text: z.string(),
  excerpt: z.boolean(),
});

export const evaluationSchema = z.object({
  development: graded.extend({
    by_segment: z.record(z.string(), graded),
    by_type: z.record(z.string(), graded),
  }),
  blind: tally.extend({ no_overlap: tally }),
  export: graded,
  automatic: z.object({
    all_checks_ok: z.number().int(),
    questions: z.number().int(),
    sources_retrieved: z.number().int(),
    sources_expected: z.number().int(),
  }),
});

export const experimentSchema = z.object({
  id: z.string(),
  date: z.string(),
  name: z.string(),
  change: z.string(),
  questions: z.string(),
  metric: z.string(),
  before: z.string(),
  after: z.string(),
  decision: z.enum(DECISIONS),
  log_heading: z.string(),
});

export const questionsSchema = z.array(questionSchema);
export const chunksSchema = z.record(z.string(), chunkSchema);
export const experimentsSchema = z.array(experimentSchema);

export type Meta = z.infer<typeof metaSchema>;
export type CorpusDoc = Meta["corpus"][number];
export type Question = z.infer<typeof questionSchema>;
export type QuestionType = Question["type"];
export type Retrieved = Question["retrieved"][number];
export type Verdict = (typeof VERDICTS)[number];
export type Chunk = z.infer<typeof chunkSchema>;
export type Evaluation = z.infer<typeof evaluationSchema>;
export type Tally = z.infer<typeof tally>;
export type Experiment = z.infer<typeof experimentSchema>;
export type Decision = Experiment["decision"];
