import json

from config import CONTEXT_PROMPT
from ingest import enrich as enrich_mod
from ingest.enrich import clean, context_prompt, enrich, enriched_text, load_contexts

CHUNK = {"chunk_id": "renati-0008", "file": "sunedu_renati_texto-integrado_2023.pdf",
         "text": "RENATI > Artículo 8\nArtículo 8. Texto del artículo."}


def test_prompt_has_only_document_metadata_and_chunk():
    p = context_prompt(CHUNK, CONTEXT_PROMPT.read_text(encoding="utf-8"))
    assert "Reglamento RENATI (texto integrado)" in p and "SUNEDU" in p and CHUNK["text"] in p
    assert not any(k in p for k in ("{documento}", "{nombre_corto}", "{emisor}", "{fragmento}"))


def test_context_prompt_reads_nothing_from_eval():
    source = open(enrich_mod.__file__, encoding="utf-8").read()
    prompt = CONTEXT_PROMPT.read_text(encoding="utf-8")
    assert not any(k in source for k in ("from eval", "import eval", "questions", "EVAL_PATH"))
    assert "pregunta" not in prompt.lower()


def test_enriched_text_puts_context_first():
    assert enriched_text("RENATI, art. 8: trata X.", "texto") == "RENATI, art. 8: trata X.\n\ntexto"
    assert enriched_text("", "texto") == "texto"


def test_clean_joins_lines_and_drops_quotes():
    assert clean('"RENATI, art. 8: uno.\n Dos."\n') == "RENATI, art. 8: uno. Dos."


def test_cache_resumes_and_regenerates_only_changed_chunks(tmp_path):
    path = tmp_path / "contexts.jsonl"
    calls = []
    llm = lambda prompt: calls.append(prompt) or f"ctx {len(calls)}"
    other = dict(CHUNK, chunk_id="renati-0009", text="otro")
    enrich([CHUNK, other], path, llm)
    assert len(calls) == 2
    enrich([CHUNK, other], path, llm)
    assert len(calls) == 2                       # all cached
    enrich([CHUNK, dict(other, text="cambiado")], path, llm)
    assert len(calls) == 3                       # only the changed chunk
    rows = load_contexts(path)
    assert rows["renati-0008"]["context"] == "ctx 1" and rows["renati-0009"]["context"] == "ctx 3"
    assert len(path.read_text(encoding="utf-8").splitlines()) == 3
    assert json.loads(path.read_text(encoding="utf-8").splitlines()[0])["chunk_id"] == "renati-0008"


def test_is_cut():
    from ingest.enrich import is_cut
    assert is_cut("Ley 30220, art. 98: trata del grado de Bach")
    assert not is_cut("Ley 30220, art. 98: trata del grado.") and not is_cut("… (RNGT).")


def test_redo_regenerates_a_cached_chunk(tmp_path):
    path = tmp_path / "contexts.jsonl"
    calls = []
    llm = lambda prompt: calls.append(prompt) or f"ctx {len(calls)}"
    enrich([CHUNK], path, llm)
    enrich([CHUNK], path, llm, redo={"renati-0008"})
    assert len(calls) == 2 and load_contexts(path)["renati-0008"]["context"] == "ctx 2"
