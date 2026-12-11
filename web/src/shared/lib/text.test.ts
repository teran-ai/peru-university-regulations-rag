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
  const citations = [
    { citation: "(Ley 30220, art. 13)", chunk_id: "ley30220-0014" },
    { citation: "(RNGT art. 15, modificado por RCD 0003-2026)", chunk_id: "rcd0003-0013" },
  ];

  it("cuts the text around every citation and keeps the chunk id", () => {
    const parts = splitCitations(
      "Es permanente (Ley 30220, art. 13). Y se corrige (RNGT art. 15, modificado por RCD 0003-2026).",
      citations,
    );
    expect(parts).toEqual([
      { text: "Es permanente " },
      { text: "(Ley 30220, art. 13)", chunkId: "ley30220-0014" },
      { text: ". Y se corrige " },
      { text: "(RNGT art. 15, modificado por RCD 0003-2026)", chunkId: "rcd0003-0013" },
      { text: "." },
    ]);
  });

  it("returns the text untouched when it cites nothing", () => {
    expect(splitCitations("Los documentos no cubren eso.", citations)).toEqual([{ text: "Los documentos no cubren eso." }]);
  });
});
