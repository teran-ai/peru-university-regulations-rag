import type { DemoData } from "@/shared/data/load";
import type { Question, QuestionType, Verdict } from "@/shared/data/schema";
import { matchesQuery } from "@/shared/lib/text";

/** What the explorer list needs: serializable and light (no answers, no chunk texts). */
export type QuestionSummary = {
  id: number;
  question: string;
  type: QuestionType;
  segment: Question["segment"];
  verdict: Verdict | null;
  docs: string[]; // short names of the documents the answer cites
};

export type Filters = {
  query: string;
  type: QuestionType | "";
  verdict: Verdict | "none" | "";
  doc: string;
};

export const EMPTY_FILTERS: Filters = { query: "", type: "", verdict: "", doc: "" };

export function toSummaries(data: Pick<DemoData, "questions" | "chunks" | "meta">): QuestionSummary[] {
  const short = new Map(data.meta.corpus.map((d) => [d.doc_id, d.short]));
  return data.questions.map((q) => ({
    id: q.id,
    question: q.question,
    type: q.type,
    segment: q.segment,
    verdict: q.grade.verdict,
    docs: [
      ...new Set(q.citations.map((c) => short.get(data.chunks[c.chunk_id].doc_id) ?? c.chunk_id)),
    ],
  }));
}

export function filterQuestions(items: QuestionSummary[], f: Filters): QuestionSummary[] {
  return items.filter(
    (q) =>
      (!f.query || matchesQuery(`${q.id} ${q.question}`, f.query)) &&
      (!f.type || q.type === f.type) &&
      (!f.verdict || (q.verdict ?? "none") === f.verdict) &&
      (!f.doc || q.docs.includes(f.doc)),
  );
}
