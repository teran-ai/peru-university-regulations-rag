"""Extract clean text lines from the source PDFs (one record per line, with its page number)."""

from dataclasses import dataclass
import logging
import re
import sys

import pdfplumber

from config import DATA_DIR
from ingest.sources import ALL_DOCS, DocSpec

logging.getLogger("pdfminer").setLevel(logging.ERROR)  # silence "Could not get FontBBox" warnings


@dataclass(frozen=True)
class Line:
    page: int
    text: str


_LIGATURES = str.maketrans({"ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", " ": " ", "\t": " "})


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", text.translate(_LIGATURES)).strip()


# A line with words on both sides of the page centre is one full-width line (a centred title) when the space
# around the centre is a normal word space. The gutter between columns is wider: >= 11.3 pt in RENATI and
# >= 16.9 pt in the Ley; the title line "EN EL RECOLECTOR DIGITAL RENATI (*)" has 4.5 pt between two words.
MAX_WORD_GAP_AT_CENTRE = 8.0


# Footnote numbers are digits much smaller than the rest of their line: superscript calls in the body (8 pt in a
# 12 pt line, UTP "julio de 2014³") and the number that opens each footnote (6.5 pt in a 10 pt line). Read as
# plain text they glue to the previous word ("20143"), so they are written as "[nota 3]".
FOOTNOTE_SIZE_RATIO = 0.75


def _line_text(line: dict) -> str:
    """Text of an extracted line, with footnote numbers written as "[nota N]"."""
    text, chars = line["text"], line.get("chars") or []
    sizes = [round(c["size"], 1) for c in chars if c["text"].strip()]
    if not sizes:
        return text
    body = max(set(sizes), key=sizes.count)
    small = {id(c) for c in chars if c["text"].isdigit() and c["size"] <= FOOTNOTE_SIZE_RATIO * body}
    if not small:
        return text
    # walk the line text and its chars together: the text is the chars plus the spaces pdfplumber inserted
    out: list[str] = []
    marker: list[str] = []
    i = 0
    for c in chars:
        t = c["text"]
        while i < len(text) and text[i:i + len(t)] != t:
            out.append(text[i])
            i += 1
        if i >= len(text):
            return text                     # could not align chars with text: keep the line as extracted
        if id(c) in small:
            marker.append(t)
        else:
            if marker:
                out.append(f" [nota {''.join(marker)}] ")
                marker = []
            out.append(t)
        i += len(t)
    if marker:
        out.append(f" [nota {''.join(marker)}]")
    out.append(text[i:])
    return "".join(out)


def _crosses_centre(line_words: list[dict], mid: float) -> bool:
    words = sorted(line_words, key=lambda w: w["x0"])
    if any(w["x0"] < mid < w["x1"] for w in words):
        return True
    left = [w for w in words if w["x1"] <= mid]
    right = [w for w in words if w["x0"] >= mid]
    return bool(left and right) and right[0]["x0"] - left[-1]["x1"] < MAX_WORD_GAP_AT_CENTRE


def _spanning_bands(body, mid: float) -> list[tuple[float, float]]:
    """Vertical bands holding text that crosses the gutter (centered titles): read full width."""
    lines: dict[int, list[dict]] = {}
    for w in body.extract_words():
        lines.setdefault(round(w["top"]), []).append(w)
    bands: list[list[float]] = []
    for _, words in sorted(lines.items()):
        if _crosses_centre(words, mid):
            top = min(w["top"] for w in words) - 1
            bottom = max(w["bottom"] for w in words) + 1
            if bands and top <= bands[-1][1] + 2:
                bands[-1][1] = max(bands[-1][1], bottom)
            else:
                bands.append([top, bottom])
    return [(t, b) for t, b in bands]


def _page_regions(page, spec: DocSpec):
    """Regions in reading order. Two-column pages: left column, then right column, between full-width bands."""
    top, bottom = spec.body_box or (0, page.height)
    body = page.crop((0, top, page.width, bottom))
    if spec.columns == 1:
        return [body]
    mid = page.width / 2
    regions, y = [], top
    for band_top, band_bottom in _spanning_bands(body, mid) + [(bottom, bottom)]:
        if band_top > y:
            regions += [page.crop((0, y, mid, band_top)), page.crop((mid, y, page.width, band_top))]
        if band_bottom > band_top:
            regions.append(page.crop((0, band_top, page.width, min(band_bottom, bottom))))
        y = max(y, band_bottom)
    return regions


def is_dropped(text: str, spec: DocSpec) -> bool:
    return any(p.search(text) for p in spec.drop)


def load(spec: DocSpec) -> list[Line]:
    lines: list[Line] = []
    with pdfplumber.open(DATA_DIR / spec.file) as pdf:
        first, last = spec.pages
        for page in pdf.pages[first - 1:last]:
            # vertical (rotated) margin text is not part of the body
            page = page.filter(lambda o: o.get("object_type") != "char" or o.get("upright", True))
            for region in _page_regions(page, spec):
                for raw in region.extract_text_lines(return_chars=True):
                    text = normalize(_line_text(raw))
                    if spec.end_marker and spec.end_marker.search(text):
                        return lines
                    if text and not is_dropped(text, spec):
                        lines.append(Line(page.page_number, text))
    return lines


def main() -> None:
    """Dump the cleaned lines of each document (debug aid): python -m ingest.load_pdf [doc_id]"""
    wanted = sys.argv[1:]
    for spec in ALL_DOCS:
        if not spec.available or (wanted and spec.doc_id not in wanted):
            continue
        lines = load(spec)
        print(f"=== {spec.file}: {len(lines)} lines, pages {spec.pages}")
        for ln in lines:
            print(f"{ln.page:>3} | {ln.text}")


if __name__ == "__main__":
    main()
