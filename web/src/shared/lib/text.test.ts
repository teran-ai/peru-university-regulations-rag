import { describe, expect, it } from "vitest";

import { answerBlocks, matchesQuery, normalize, percent, splitCitations } from "./text";

describe("normalize and matchesQuery", () => {
  it("ignores accents, case and extra spaces", () => {
    expect(normalize("  Sustentación   PÚBLICA ")).toBe("sustentacion publica");
  });

  it("matches when every word appears, in any order", () => {
    expect(matchesQuery("¿La sustentación de tesis en la UTP es pública?", "publica tesis")).toBe(true);
    expect(matchesQuery("¿La sustentación de tesis en la UTP es pública?", "tesis doctorado")).toBe(false);
    expect(matchesQuery("cualquier texto", "  ")).toBe(true);
  });
});

describe("answerBlocks", () => {
  it("splits paragraphs and turns '* ' lines into one list", () => {
    const blocks = answerBlocks("Intro:\n* uno (A)\n* dos (B)\n\nAviso final.");
    expect(blocks).toEqual([
      { kind: "paragraph", text: "Intro:" },
      { kind: "list", items: ["uno (A)", "dos (B)"] },
      { kind: "paragraph", text: "Aviso final." },
    ]);
  });
});

describe("percent", () => {
  it("rounds and guards a zero total", () => {
    expect(percent(34, 45)).toBe("76 %");
    expect(percent(1, 0)).toBe("—");
  });
});

describe("splitCitations", () => {
  const refs = [
    { citation: "(Ley 30220, art. 13)", chunk_id: "ley-13" },
    { citation: "(Reglamento UTP, art. 10)", chunk_id: "utp-10" },
    { citation: "(Reglamento UTP, art. 25)", chunk_id: "utp-25-a" },
    { citation: "(Reglamento UTP, art. 25)", chunk_id: "utp-25-b" },
    { citation: "(RNGT art. 28, modificado por RCD 0003-2026)", chunk_id: "rcd-28" },
  ];

  it("cuts the text around a citation and drops its parentheses", () => {
    expect(splitCitations("Es permanente (Ley 30220, art. 13).", refs)).toEqual([
      { text: "Es permanente " },
      { text: "Ley 30220, art. 13", chunkId: "ley-13" },
      { text: "." },
    ]);
  });

  it("links every part of a group, also when it drops the norm, and the best ranked of a repeated citation", () => {
    expect(splitCitations("Sí (Reglamento UTP, art. 10; art. 25; art. 99).", refs)).toEqual([
      { text: "Sí (" },
      { text: "Reglamento UTP, art. 10", chunkId: "utp-10" },
      { text: "; " },
      { text: "art. 25", chunkId: "utp-25-a" },
      { text: "; art. 99)." },
    ]);
  });

  it("accepts a path before the citation", () => {
    const text = "RCD 0003-2026 > RNGT art. 28, modificado por RCD 0003-2026";
    expect(splitCitations(`(${text})`, refs)).toEqual([{ text, chunkId: "rcd-28" }]);
  });

  it("leaves other parentheses and uncited text untouched", () => {
    const text = "En treinta (30) días (Ley 99999, art. 1).";
    expect(splitCitations(text, refs)).toEqual([{ text }]);
  });
});
