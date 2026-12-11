// Renders the share image and the icons from the site's own data and the TERÁN brand files (web/brand/):
//   src/app/opengraph-image.png (1200×630) · src/app/apple-icon.png (180×180) · src/app/favicon.ico (16, 32 and 48)
// Fixed files on purpose: a static export would serve a generated /opengraph-image without its extension.
// Run from web/ after changing the title, the fonts or the corpus:  node scripts/brand-images.mjs
// Needs Google Chrome (CHROME=path to override) and a network connection for the web fonts.

import { execFileSync } from "node:child_process";
import { mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

import { DOT_RADIUS, DOTS, MAP_HEIGHT, MAP_WIDTH } from "../src/features/overview/components/peru-dots.ts";

const CHROME = process.env.CHROME ?? "C:/Program Files/Google/Chrome/Application/chrome.exe";
const QUESTION_ID = 36; // its top-8 is lit and its citation labels the map
const APP = "src/app";
const read = (path) => readFileSync(path, "utf8");
const json = (name) => JSON.parse(read(`data/${name}.json`));
const tmp = mkdtempSync(join(tmpdir(), "brand-"));

function shoot(html, width, height, out) {
  const page = join(tmp, "page.html");
  writeFileSync(page, html);
  execFileSync(CHROME, [
    "--headless=new",
    "--hide-scrollbars",
    "--force-device-scale-factor=1",
    "--default-background-color=00000000",
    "--virtual-time-budget=8000",
    `--user-data-dir=${join(tmp, "profile")}`,
    `--window-size=${width},${height}`,
    `--screenshot=${out}`,
    pathToFileURL(page).href,
  ], { stdio: "ignore" });
  return readFileSync(out);
}

// ── Share image ──────────────────────────────────────────────────────────────

const starts = new Map();
let total = 0;
for (const doc of json("meta").corpus) {
  starts.set(doc.doc_id, total);
  total += doc.chunks;
}
const toDot = (chunkId) => {
  const cut = chunkId.lastIndexOf("-");
  return starts.get(chunkId.slice(0, cut)) + Number(chunkId.slice(cut + 1)) - 1;
};
const question = json("questions").find((q) => q.id === QUESTION_ID);
const lit = new Set(question.retrieved.filter((r) => !r.extra).map((r) => toDot(r.chunk_id)));
const cited = question.citations[0];
const [cx, cy] = DOTS[toDot(cited.chunk_id)];
const label = cited.citation.slice(1, -1).split(" — ")[0];

const dots = DOTS.map(([x, y], i) =>
  lit.has(i)
    ? `<circle cx="${x}" cy="${y}" r="${DOT_RADIUS * 3}" fill="#ff6b5e" opacity=".16"/><circle cx="${x}" cy="${y}" r="${DOT_RADIUS * 1.45}" fill="#ff6b5e"/>`
    : `<circle cx="${x}" cy="${y}" r="${DOT_RADIUS}" fill="#30445f"/>`,
).join("");
const logo = read("brand/teran-fondo-oscuro.svg").replace(/<rect[^>]*\/>/, "");
const SCALE = 1.24;
const TAG_TOP = 196; // the gap on the east side of the map, below the dot it labels

const share = `<!doctype html><html lang="es"><head><meta charset="utf-8">
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Syne:wght@700&family=Sora:wght@400&family=IBM+Plex+Mono:wght@500&display=block">
<style>
  * { margin: 0; box-sizing: border-box }
  body { width: 1200px; height: 630px; overflow: hidden; position: relative; color: #f3f0e8; background: #0c1927; font-family: Sora }
  .glow { position: absolute; right: -60px; top: 40px; width: 620px; height: 560px; background: radial-gradient(closest-side, rgb(255 107 94 / .15), transparent) }
  .lattice { position: absolute; inset: 0; opacity: .1; background: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='48' height='48' fill='none' stroke='%2398a2b6'%3E%3Cpath d='M0 24h8v-8h8V8h8V0M48 24h-8v8h-8v8h-8v8'/%3E%3Cpath d='M24 0v8h8v8h8v8h8M24 48v-8h-8v-8H8v-8H0' opacity='.45'/%3E%3C/svg%3E"); mask: linear-gradient(to right, transparent 38%, #000 80%) }
  .copy { position: absolute; left: 72px; top: 62px; width: 730px }
  .eyebrow { display: flex; align-items: center; gap: 16px; font: 500 19px "IBM Plex Mono"; letter-spacing: .14em; text-transform: uppercase; color: #c9ad7d }
  .eyebrow::before { content: ""; width: 36px; height: 2px; background: #ff6b5e }
  h1 { margin-top: 24px; font: 700 67px/1.04 Syne; letter-spacing: -.03em }
  h1 em { font-style: normal; color: #ff6b5e }
  .lead { margin-top: 24px; font-size: 24px; line-height: 1.45; color: #a3adbd }
  .logo { position: absolute; left: 72px; bottom: 54px }
  .logo svg { display: block; height: 46px; width: auto }
  .map { position: absolute; right: 66px; top: 38px }
  .lead-line { position: absolute; width: 2px; background: linear-gradient(to bottom, #ff6b5e, rgb(255 107 94 / .45)) }
  .rule { position: absolute; inset: auto 0 0; height: 6px; background: linear-gradient(to right, #ff6b5e, #b3261e 45%, transparent) }
  .tag { position: absolute; padding: 9px 14px; border-radius: 10px; border: 1px solid rgb(255 107 94 / .55); background: #2a1a24; font: 500 18px "IBM Plex Mono"; color: #ff8a7f; white-space: nowrap }
</style></head><body>
<div class="lattice"></div><div class="glow"></div>
<div class="map" style="width:${MAP_WIDTH * SCALE}px;height:${MAP_HEIGHT * SCALE}px">
  <svg viewBox="0 0 ${MAP_WIDTH} ${MAP_HEIGHT}" width="100%" height="100%" style="overflow:visible">${dots}</svg>
  <div class="lead-line" style="left:${cx * SCALE - 1}px;top:${cy * SCALE}px;height:${TAG_TOP - cy * SCALE}px"></div>
  <div class="tag" style="right:-30px;top:${TAG_TOP}px">${label}</div>
</div>
<div class="copy">
  <div class="eyebrow">RAG · evaluado a mano · 100 % local</div>
  <h1>Preguntas de estudiantes, respondidas con la <em>norma exacta</em></h1>
  <p class="lead">Ley Universitaria, SUNEDU y un reglamento<br>de grados, citados artículo por artículo.</p>
</div>
<div class="logo">${logo}</div>
<div class="rule"></div>
<script>
  // the brand file has generous margins: crop to the drawing so the logo aligns with the text
  const svg = document.querySelector(".logo svg"), box = svg.getBBox();
  svg.setAttribute("viewBox", [box.x, box.y, box.width, box.height].join(" "));
  svg.removeAttribute("width"); svg.removeAttribute("height");
</script>
</body></html>`;
shoot(share, 1200, 630, join(process.cwd(), APP, "opengraph-image.png"));

// ── Icons ────────────────────────────────────────────────────────────────────

const icon = read("brand/teran-icono-oscuro.svg");
const iconPage = (svg, size) =>
  `<!doctype html><style>*{margin:0}svg{display:block;width:${size}px;height:${size}px}</style>${svg}`;

// iOS rounds the corners itself: square background, no transparent corners
shoot(iconPage(icon.replace(/ rx="\d+"/, ""), 180), 180, 180, join(process.cwd(), APP, "apple-icon.png"));

// .ico with PNG entries: header, one 16-byte directory entry per size, then the images
const sizes = [16, 32, 48];
const images = sizes.map((s) => shoot(iconPage(icon, s), s, s, join(tmp, `${s}.png`)));
const header = Buffer.alloc(6 + 16 * sizes.length);
header.writeUInt16LE(1, 2);
header.writeUInt16LE(sizes.length, 4);
let offset = header.length;
sizes.forEach((s, i) => {
  const at = 6 + 16 * i;
  header.writeUInt8(s, at);
  header.writeUInt8(s, at + 1);
  header.writeUInt16LE(1, at + 4);
  header.writeUInt16LE(32, at + 6);
  header.writeUInt32LE(images[i].length, at + 8);
  header.writeUInt32LE(offset, at + 12);
  offset += images[i].length;
});
writeFileSync(join(APP, "favicon.ico"), Buffer.concat([header, ...images]));
console.log(`question #${QUESTION_ID}: ${lit.size} dots lit, label "${label}"`);
