import { describe, expect, it } from "vitest";

import { EMPTY_FILTERS, filterQuestions, type QuestionSummary } from "./model";

const items: QuestionSummary[] = [
  { id: 9, question: "¿Cuántos idiomas pide la UTP?", type: "utp", segment: "v1", verdict: "ok", docs: ["Reglamento GyT UTP v13"] },
  { id: 13, question: "¿Desde cuándo rige el plazo?", type: "validity", segment: "v1", verdict: "partial", docs: ["RCD 0003-2026"] },
  { id: 30, question: "¿Puedo reclamar la nota de sustentación?", type: "utp", segment: "v2-nuevas", verdict: null, docs: [] },
];

const ids = (f = {}) => filterQuestions(items, { ...EMPTY_FILTERS, ...f }).map((q) => q.id);

describe("filterQuestions", () => {
  it("returns everything with empty filters", () => {
    expect(ids()).toEqual([9, 13, 30]);
  });

  it("searches the question text without accents and by id", () => {
    expect(ids({ query: "sustentacion" })).toEqual([30]);
    expect(ids({ query: "13" })).toEqual([13]);
  });

  it("combines type, verdict and document filters", () => {
    expect(ids({ type: "utp", verdict: "ok" })).toEqual([9]);
    expect(ids({ verdict: "none" })).toEqual([30]);
    expect(ids({ doc: "RCD 0003-2026" })).toEqual([13]);
  });
});
