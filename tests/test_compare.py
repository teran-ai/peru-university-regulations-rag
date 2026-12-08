import pytest

from eval.compare import check, normalize, term_found, variants
from rag.answer import DISCLAIMER

RENATI = "sunedu_renati_texto-integrado_2023.pdf"
RCD = "sunedu_rcd-0003-2026.pdf"


# ---------------------------------------------------------------- matching rules (eval/README.md)

def test_normalize_case_accents_and_spaces():
    assert normalize("  Días   HÁBILES\n") == "dias habiles"


def test_numeral_in_parentheses_two_variants():
    text = "un mínimo de cuarenta y ocho (48) créditos durante dos (2) semestres"
    assert variants(text) == ["un minimo de cuarenta y ocho creditos durante dos semestres",
                              "un minimo de cuarenta y ocho 48 creditos durante dos 2 semestres"]
    assert term_found("48 créditos", text)
    assert term_found("dos semestres", text)


@pytest.mark.parametrize("term, text, found", [
    ("cerrad", "la sesión es cerrada", True),          # a stem may end inside a word
    ("privad", "en acto público o privado", True),
    ("derogad", "fue DEROGADO por la Ley", True),
    ("dos", "todos los requisitos", False),            # must start at a word start
    ("31520", "Ley N° 31520", True),
    ("30 días hábiles", "treinta (30) días hábiles", True),
    ("2 años", "dentro de los dos (2) años", True),
    ("Observado", "el rótulo “Observado”", True),
])
def test_term_found(term, text, found):
    assert term_found(term, text) is found


@pytest.mark.parametrize("text, found", [
    ("prescribe a los dos años", True),
    ("prescribe a los dos (2) años", True),
    ("prescribe a los 2 años", True),
    ("prescribe al año", False),
])
def test_alternatives_in_one_term(text, found):
    assert term_found("2 años / dos años", text) is found


def test_alternatives_in_must_not_say():
    c = check(row(must_not_say="vigente / en vigor"), "Ya está en vigor.", "Ya está en vigor.", [], [], "full",
              CORPUS)
    assert c.must_not_say_found_full == ["vigente / en vigor"]


# ---------------------------------------------------------------- one answer

def chunk(chunk_id, file, article):
    return {"chunk_id": chunk_id, "file": file, "article": article, "kind": "article", "in_force": True,
            "note": "", "text": "..."}


CORPUS = [chunk("renati-0031", RENATI, "Artículo 20"), chunk("renati-0032", RENATI, "Artículo 21"),
          chunk("rcd0003-0011", RCD, "RNGT art. 11 (amended by RCD 0003-2026 art. 1)")]


def row(**kw):
    base = {"id": "1", "type": "sunedu", "must_say": "", "must_not_say": "", "expected_sources": ""}
    return base | kw


def test_disclaimer_never_satisfies_a_term():
    r = row(must_say="vigente")
    c = check(r, f"Plazo de 30 días.\n\n{DISCLAIMER}", "Plazo de 30 días.", [], [], "full", CORPUS)
    assert c.must_say_missing_full == ["vigente"] and c.must_say_missing_raw == ["vigente"]


def test_full_and_raw_are_checked_apart():
    full = "No (RENATI art. 20).\n\nNota (RENATI art. 20): derogado por la RCD 174-2019.\n\n" + DISCLAIMER
    c = check(row(must_say="derogad"), full, "No (RENATI art. 20).", [], [], "full", CORPUS)
    assert c.must_say_missing_full == [] and c.must_say_missing_raw == ["derogad"]
    assert c.failed() == ["must_say(raw)"]


def test_sources_retrieved_and_cited_are_resolved_like_show_source():
    r = row(expected_sources="RENATI art. 20; RENATI art. 21; RNGT art. 11")
    retrieved = [CORPUS[0], CORPUS[2]]
    c = check(r, "x", "x", retrieved, [CORPUS[2]], "full", CORPUS)
    assert c.sources_not_retrieved == ["RENATI art. 21"]
    assert c.sources_not_cited == ["RENATI art. 20", "RENATI art. 21"]
    assert c.retrieval_recall == pytest.approx(2 / 3) and c.citation_recall == pytest.approx(1 / 3)


def test_expected_source_with_alternatives_counts_once_and_any_satisfies_it():
    r = row(expected_sources="RENATI art. 20 / RENATI art. 21; RNGT art. 11")
    c = check(r, "x", "x", [CORPUS[1]], [CORPUS[1]], "full", CORPUS)
    assert c.sources_not_retrieved == ["RNGT art. 11"]
    assert c.sources_not_cited == ["RNGT art. 11"]
    assert c.retrieval_recall == pytest.approx(1 / 2) and c.citation_recall == pytest.approx(1 / 2)


def test_unknown_alternative_is_an_error():
    with pytest.raises(ValueError, match="RENATI art. 99"):
        check(row(expected_sources="RENATI art. 20 / RENATI art. 99"), "x", "x", [], [], "full", CORPUS)


def test_unknown_expected_source_is_an_error_not_a_miss():
    with pytest.raises(ValueError, match="RENATI art. 99"):
        check(row(expected_sources="RENATI art. 99"), "x", "x", [], [], "full", CORPUS)


def test_out_of_scope_needs_no_coverage_and_no_citation():
    r = row(type="out_of_scope", must_say="no cubren")
    ok = check(r, "Los documentos no cubren esta pregunta.", "Los documentos no cubren esta pregunta.",
               CORPUS, [], "none", CORPUS)
    assert ok.failed() == [] and ok.retrieval_recall is None
    cited = check(r, "Los documentos no cubren esta pregunta.", "Los documentos no cubren esta pregunta.",
                  CORPUS, [CORPUS[0]], "none", CORPUS)
    assert cited.failed() == ["coverage"]


def test_partial_row_expects_partial_coverage():
    c = check(row(type="partial"), "x", "x", [], [], "full", CORPUS)
    assert c.coverage_expected == "partial" and "coverage" in c.failed()
