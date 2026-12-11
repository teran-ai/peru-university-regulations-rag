// @vitest-environment node
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { integrityProblems, readDemoData } from "./load";

const DATA_DIR = join(__dirname, "../../../data");

describe("demo data contract", () => {
  it("parses every file of data/ and finds no cross-file problem", () => {
    const data = readDemoData(DATA_DIR);
    expect(data.questions.length).toBeGreaterThan(0);
    expect(data.meta.config.names_guard).toBe(false);
  });

  it("reports a retrieved chunk that is missing from chunks.json", () => {
    const data = readDemoData(DATA_DIR);
    const first = data.questions[0];
    const broken = { ...data, chunks: { ...data.chunks } };
    delete broken.chunks[first.retrieved[0].chunk_id];
    expect(integrityProblems(broken)).toContain(
      `#${first.id}: chunk ${first.retrieved[0].chunk_id} missing in chunks.json`,
    );
  });
});
