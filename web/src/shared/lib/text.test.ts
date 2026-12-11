import { describe, expect, it } from "vitest";

import { answerBlocks, matchesQuery, normalize, percent } from "./text";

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
