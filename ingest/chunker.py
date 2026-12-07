"""Split the clean lines of each document into article-level chunks → data/processed/chunks.jsonl.

One article (or disposition) = one chunk. An article longer than MAX_TOKENS is split by numeral/paragraph,
never inside a paragraph, and "(*) ... modificado por" notes never open a chunk: they stay with their article.
Run: python -m ingest.chunker
"""

from dataclasses import dataclass, field
from functools import lru_cache
import json
import os
import re

from config import CHUNKS_PATH, EMBEDDING_MODEL, MAX_TOKENS
from ingest.load_pdf import Line, load
from ingest.sources import ALL_DOCS, DocSpec

os.environ.setdefault("HF_HUB_DISABLE_XET", "1")   # xet downloads hung in the previous project

# ---------------------------------------------------------------- patterns

HEADING_RX = re.compile(r"^(TÍTULO|CAPÍTULO|SUBCAPÍTULO)\b|^DISPOSICI(?:ONES|ÓNES|ÓN)\b(?! GENERALES)")
HEADING_LEVEL = {"TÍTULO": 1, "CAPÍTULO": 2, "SUBCAPÍTULO": 3}

_ORD = r"(?:primer[ao]?|segund[ao]|tercer[ao]?|cuart[ao]|quint[ao]|sext[ao]|s[eé]p?tim[ao]|octav[ao]|noven[ao])"
# "Primera. Título" · "CUARTA. - (*)" · "DÉCIMO QUINTA.-" · "Sexta. – El" · "ÚNICA.– (*)" (not "Cuarta Disposición ...")
DISPOSITION_RX = re.compile(
    rf"^[“\"]?((?:d[eé]cim[ao]|vig[eé]sim[ao])(?:\s+{_ORD})?|{_ORD}|únic[ao])\s*\.\s*[-–]?(?:\s|$)", re.IGNORECASE
)
DEROGATED_RX = re.compile(r"\(\*+\)\s*(?:Artículo|Disposición)\s+(derogad[oa]\s+por\s+.+?\d{4})\.", re.DOTALL)
CHAPTER_REMOVED_RX = re.compile(
    r"Capítulo eliminado al haberse derogado sus dos únicos artículos (\d+)° y (\d+)° por (.+?\d{4})\.", re.DOTALL
)
# a paragraph starts at a numeral, a literal, a note or after a sentence end
# "[nota N]" opens a footnote line (see ingest.load_pdf._line_text). A numeral opens a paragraph only when a
# capital follows ("8.2 Las…"): "8.1, 8.2 y 8.3 del…", "98.2 los…" or "4.5 de los…" are references inside a
# sentence. "“" is handled in _quote_opens_block.
BLOCK_START_RX = re.compile(
    r"^(Nota del capítulo:|\[nota \d+\]|\d+(?:\.\d+)+\.?\s+(?![a-zñ])|[a-zñ]\)|[ivx]+\)|\(\*+\)|•|-\s)"
)
NOTE_START_RX = re.compile(r"^\(\*+\)")
# words a sentence cannot end with: a line ending in one continues on the next line
_OPEN_WORDS = frozenset("el la los las lo del de al a en con por para y o u un una sus su que".split())


def _quote_opens_block(prev: str, line: str) -> bool:
    """A line opening with “ starts a paragraph (the Ley quotes amended numerals: “45.1 …, “Artículo 12 …) unless it
    continues an unfinished sentence with a quoted term: 'el rótulo ⏎ “Observado” en…', 'de acuerdo con las ⏎
    “Directrices…', 'Anexo N° 04 - ⏎ “Manual…”'."""
    if not line.startswith("“"):
        return False
    unfinished = re.search(r"[a-záéíóúñü,\-]$", prev) is not None
    last_word = prev.split()[-1].lower() if prev.split() else ""
    return not (unfinished and ("”" in line or last_word in _OPEN_WORDS))


# ---------------------------------------------------------------- units

@dataclass
class Unit:
    kind: str                       # preamble | intro | article | disposition
    label: str                      # metadata "article"
    section: str
    lines: list[Line] = field(default_factory=list)
    in_force: bool = True
    note: str = ""


def _is_heading_continuation(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    return (bool(letters) and text == text.upper()
            and not HEADING_RX.match(text) and not DISPOSITION_RX.match(text))


def _section_path(levels: dict[int, str]) -> str:
    return " > ".join(levels[k] for k in sorted(levels) if levels[k])


def _disposition_label(group: str, ordinal: str) -> str:
    return f"{group.title()} – {ordinal.strip().title()}"


def parse_units(spec: DocSpec, lines: list[Line]) -> list[Unit]:
    units: list[Unit] = []
    levels: dict[int, str] = {}
    pending_level: int | None = None   # last heading, still collecting its uppercase continuation lines
    in_dispositions = False
    current: Unit | None = None
    # RCD 0003-2026: its own articles 1-4 wrap the RNGT articles they amend/incorporate
    rcd_next, rcd_parent = 1, 0

    def close():
        nonlocal current
        if current and current.lines:
            units.append(current)
        current = None

    for ln in lines:
        text = ln.text
        if pending_level is not None and _is_heading_continuation(text):
            levels[pending_level] += " " + text
            continue
        pending_level = None

        heading = HEADING_RX.match(text)
        if heading:
            close()
            word = heading.group(1)
            # RENATI's "TÍTULO PRELIMINAR" is a sibling of its chapters, not their parent
            level = 2 if text.startswith("TÍTULO PRELIMINAR") else HEADING_LEVEL.get(word, 1)
            in_dispositions = word is None   # DISPOSICIONES ... resets to the top level
            levels = {k: v for k, v in levels.items() if k < level}
            levels[level] = text
            pending_level = level
            continue

        art = None if in_dispositions else next((m for rx in spec.article_rx if (m := rx.match(text))), None)
        disp = DISPOSITION_RX.match(text) if (in_dispositions or rcd_parent) else None
        section = _section_path(levels)

        if art and spec.doc_id == "rcd0003":
            close()
            num = art.group(1)
            if num == str(rcd_next):            # the resolution's own article
                rcd_parent, rcd_next = rcd_next, rcd_next + 1
                current = Unit("article", f"RCD 0003-2026 art. {num}", section, [ln])
            else:                               # an RNGT article quoted inside RCD art. 1 or 2
                verb = "amended" if rcd_parent == 1 else "incorporated"
                key = f"RNGT art. {num}"
                current = Unit("article", f"{key} ({verb} by RCD 0003-2026 art. {rcd_parent})", section, [ln],
                               note=spec.article_notes.get(key, ""))
        elif art:
            close()
            current = Unit("article", f"Artículo {art.group(1)}", section, [ln])
        elif disp and spec.doc_id == "rcd0003":
            close()
            current = Unit("disposition",
                           f"RNGT {disp.group(1).title()} Disposición Complementaria Final "
                           f"(incorporated by RCD 0003-2026 art. {rcd_parent})", section, [ln])
        elif disp:
            close()
            current = Unit("disposition", _disposition_label(levels.get(1, "Disposición"), disp.group(1)),
                           section, [ln])
        else:
            if current is None:
                kind, label = ("preamble", spec.preamble_label) if not levels else ("intro", section)
                current = Unit(kind, label, section)
            current.lines.append(ln)
    close()

    if spec.doc_id == "renati":
        units = _expand_removed_chapter(units)
    units = _attach_heading_notes(units)
    for u in units:
        _mark_derogated(u)
    return units


def _attach_heading_notes(units: list[Unit]) -> list[Unit]:
    """A section intro made only of "(*)" notes (e.g. "Denominación modificada por ...") is a note on the
    chapter heading: it goes at the end of the next unit of that chapter (labelled), never loose. Not after the
    header line: article headers can wrap over two lines."""
    out: list[Unit] = []
    carry: list[Line] = []
    for u in units:
        if u.kind == "intro" and all(NOTE_START_RX.match(p.text) for p in paragraphs(u.lines)):
            carry += [Line(u.lines[0].page, "Nota del capítulo:")] + u.lines
            continue
        if carry:
            u.lines = u.lines + carry
            carry = []
        out.append(u)
    return out


def _mark_derogated(unit: Unit) -> None:
    """A unit whose text is only its header + a "(*) Artículo/Disposición derogado/a por ..." note."""
    joined = " ".join(ln.text for ln in unit.lines)
    m = DEROGATED_RX.search(joined)
    if m and m.start() <= 220 and unit.kind in ("article", "disposition"):
        unit.in_force = False
        unit.note = re.sub(r"\s+", " ", m.group(1))


def _expand_removed_chapter(units: list[Unit]) -> list[Unit]:
    """RENATI chapter VI only keeps a note saying its two articles were derogated: one short unit per article."""
    out = []
    for u in units:
        joined = " ".join(ln.text for ln in u.lines)
        m = CHAPTER_REMOVED_RX.search(joined)
        if not m:
            out.append(u)
            continue
        page = u.lines[0].page
        note = "derogado por " + re.sub(r"\s+", " ", m.group(3)) + " (Capítulo VI eliminado)"
        for num in (m.group(1), m.group(2)):
            out.append(Unit("article", f"Artículo {num}", u.section,
                            [Line(page, f"Artículo {num}° (derogado)")] + u.lines,
                            in_force=False, note=note))
    return out


# ---------------------------------------------------------------- text and tokens

@dataclass
class Paragraph:
    text: str
    page: int
    page_end: int


def word_vocabulary(lines: list[Line]) -> frozenset[str]:
    """Lower-cased words of a document, excluding those written right before a hyphen."""
    return frozenset(w.lower() for ln in lines for w in re.findall(r"\b(\w+)\b(?!-)", ln.text))


def join_wrapped(prev: str, nxt: str, vocab: frozenset[str] | None = None) -> str:
    """Join a wrapped line to the previous one.

    - hyphen + line break + lowercase, and the fragment before the hyphen is never a standalone word in the
      document → a word split by hyphenation: "autode-" + "terminativa" → "autodeterminativa".
      Without a vocabulary every such fragment is treated as split.
    - any other line-final hyphen is kept, without a space: "009-" + "2015" → "009-2015", "OAI-" + "PMH",
      compounds such as "económico-" + "financiera" → "económico-financiera". "42-A" / "17-A" never wrap here.
    - otherwise a space.
    """
    m = re.search(r"(\w+)-$", prev)
    if not m:
        return prev + " " + nxt
    if nxt[:1].islower() and (vocab is None or m.group(1).lower() not in vocab):
        return prev[:-1] + nxt
    return prev + nxt


def paragraphs(lines: list[Line], vocab: frozenset[str] | None = None) -> list[Paragraph]:
    paras: list[Paragraph] = []
    for ln in lines:
        prev = paras[-1] if paras else None
        new_block = (
            prev is None
            or BLOCK_START_RX.match(ln.text)
            or _quote_opens_block(prev.text, ln.text)
            or (prev.text[-1:] in ".:;" and (ln.text[:1].isupper() or ln.text[:1].isdigit()))
        )
        if new_block:
            paras.append(Paragraph(ln.text, ln.page, ln.page))
        else:
            prev.text = join_wrapped(prev.text, ln.text, vocab)
            prev.page_end = ln.page
    return paras


@lru_cache(maxsize=1)
def _tokenizer():
    from transformers import AutoTokenizer
    return AutoTokenizer.from_pretrained(EMBEDDING_MODEL)


def count_tokens(text: str) -> int:
    return len(_tokenizer()(text, add_special_tokens=False)["input_ids"])


def split_paragraphs(paras: list[Paragraph], budget: int) -> list[list[Paragraph]]:
    """Greedy packing of whole paragraphs; a note paragraph always stays with the one before it."""
    groups: list[list[Paragraph]] = [[]]
    size = 0
    for p in paras:
        n = count_tokens(p.text)
        if groups[-1] and size + n > budget and not NOTE_START_RX.match(p.text):
            groups.append([])
            size = 0
        groups[-1].append(p)
        size += n
    return groups


# ---------------------------------------------------------------- chunks

def _route(spec: DocSpec, unit: Unit) -> str:
    parts = [spec.short]
    if unit.section and unit.kind != "intro":
        parts.append(unit.section)
    parts.append(unit.label)
    route = " > ".join(parts)
    return route + (" [DEROGADO]" if not unit.in_force else "")


def chunk_document(spec: DocSpec) -> list[dict]:
    chunks = []
    lines = load(spec)
    vocab = word_vocabulary(lines)
    for unit in parse_units(spec, lines):
        route = _route(spec, unit)
        paras = paragraphs(unit.lines, vocab)
        body = "\n".join(p.text for p in paras)
        groups = [paras]
        if count_tokens(route + "\n" + body) > MAX_TOKENS:
            groups = split_paragraphs(paras, MAX_TOKENS - count_tokens(route) - 8)
        for i, group in enumerate(groups, 1):
            part = f"{i}/{len(groups)}" if len(groups) > 1 else ""
            text = route + (f" (parte {part})" if part else "") + "\n" + "\n".join(p.text for p in group)
            chunks.append({
                "chunk_id": f"{spec.doc_id}-{len(chunks) + 1:04d}",
                "file": spec.file,
                "document": spec.document,
                "issuer": spec.issuer,
                "article": unit.label,
                "version_date": spec.version_date,
                "in_force": spec.in_force and unit.in_force,
                "page": group[0].page,
                "page_end": group[-1].page_end,
                "section": unit.section,
                "kind": unit.kind,
                "part": part,
                "note": unit.note,
                "n_tokens": count_tokens(text),
                "text": text,
            })
    return chunks


def main() -> None:
    CHUNKS_PATH.parent.mkdir(parents=True, exist_ok=True)
    total = 0
    with CHUNKS_PATH.open("w", encoding="utf-8") as fh:
        for spec in ALL_DOCS:
            if not spec.available:
                print(f"SKIP {spec.file}: not available (see docs/sources.md)")
                continue
            chunks = chunk_document(spec)
            for c in chunks:
                fh.write(json.dumps(c, ensure_ascii=False) + "\n")
            sizes = [c["n_tokens"] for c in chunks]
            print(f"{spec.file}: {len(chunks)} chunks · tokens min {min(sizes)} / avg {sum(sizes) // len(sizes)} "
                  f"/ max {max(sizes)} · not in force {sum(not c['in_force'] for c in chunks)}")
            total += len(chunks)
    print(f"TOTAL {total} chunks → {CHUNKS_PATH}")


if __name__ == "__main__":
    main()
