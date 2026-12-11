import { readFileSync } from "node:fs";
import { join } from "node:path";
import { z } from "zod";

import {
  chunksSchema,
  evaluationSchema,
  experimentsSchema,
  metaSchema,
  questionsSchema,
  type Chunk,
  type Evaluation,
  type Experiment,
  type Meta,
  type Question,
} from "./schema";

export type DemoData = {
  meta: Meta;
  questions: Question[];
  chunks: Record<string, Chunk>;
  evaluation: Evaluation;
  experiments: Experiment[];
};

function parseFile<T>(dir: string, name: string, schema: z.ZodType<T>): T {
  const raw: unknown = JSON.parse(readFileSync(join(dir, name), "utf8"));
  const result = schema.safeParse(raw);
  if (!result.success) {
    throw new Error(`data/${name} does not match the contract:\n${z.prettifyError(result.error)}`);
  }
  return result.data;
}

/** Cross-file checks that a schema alone cannot express. Returns the problems found. */
export function integrityProblems(data: DemoData): string[] {
  const problems: string[] = [];
  const docs = new Set(data.meta.corpus.map((d) => d.doc_id));
  for (const q of data.questions) {
    for (const r of q.retrieved) {
      if (!data.chunks[r.chunk_id]) problems.push(`#${q.id}: chunk ${r.chunk_id} missing in chunks.json`);
    }
    for (const c of q.citations) {
      if (!q.retrieved.some((r) => r.chunk_id === c.chunk_id)) {
        problems.push(`#${q.id}: cited chunk ${c.chunk_id} was not retrieved`);
      }
    }
  }
  for (const c of Object.values(data.chunks)) {
    if (!docs.has(c.doc_id)) problems.push(`chunk ${c.chunk_id}: document ${c.doc_id} not in meta.corpus`);
  }
  if (new Set(data.questions.map((q) => q.id)).size !== data.questions.length) {
    problems.push("duplicate question ids");
  }
  return problems;
}

/** Reads and validates data/*.json. Runs at build time only (Server Components, tests). */
export function readDemoData(dir: string): DemoData {
  const data: DemoData = {
    meta: parseFile(dir, "meta.json", metaSchema),
    questions: parseFile(dir, "questions.json", questionsSchema),
    chunks: parseFile(dir, "chunks.json", chunksSchema),
    evaluation: parseFile(dir, "evaluation.json", evaluationSchema),
    experiments: parseFile(dir, "experiments.json", experimentsSchema),
  };
  const problems = integrityProblems(data);
  if (problems.length) throw new Error(`data/ is inconsistent:\n${problems.join("\n")}`);
  return data;
}
