"""Answer a question with the local LLM, using only the retrieved chunks.

Each chunk reaches the LLM with a ready-made CITA (built here from its metadata, never by the LLM), its
ÁMBITO (law/SUNEDU vs UTP only), its VIGENCIA and its NOTA. After generation the code rewrites citations
that the LLM altered into the exact CITA, appends "Nota (…): …" for every cited chunk with a note, and
appends the disclaimer, so these parts never depend on the LLM.
"""

from dataclasses import dataclass, field
import json
import re
import time
import urllib.error
import urllib.request

from config import (ANSWER_RULES, ANSWER_RULES_PROMPT, EXTRA_CAP, LLM_MODEL, LLM_NUM_CTX, MAX_PER_DOC, LLM_SEED,
                    LLM_TEMPERATURE, LLM_THINK, LLM_TIMEOUT_S, NAMES_GUARD, OLLAMA_URL, PROMPT_TEMPLATE,
                    QUERY_REWRITE, REWRITE_PROMPT, REWRITE_VARIANTS, TOP_K)
from ingest.sources import ALL_DOCS
from rag import search as search_mod
from rag.names_guard import missing_names

NOT_COVERED = "Los documentos no cubren esta pregunta."
PARTIAL_MARK = "Los documentos no cubren:"
DISCLAIMER = "Información referencial basada en normas públicas; verifica el texto oficial vigente."
LABELS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"   # one per chunk: top-k + MAX_EXTRA_CHUNKS must fit

_SPECS = {s.file: s for s in ALL_DOCS}
_SCOPE = {
    "general": "general (ley / SUNEDU: aplica a todas las universidades)",
    "utp": "solo UTP (reglamento interno: aplica solo a la UTP)",
}
_DISP_GROUP = [  # heading words → short form, most specific first
    ("transitoria", "Disp. Compl. Transitoria"), ("modificatoria", "Disp. Compl. Modificatoria"),
    ("derogatoria", "Disp. Compl. Derogatoria"), ("final", "Disp. Compl. Final"),
]


# ---------------------------------------------------------------- citations

def _disposition(label: str) -> str:
    """'Disposiciones Complementarias Finales – Décima Primera' → 'Décima Primera Disp. Compl. Final'."""
    group, _, ordinal = label.partition(" – ")
    g = group.lower()
    short = next((s for key, s in _DISP_GROUP if key in g), "Disp.")
    if "complementari" not in g:   # UTP: "Disposiciones Finales"
        short = short.replace("Compl. ", "")
    return f"{ordinal} {short}"


def citation(meta: dict) -> str:
    """Citation string for a chunk, from its metadata."""
    spec = _SPECS[meta["file"]]
    label, kind = meta["article"], meta["kind"]

    if m := re.match(r"RNGT art\. (\S+) \((amended|incorporated) by RCD 0003-2026", label):
        verb = "modificado" if m.group(2) == "amended" else "incorporado"
        return f"(RNGT art. {m.group(1)}, {verb} por RCD 0003-2026)"
    if m := re.match(r"RNGT (\S+) Disposición Complementaria Final \(incorporated", label):
        return f"(RNGT {m.group(1)} Disp. Compl. Final, incorporada por RCD 0003-2026)"
    if m := re.match(r"RCD 0003-2026 art\. (\S+)$", label):
        return f"(RCD 0003-2026, art. {m.group(1)})"

    if kind == "article":
        ref = "art. " + label.removeprefix("Artículo ")
    elif kind == "disposition":
        ref = _disposition(label)
    elif kind == "preamble":
        ref = label.lower() if spec.doc_id != "rcd0003" else "considerandos"
    else:  # section intro
        ref = label.title()
    version = f" — {spec.cite_version}" if spec.cite_version else ""
    return f"({spec.cite_name}, {ref}{version})"


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[—–-]", "-", s)).strip()


def _citation_core(meta: dict) -> str:
    """Citation without parentheses and without the version suffix: 'Ley 30220, art. 45'."""
    return citation(meta)[1:-1].split(" — ")[0]


def cited_chunks(answer_text: str, chunks: list[dict]) -> list[dict]:
    """Chunks whose citation core appears in the answer. Tolerates citations grouped in one parenthesis
    "(A; B)", a changed or invented version suffix and dash/spacing variants; "art. 1" does not match
    "art. 13" and "art. 17" does not match "art. 17-A"."""
    text = _norm(answer_text)
    return [c for c in chunks if re.search(re.escape(_norm(_citation_core(c))) + r"(?![\w-])", text)]


def _matching_chunk(part: str, chunks: list[dict]) -> dict | None:
    """The context chunk a citation written by the LLM refers to, despite a changed suffix or variation.

    Matches when the written part starts with the chunk's citation core ("Ley 30220, art. 45 — otra cosa"), or
    is a shortened core that ends at a word boundary ("RNGT art. 11" for "RNGT art. 11, modificado por …").
    Ambiguous shortenings ("Ley 30220") match nothing."""
    p = _norm(part)
    # after the core only a suffix may follow (" - versión …", ", modificado …"): "art. 17 y 18" is left as is
    full = [c for c in chunks if re.match(re.escape(_norm(_citation_core(c))) + r"(?:\s*[-,].*)?$", p)]
    if full:
        return max(full, key=lambda c: len(_citation_core(c)))
    short = [c for c in chunks if re.match(re.escape(p) + r"(?![\w-])", _norm(_citation_core(c)))]
    names_provision = re.search(r"\bart\. ?\S|\bDisp\.", p)       # "Ley 30220" alone names no article
    return short[0] if names_provision and len({_citation_core(c) for c in short}) == 1 else None


def normalize_citations(answer_text: str, chunks: list[dict]) -> str:
    """Rewrite every citation that refers to a context chunk as that chunk's exact CITA. Grouped citations
    "(A; B)" keep their grouping; parentheses that cite nothing in the context are left untouched."""
    def fix(m: re.Match) -> str:
        parts = [s.strip() for s in m.group(1).split(";")]
        hits = [_matching_chunk(s, chunks) for s in parts]
        if not any(hits):
            return m.group(0)
        return "(" + "; ".join(citation(c)[1:-1] if c else s for s, c in zip(parts, hits)) + ")"
    return re.sub(r"\(([^()]+)\)", fix, answer_text)


def _note_ref(meta: dict) -> str:
    """'RNGT art. 11' · 'Reglamento RENATI, art. 17' · 'Ley 30220, art. 45'."""
    core = _citation_core(meta)
    return core.split(",")[0] if core.startswith("RNGT ") else core


def note_lines(cited: list[dict]) -> list[str]:
    """'Nota (RNGT art. 11): …' for each cited chunk that has a note, in citation order, without repeats."""
    lines = []
    for c in cited:
        line = f"Nota ({_note_ref(c)}): {c['note']}"
        if c["note"] and line not in lines:
            lines.append(line)
    return lines


def finalize(raw: str, chunks: list[dict]) -> tuple[str, list[dict]]:
    """Exact citations, then the notes of the cited chunks, then the disclaimer. Returns (text, cited chunks)."""
    text = normalize_citations(raw, chunks)
    cited = cited_chunks(text, chunks)
    notes = note_lines(cited)
    if notes:
        text = text.rstrip() + "\n\n" + "\n".join(notes)
    return with_disclaimer(text), cited


# ---------------------------------------------------------------- context and coverage

def vigencia(meta: dict) -> str:
    if meta["in_force"]:
        return "vigente"
    if not _SPECS[meta["file"]].in_force:
        return "NO VIGENTE: documento reemplazado por una versión posterior"
    return f"DEROGADO: {meta['note']}" if meta["note"] else "DEROGADO"


def build_context(chunks: list[dict]) -> str:
    blocks = []
    for label, c in zip(LABELS, chunks):
        head = [f"[{label}] CITA: {citation(c)}",
                f"ÁMBITO: {_SCOPE[_SPECS[c['file']].scope]}",
                f"VIGENCIA: {vigencia(c)}"]
        if c["note"] and c["in_force"]:
            head.append(f"NOTA: {c['note']}")
        blocks.append("\n".join(head) + f'\nTEXTO:\n"""\n{c["text"]}\n"""')
    return "\n\n".join(blocks)


def parse_rules(value: str) -> tuple[int, ...]:
    """"12,13" → (12, 13); "" or "0" → () (off)."""
    return tuple(int(x) for x in value.replace(" ", "").split(",") if x and x != "0")


def extra_rules(numbers) -> str:
    """The rules of ANSWER_RULES_PROMPT with these numbers, in file order, each with its own number."""
    blocks = re.split(r"(?m)^(?=\d+\. )", ANSWER_RULES_PROMPT.read_text(encoding="utf-8"))
    by_number = {int(b.split(".", 1)[0]): b.rstrip() for b in blocks if b.strip()}
    unknown = set(numbers) - set(by_number)
    if unknown:
        raise ValueError(f"unknown answer rules {sorted(unknown)}; {ANSWER_RULES_PROMPT.name} has {sorted(by_number)}")
    return "\n".join(b for n, b in by_number.items() if n in set(numbers))


def build_prompt(question: str, chunks: list[dict], rules=ANSWER_RULES, template_path=PROMPT_TEMPLATE) -> str:
    """rules: numbers of extra rules (see extra_rules), inserted after the base rules; empty = the base prompt."""
    template = template_path.read_text(encoding="utf-8")
    if rules:
        head, sep, tail = template.partition("\n\n# CONTEXTO")
        template = head + "\n" + extra_rules(rules) + sep + tail
    return template.replace("{contexto}", build_context(chunks)).replace("{pregunta}", question.strip())


def coverage(answer_text: str) -> str:
    """none: nothing relevant (fixed phrase at the start) · partial: answers a part and says what is missing ·
    full: otherwise."""
    text = answer_text.strip()
    if text.startswith(NOT_COVERED):
        return "none"
    if re.search(r"(?m)^\W*" + re.escape(PARTIAL_MARK), text):
        return "partial"
    return "full"


def with_disclaimer(answer_text: str) -> str:
    text = answer_text.rstrip()
    if text.endswith(DISCLAIMER):
        text = text[: -len(DISCLAIMER)].rstrip()
    return f"{text}\n\n{DISCLAIMER}"


# ---------------------------------------------------------------- LLM

class LLMError(RuntimeError):
    pass


def call_llm(prompt: str) -> tuple[str, int]:
    body = json.dumps({
        "model": LLM_MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": LLM_THINK,
        "options": {"temperature": LLM_TEMPERATURE, "seed": LLM_SEED, "num_ctx": LLM_NUM_CTX},
    }).encode("utf-8")
    request = urllib.request.Request(OLLAMA_URL + "/api/chat", data=body,
                                     headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=LLM_TIMEOUT_S) as r:
            data = json.loads(r.read())
    except urllib.error.URLError as e:
        raise LLMError(f"Ollama at {OLLAMA_URL} with {LLM_MODEL!r} failed: {e}. Is `ollama serve` running?") from e
    tokens = data.get("prompt_eval_count", 0)
    if tokens >= LLM_NUM_CTX:
        raise LLMError(f"prompt reached num_ctx ({tokens} >= {LLM_NUM_CTX}): context was truncated")
    return data["message"]["content"].strip(), tokens


# ---------------------------------------------------------------- query rewriting (multi-query)

def parse_variants(raw: str, question: str, n: int = REWRITE_VARIANTS) -> list[str]:
    """One variant per line; bullets and numbering the LLM may add anyway are stripped; empty lines, repeats and
    a copy of the question are dropped; at most n."""
    out = []
    for line in raw.splitlines():
        v = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line).strip()
        if v and v.lower() != question.strip().lower() and v.lower() not in (x.lower() for x in out):
            out.append(v)
    return out[:n]


def rewrite(question: str) -> list[str]:
    """Variants of the question in regulatory vocabulary, written by the LLM (prompts/rewrite_es.txt)."""
    prompt = REWRITE_PROMPT.read_text(encoding="utf-8").replace("{pregunta}", question.strip())
    raw, _ = call_llm(prompt)
    return parse_variants(raw, question)


def warmup(rerank: bool = True) -> None:
    """Load embedder, reranker, index and the LLM outside any timer."""
    search_mod.warmup(rerank)
    call_llm("Responde solo: ok")


# ---------------------------------------------------------------- pipeline

@dataclass
class Answer:
    question: str
    text: str                 # exact citations + notes of cited chunks + disclaimer
    raw: str                  # the LLM output as generated, before finalize() (for the eval: model vs code)
    coverage: str             # none | partial | full
    retrieved: list[dict]     # chunks given to the LLM, with "label", "citation", "cited"
    t_search: float
    t_generate: float
    prompt_tokens: int
    variants: list[str] = field(default_factory=list)   # rewritten queries (multi-query), empty when off
    t_rewrite: float = 0.0
    guarded: bool = False     # names guard: the answer was replaced by NOT_COVERED (raw keeps the LLM text)


def answer(question: str, rerank: bool = True, k: int = TOP_K, max_per_doc: int | None = MAX_PER_DOC,
           rewrite_query: bool = QUERY_REWRITE, rules=ANSWER_RULES, template_path=PROMPT_TEMPLATE,
           extra_cap: int | None = EXTRA_CAP, names_guard: bool = NAMES_GUARD) -> Answer:
    t0 = time.perf_counter()
    variants = rewrite(question) if rewrite_query else []
    t_rewrite = time.perf_counter() - t0

    t0 = time.perf_counter()
    chunks = search_mod.search(question, k=k, rerank=rerank, max_per_doc=max_per_doc, variants=variants,
                               extra_cap=extra_cap)
    t_search = time.perf_counter() - t0

    t0 = time.perf_counter()
    raw, tokens = call_llm(build_prompt(question, chunks, rules, template_path))
    t_generate = time.perf_counter() - t0

    guarded = names_guard and missing_names(question, raw, chunks)
    shown = NOT_COVERED if guarded else raw
    text, cited = finalize(shown, chunks)
    cited_ids = {c["chunk_id"] for c in cited}
    for label, c in zip(LABELS, chunks):
        c.update(label=label, citation=citation(c), cited=c["chunk_id"] in cited_ids)
    return Answer(question, text, raw, coverage(shown), chunks, t_search, t_generate, tokens, variants, t_rewrite,
                  guarded)
