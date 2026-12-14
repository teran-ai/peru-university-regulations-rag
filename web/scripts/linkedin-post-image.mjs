// Renders the LinkedIn post image (1080×1350) with the look of the share image (scripts/brand-images.mjs):
//   ../docs/img/linkedin-post.png
// Its text summarizes docs/log.md (query rewriting, chunk enrichment, reranker + cap per document): keep them in step.
// Run from web/:  node scripts/linkedin-post-image.mjs
// Needs Google Chrome (CHROME=path to override) and a network connection for the web fonts.

import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

import {
  DOT_RADIUS,
  DOTS,
  MAP_HEIGHT,
  MAP_WIDTH,
} from "../src/features/overview/components/peru-dots.ts";

const CHROME = process.env.CHROME ?? "C:/Program Files/Google/Chrome/Application/chrome.exe";
const OUT = join(process.cwd(), "..", "docs", "img", "linkedin-post.png");
const read = (path) => readFileSync(path, "utf8");
const json = (name) => JSON.parse(read(`data/${name}.json`));
const tmp = mkdtempSync(join(tmpdir(), "post-"));

const starts = new Map();
let total = 0;
for (const doc of json("meta").corpus) {
  starts.set(doc.doc_id, total);
  total += doc.chunks;
}
const toDot = (id) => {
  const cut = id.lastIndexOf("-");
  return starts.get(id.slice(0, cut)) + Number(id.slice(cut + 1)) - 1;
};
const q = json("questions").find((x) => x.id === 36); // the question the share image lights;
const lit = new Set(q.retrieved.filter((r) => !r.extra).map((r) => toDot(r.chunk_id)));
const dots = DOTS.map(([x, y], i) =>
  lit.has(i)
    ? `<circle cx="${x}" cy="${y}" r="${DOT_RADIUS * 3}" fill="#ff6b5e" opacity=".16"/><circle cx="${x}" cy="${y}" r="${DOT_RADIUS * 1.45}" fill="#ff6b5e"/>`
    : `<circle cx="${x}" cy="${y}" r="${DOT_RADIUS}" fill="#30445f"/>`,
).join("");
const logo = read("brand/teran-fondo-oscuro.svg").replace(/<rect[^>]*\/>/, "");
const SCALE = 0.98;

const html = `<!doctype html><html lang="es"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Syne:wght@700&family=Sora:wght@400;600&family=IBM+Plex+Mono:wght@500&display=block">
<style>
  * { margin: 0; box-sizing: border-box }
  body { width: 1080px; height: 1350px; overflow: hidden; position: relative; color: #f3f0e8; background: #0c1927; font-family: Sora }
  .glow { position: absolute; right: -120px; top: -40px; width: 620px; height: 600px; background: radial-gradient(closest-side, rgb(255 107 94 / .14), transparent) }
  .lattice { position: absolute; inset: 0; opacity: .08; background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='48' height='48' fill='none' stroke='%2398a2b6'%3E%3Cpath d='M0 24h8v-8h8V8h8V0M48 24h-8v8h-8v8h-8v8'/%3E%3Cpath d='M24 0v8h8v8h8v8h8M24 48v-8h-8v-8H8v-8H0' opacity='.45'/%3E%3C/svg%3E"); mask: linear-gradient(to bottom, #000, transparent 45%) }
  .map { position: absolute; right: 56px; top: 54px; width: ${MAP_WIDTH * SCALE}px; height: ${MAP_HEIGHT * SCALE}px; opacity: .95 }
  .wrap { position: absolute; inset: 0; padding: 76px 72px 0 }
  .eyebrow { display: flex; align-items: center; gap: 16px; font: 500 19px "IBM Plex Mono"; letter-spacing: .14em; text-transform: uppercase; color: #c9ad7d }
  .eyebrow::before { content: ""; width: 36px; height: 2px; background: #ff6b5e }
  h1 { margin-top: 26px; width: 640px; font: 700 70px/1.04 Syne; letter-spacing: -.03em }
  h1 em { font-style: normal; color: #ff6b5e }
  .sub { margin-top: 22px; width: 600px; font-size: 23px; line-height: 1.45; color: #a3adbd }
  .label { margin: 66px 0 18px; font: 500 17px "IBM Plex Mono"; letter-spacing: .16em; text-transform: uppercase; color: #c9ad7d }
  .card { display: flex; gap: 22px; align-items: flex-start; padding: 30px 32px; border: 1px solid #22324a; border-radius: 18px; background: #111f31; margin-bottom: 16px }
  .mark { flex: none; width: 40px; height: 40px; border-radius: 50%; display: grid; place-items: center; font: 600 21px Sora }
  .no { background: #3b1a1b; color: #ff8f85 }
  .ok { background: #12301f; color: #74d39c }
  .card h2 { font: 600 25px/1.3 Sora }
  .card p { margin-top: 6px; font-size: 20px; line-height: 1.45; color: #a3adbd }
  .fig { color: #f3f0e8; font-family: "IBM Plex Mono"; font-weight: 500 }
  .fig b { color: #ff8a7f; font-weight: 500 }
  .lesson { margin-top: 52px; padding: 4px 0 4px 26px; border-left: 3px solid #ff6b5e; font-size: 23px; line-height: 1.45 }
  .lesson span { color: #a3adbd }
  .foot { position: absolute; left: 72px; right: 72px; bottom: 54px; display: flex; align-items: center; justify-content: space-between }
  .foot svg { display: block; height: 42px; width: auto }
  .url { font: 500 18px "IBM Plex Mono"; color: #a3adbd }
  .rule { position: absolute; inset: auto 0 0; height: 6px; background: linear-gradient(to right, #ff6b5e, #b3261e 45%, transparent) }
</style></head><body>
<div class="lattice"></div><div class="glow"></div>
<div class="map"><svg viewBox="0 0 ${MAP_WIDTH} ${MAP_HEIGHT}" width="100%" height="100%" style="overflow:visible">${dots}</svg></div>
<div class="wrap">
  <div class="eyebrow">RAG · evaluado a mano · 100 % local</div>
  <h1>Lo que más me enseñó fue lo que <em>descarté</em></h1>
  <p class="sub">Un RAG sobre la Ley Universitaria, SUNEDU y un reglamento de grados. Un experimento a la vez, medido contra preguntas calificadas a mano.</p>

  <div class="label">Descartado</div>
  <div class="card"><div class="mark no">✕</div><div>
    <h2>Reescribir la consulta con el LLM</h2>
    <p>3 variantes + RRF. <span class="fig">Recall <b>0,956 → 0,794</b> · tiempo <b>4 s → 9 s</b></span></p>
  </div></div>
  <div class="card"><div class="mark no">✕</div><div>
    <h2>Enriquecer los chunks con contexto</h2>
    <p>Dos rondas y varias variantes. Ninguna superó a la base.</p>
  </div></div>

  <div class="label">Conservado</div>
  <div class="card"><div class="mark ok">✓</div><div>
    <h2>Reranker + tope de fragmentos por documento</h2>
    <p>Para que un solo reglamento no acapare la respuesta.</p>
  </div></div>

  <p class="lesson">“No lo cubre la norma”, cuando el dato sí existe, <span>también cuenta como fallo.</span></p>
</div>
<div class="foot"><div class="logo">${logo}</div><div class="url">rag-normativa-universitaria.vercel.app</div></div>
<div class="rule"></div>
<script>
  const svg = document.querySelector(".logo svg"), box = svg.getBBox();
  svg.setAttribute("viewBox", [box.x, box.y, box.width, box.height].join(" "));
  svg.removeAttribute("width"); svg.removeAttribute("height");
</script>
</body></html>`;

const page = join(tmp, "page.html");
writeFileSync(page, html);
execFileSync(
  CHROME,
  [
    "--headless=new",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
    "--virtual-time-budget=8000",
    `--user-data-dir=${join(tmp, "profile")}`,
    "--window-size=1080,1350",
    `--screenshot=${OUT}`,
    pathToFileURL(page).href,
  ],
  { stdio: "ignore" },
);
console.log("ok", OUT);
