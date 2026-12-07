import pytest

from rag.answer import (DISCLAIMER, NOT_COVERED, build_context, citation, cited_chunks, coverage,
                        with_disclaimer)

LEY = "ley-30220_actualizada_2026-07-02.pdf"
RENATI = "sunedu_renati_texto-integrado_2023.pdf"
RCD = "sunedu_rcd-0003-2026.pdf"
UTP = "utp_ggtt_v13_2026.pdf"


def chunk(file, article, kind="article", in_force=True, note="", chunk_id="x-0001", text="..."):
    return {"file": file, "article": article, "kind": kind, "in_force": in_force, "note": note,
            "chunk_id": chunk_id, "text": text}


@pytest.mark.parametrize("meta, expected", [
    (chunk(LEY, "Artículo 45"), "(Ley 30220, art. 45 — versión 02/07/2026)"),
    (chunk(LEY, "Artículo 96-A"), "(Ley 30220, art. 96-A — versión 02/07/2026)"),
    (chunk(LEY, "Disposiciones Complementarias Finales – Primera", "disposition"),
     "(Ley 30220, Primera Disp. Compl. Final — versión 02/07/2026)"),
    (chunk(LEY, "Disposiciones Complementarias Transitorias – Décima Cuarta", "disposition"),
     "(Ley 30220, Décima Cuarta Disp. Compl. Transitoria — versión 02/07/2026)"),
    (chunk(RENATI, "Artículo 9"), "(Reglamento RENATI, art. 9 — texto integrado 03/2023)"),
    (chunk(RENATI, "Artículo III"), "(Reglamento RENATI, art. III — texto integrado 03/2023)"),
    (chunk(RENATI, "Disposición Complementaria Modificatoria – Única", "disposition"),
     "(Reglamento RENATI, Única Disp. Compl. Modificatoria — texto integrado 03/2023)"),
    (chunk(RCD, "RNGT art. 11 (amended by RCD 0003-2026 art. 1)"), "(RNGT art. 11, modificado por RCD 0003-2026)"),
    (chunk(RCD, "RNGT art. 17-A (incorporated by RCD 0003-2026 art. 2)"),
     "(RNGT art. 17-A, incorporado por RCD 0003-2026)"),
    (chunk(RCD, "RNGT Cuarta Disposición Complementaria Final (incorporated by RCD 0003-2026 art. 2)",
           "disposition"), "(RNGT Cuarta Disp. Compl. Final, incorporada por RCD 0003-2026)"),
    (chunk(RCD, "RCD 0003-2026 art. 3"), "(RCD 0003-2026, art. 3)"),
    (chunk(RCD, "Considerandos", "preamble"), "(RCD 0003-2026, considerandos)"),
    (chunk(UTP, "Artículo 26"), "(Reglamento GyT UTP v13, art. 26)"),
    (chunk(UTP, "Disposiciones Finales – Primera", "disposition"), "(Reglamento GyT UTP v13, Primera Disp. Final)"),
])
def test_citation_formats(meta, expected):
    assert citation(meta) == expected


# --- coverage: nothing relevant vs partially covered ------------------------------------------------

def test_coverage_none_only_with_the_fixed_phrase_at_the_start():
    assert coverage(NOT_COVERED) == "none"


def test_coverage_partial_answers_a_part_and_names_what_is_missing():
    text = ("Para el grado de doctor se requiere contar con el grado de maestro "
            "(Reglamento GyT UTP v13, art. 26).\n"
            "Los documentos no cubren: el costo del trámite.")
    assert coverage(text) == "partial"


def test_coverage_full_answer():
    assert coverage("Se requiere el grado de maestro (Reglamento GyT UTP v13, art. 26).") == "full"


def test_partial_is_not_confused_with_none_and_vice_versa():
    assert coverage("Los documentos no cubren: el costo.") == "partial"     # colon form = partial
    assert coverage("Texto (Ley 30220, art. 45 — versión 02/07/2026). " + NOT_COVERED) == "full"  # not at start


# --- context, sources, disclaimer ----------------------------------------------------------------

def test_context_marks_derogated_chunks_and_scope():
    ctx = build_context([
        chunk(RENATI, "Artículo 17", in_force=False,
              note="derogado por el Artículo 6 de la RCD N° 174-2019-SUNEDU/CD, publicada el 27 de diciembre de 2019"),
        chunk(UTP, "Artículo 26"),
    ])
    assert "VIGENCIA: DEROGADO: derogado por el Artículo 6 de la RCD N° 174-2019-SUNEDU/CD" in ctx
    assert "ÁMBITO: general" in ctx and "ÁMBITO: solo UTP" in ctx


def test_context_includes_note_of_in_force_chunk():
    note = "Amendment took effect within max 60 business days counted from 2026-01-17"
    ctx = build_context([chunk(RCD, "RNGT art. 11 (amended by RCD 0003-2026 art. 1)", note=note)])
    assert f"NOTA: {note}" in ctx and "VIGENCIA: vigente" in ctx


def test_cited_chunks_by_exact_citation_with_dash_variants():
    a = chunk(LEY, "Artículo 45", chunk_id="ley-1")
    b = chunk(UTP, "Artículo 26", chunk_id="utp-1")
    text = "Requiere bachiller (Ley 30220, art. 45 - versión 02/07/2026)."   # hyphen instead of em dash
    assert [c["chunk_id"] for c in cited_chunks(text, [a, b])] == ["ley-1"]


def test_cited_chunks_grouped_citations_and_changed_suffix():
    a = chunk(RENATI, "Artículo 17", chunk_id="r17")
    b = chunk(RENATI, "Artículo 18", chunk_id="r18")
    c = chunk(UTP, "Artículo 13", chunk_id="u13")
    text = ("(Reglamento RENATI, art. 17 — texto integrado 03/2023; Reglamento RENATI, art. 18 — texto "
            "integrado 03/2023). Otra (Reglamento GyT UTP v13, art. 13 — versión vigente).")
    assert [x["chunk_id"] for x in cited_chunks(text, [a, b, c])] == ["r17", "r18", "u13"]


def test_cited_chunks_does_not_confuse_article_numbers():
    art1 = chunk(UTP, "Artículo 1", chunk_id="u1")
    rngt17 = chunk(RCD, "RNGT art. 17 (amended by RCD 0003-2026 art. 1)", chunk_id="n17")
    text = "(Reglamento GyT UTP v13, art. 13) y (RNGT art. 17-A, incorporado por RCD 0003-2026)"
    assert cited_chunks(text, [art1, rngt17]) == []


def test_disclaimer_is_appended_once():
    once = with_disclaimer("Respuesta.")
    assert once.endswith(DISCLAIMER) and once.count(DISCLAIMER) == 1
    assert with_disclaimer(once).count(DISCLAIMER) == 1
