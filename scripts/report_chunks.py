"""Ingestion report over data/processed/chunks.jsonl.

Counts per document, 2 sample chunks per document, anomalies (very short, very long, no article),
article coverage (missing / duplicated numbers), cleaning junk that survived and layout leaks (heading text in
an article body, text repeated in a section path).
Run: python -m scripts.report_chunks
"""

from collections import Counter, defaultdict
import json
import re

from config import CHUNKS_PATH, MAX_TOKENS, MIN_TOKENS
from ingest.sources import ALL_DOCS

# Junk the cleaners must have removed: every per-document drop pattern, applied to every line of every chunk,
# plus generic page furniture.
GENERIC_JUNK = [re.compile(p) for p in (
    r"NORMAS LEGALES ACTUALIZADAS",
    r"^Ley Universitaria$",
    r"^Inicio$",
    r"MARZO 2023",
    r"Página \d+ de \d+",
    r"busquedas\.elperuano\.pe",
    r"Buscador El Peruano",
    r"\d{1,2}/\d{1,2}/\d{2}, \d{1,2}:\d{2} [ap]\.",
    r"Código: REC",
    r"Prohibida la reproducción",
    r"^- \d+ -$",
    r"^\d{1,3}$",              # bare page number
    r"^\S$",                   # stray single character (vertical margin text)
    r"\.{6,}",                 # table-of-contents leaders
    r"[ﬁﬂﬀ]",                  # ligatures not normalized
)]

EXPECTED = {   # article numbers each document should contain (from its table of contents)
    # 1-133 plus the articles incorporated by later laws (42-A, 65-A, 96-A, 96-B, 96-C)
    "ley-30220_actualizada_2026-07-02.pdf": [str(n) for n in range(1, 134)] + ["42-A", "65-A", "96-A", "96-B", "96-C"],
    "sunedu_renati_texto-integrado_2023.pdf": ["I", "II", "III", "IV", "V", "VI", "VII"]
                                              + [str(n) for n in range(1, 24)],
    "utp_ggtt_v13_2026.pdf": [str(n) for n in range(1, 70)],
    "sunedu_rcd-0003-2026.pdf": ["1", "2", "3", "4", "4", "5", "8", "9", "11", "12", "15", "16", "17", "17-A", "28"],
}


# Layout leaks: pieces of a centred CAPÍTULO/TÍTULO heading read as body text or read twice into the section path
# (e.g. "DIGITAL RENATI (*)" inside RENATI art. 20 and "... RENATI (*) EN EL RECOLECTOR" before the fix).
_UPPER_TOKEN = r"(?:[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ/\-]*|\(\*\))(?![a-záéíóúñü])"
_UPPER_RUN = re.compile(rf"(?<![\wÁÉÍÓÚÑÜáéíóúñü]){_UPPER_TOKEN}(?:\s+{_UPPER_TOKEN})+")


def heading_titles(chunks: list[dict]) -> dict[str, list[str]]:
    """Each document's heading titles: every level of every section path."""
    titles: dict[str, set[str]] = defaultdict(set)
    for c in chunks:
        titles[c["file"]].update(level.strip() for level in c["section"].split(" > ") if level.strip())
    return {f: sorted(t) for f, t in titles.items()}


def heading_leaks(chunk: dict, titles: list[str]) -> list[str]:
    """Runs of >= 2 UPPERCASE words in the chunk body that also appear, word for word, in one of its document's
    headings and hold at least one word of 4+ letters. Only articles and dispositions: a preamble may legitimately
    carry the document's own uppercase title."""
    leaks = []
    if chunk["kind"] not in ("article", "disposition"):
        return leaks
    for line in chunk["text"].splitlines()[1:]:          # line 0 is the route we wrote
        for m in _UPPER_RUN.finditer(line):
            run = m.group(0)
            if not any(len(w) >= 4 and w.isalpha() for w in run.split()):
                continue
            pattern = re.compile(r"(?<!\S)" + r"\s+".join(map(re.escape, run.split())) + r"(?!\S)")
            if any(pattern.search(t) for t in titles):
                leaks.append(run)
    return leaks


def repeated_in_section(section: str, n: int = 3) -> list[str]:
    """Word n-grams that occur twice inside one level of the section path (a heading line read twice)."""
    repeats = []
    for level in section.split(" > "):
        words = level.split()
        grams = Counter(tuple(words[i:i + n]) for i in range(len(words) - n + 1))
        repeats += [" ".join(g) for g, k in grams.items() if k > 1]
    return repeats


def _article_number(label: str) -> str | None:
    m = re.match(r"^(?:Artículo|RCD 0003-2026 art\.|RNGT art\.) (\S+)", label)
    return m.group(1) if m else None


def _meta(c: dict) -> str:
    keys = ("chunk_id", "article", "page", "page_end", "in_force", "version_date", "part", "kind", "n_tokens", "note")
    return " · ".join(f"{k}={c[k]}" for k in keys if c[k] not in ("", None))


def main() -> None:
    chunks = [json.loads(line) for line in CHUNKS_PATH.open(encoding="utf-8")]
    by_file: dict[str, list[dict]] = defaultdict(list)
    for c in chunks:
        by_file[c["file"]].append(c)

    print("# 1. Chunks per document")
    for spec in ALL_DOCS:
        cs = by_file.get(spec.file, [])
        kinds = Counter(c["kind"] for c in cs)
        print(f"- {spec.file}: {len(cs)} chunks {dict(kinds)} · not in force {sum(not c['in_force'] for c in cs)}"
              + ("" if spec.available else " · PENDING (not ingested)"))
    print(f"- TOTAL: {len(chunks)}")

    print("\n# 2. Samples (first 300 chars)")
    for file, cs in by_file.items():
        articles = [c for c in cs if c["kind"] in ("article", "disposition")]
        for c in (articles[len(articles) // 3], articles[2 * len(articles) // 3]):
            print(f"\n## {file}\n[{_meta(c)}]\n{c['text'][:300]}")

    print("\n# 3. Anomalies")
    short = [c for c in chunks if c["n_tokens"] < MIN_TOKENS]
    long_ = [c for c in chunks if c["n_tokens"] > MAX_TOKENS]
    no_article = [c for c in chunks if c["kind"] in ("preamble", "intro")]
    for title, group in (("very short (<%d tokens)" % MIN_TOKENS, short),
                         ("very long (>%d tokens)" % MAX_TOKENS, long_),
                         ("no article detected (preamble / section intro)", no_article)):
        print(f"\n## {title}: {len(group)}")
        for c in group:
            print(f"- {c['chunk_id']} p{c['page']} {c['n_tokens']} tok · {c['article'][:70]} · "
                  f"{c['text'].splitlines()[-1][:90]!r}")

    print("\n## article coverage")
    for file, expected in EXPECTED.items():
        found = Counter(n for c in by_file.get(file, []) if (n := _article_number(c["article"])) and not
                        (c["part"] and not c["part"].startswith("1/")))
        exp = Counter(expected)
        missing = sorted((exp - found).elements(), key=str)
        extra = sorted((found - exp).elements(), key=str)
        print(f"- {file}: expected {sum(exp.values())} · found {sum(found.values())} · "
              f"missing {missing or '—'} · duplicated/unexpected {extra or '—'}")

    print("\n## not in force")
    for c in chunks:
        if not c["in_force"]:
            print(f"- {c['chunk_id']} {c['article']} · note: {c['note']}")

    print("\n## notes (in force)")
    for c in chunks:
        if c["in_force"] and c["note"]:
            print(f"- {c['chunk_id']} {c['article']} · note: {c['note']}")

    print("\n# 4. Cleaning junk that survived")
    drop = [rx for spec in ALL_DOCS for rx in spec.drop] + GENERIC_JUNK
    hits = 0
    for c in chunks:
        for line in c["text"].splitlines()[1:]:          # line 0 is the route we wrote
            for rx in drop:
                if rx.search(line):
                    hits += 1
                    print(f"- {c['chunk_id']} /{rx.pattern}/ → {line[:100]!r}")
    print(f"total hits: {hits}")

    print("\n# 5. Layout leaks (heading text in the body, repeated text in the section path)")
    titles = heading_titles(chunks)
    leaks = 0
    for c in chunks:
        for run in heading_leaks(c, titles.get(c["file"], [])):
            leaks += 1
            print(f"- {c['chunk_id']} heading text in body → {run!r}")
    for section in sorted({c["section"] for c in chunks}):
        if reps := repeated_in_section(section):
            ids = [c["chunk_id"] for c in chunks if c["section"] == section]
            leaks += len(ids)
            print(f"- {ids[0]}..{ids[-1]} ({len(ids)} chunks) section repeats {reps} → {section[-90:]!r}")
    print(f"total leaks: {leaks}")


if __name__ == "__main__":
    main()
