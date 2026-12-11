import "server-only";

import { join } from "node:path";

import { readDemoData, type DemoData } from "./load";

export type { DemoData } from "./load";
export * from "./schema";

// next build runs from web/ (locally and on Vercel with Root Directory = web)
const DATA_DIR = join(process.cwd(), "data");

let cache: DemoData | undefined;

/** The validated demo data, read once per build. Server Components only: the import of server-only enforces it. */
export function getDemoData(): DemoData {
  cache ??= readDemoData(DATA_DIR);
  return cache;
}

export function getQuestion(id: number) {
  return getDemoData().questions.find((q) => q.id === id);
}
