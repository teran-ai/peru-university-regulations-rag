import re

import pytest

from rag import answer as answer_mod
from rag.answer import (DISCLAIMER, NOT_COVERED, build_context, citation, cited_chunks, coverage, finalize,
                        normalize_citations, with_disclaimer)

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
    note = "La modificación entró en vigencia a más tardar a los 60 días hábiles contados desde el 17/01/2026"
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


# --- citation normalization ----------------------------------------------------------------------

UTP13 = chunk(UTP, "Artículo 13", chunk_id="u13")
UTP22 = chunk(UTP, "Artículo 22", chunk_id="u22")
LEY45 = chunk(LEY, "Artículo 45", chunk_id="l45")
RNGT11 = chunk(RCD, "RNGT art. 11 (amended by RCD 0003-2026 art. 1)", chunk_id="n11",
               note="La modificación entró en vigencia a más tardar a los 60 días hábiles contados desde el "
                    "17/01/2026 (RCD 0003-2026, art. 3), aprox. mediados de abril de 2026; ya está vigente.")


def test_invented_suffix_is_replaced_by_the_exact_citation():
    text = "Puede revisar la tesis (Reglamento GyT UTP v13, art. 13 — versión vigente; Reglamento GyT UTP v13, art. 22 — versión vigente)."
    assert normalize_citations(text, [UTP13, UTP22]) == \
        "Puede revisar la tesis (Reglamento GyT UTP v13, art. 13; Reglamento GyT UTP v13, art. 22)."


def test_missing_or_altered_version_and_dash_are_fixed():
    assert normalize_citations("Requiere bachiller (Ley 30220, art. 45 - version 2026).", [LEY45]) == \
        "Requiere bachiller (Ley 30220, art. 45 — versión 02/07/2026)."
    assert normalize_citations("Plazo de 30 días (RNGT art. 11).", [RNGT11]) == \
        "Plazo de 30 días (RNGT art. 11, modificado por RCD 0003-2026)."


def test_parentheses_that_are_not_context_citations_are_untouched():
    text = "Dentro de treinta (30) días hábiles (Ley 30220, art. 99) según la Ley 30220."
    assert normalize_citations(text, [LEY45]) == text           # art. 99 is not in the context
    assert normalize_citations("Según (Ley 30220).", [LEY45]) == "Según (Ley 30220)."   # ambiguous: no article


def test_normalization_does_not_turn_one_article_into_another():
    text = "(Reglamento GyT UTP v13, art. 1)"
    assert normalize_citations(text, [UTP13]) == text


def test_normalization_never_drops_a_second_article():
    r17 = chunk(RENATI, "Artículo 17", chunk_id="r17")
    r18 = chunk(RENATI, "Artículo 18", chunk_id="r18")
    for text in ("(Reglamento RENATI, art. 17 y 18 — texto integrado 03/2023)", "(Reglamento RENATI, arts. 17 y 18)"):
        assert normalize_citations(text, [r17, r18]) == text


# --- notes of cited chunks -----------------------------------------------------------------------

def test_note_of_a_cited_chunk_goes_after_the_answer_and_before_the_disclaimer():
    text, cited = finalize("Plazo de 30 días hábiles (RNGT art. 11, modificado por RCD 0003-2026).", [RNGT11, LEY45])
    body, notes, disclaimer = text.split("\n\n")
    assert notes == f"Nota (RNGT art. 11): {RNGT11['note']}"
    assert disclaimer == DISCLAIMER
    assert [c["chunk_id"] for c in cited] == ["n11"]


def test_no_note_when_the_chunk_with_note_is_not_cited():
    text, _ = finalize("Requiere bachiller (Ley 30220, art. 45 — versión 02/07/2026).", [RNGT11, LEY45])
    assert "Nota (" not in text


def test_notes_are_not_repeated_and_follow_citation_order():
    derog = "derogado por el Artículo 6 de la RCD N° 174-2019-SUNEDU/CD, publicada el 27 de diciembre de 2019"
    r17 = chunk(RENATI, "Artículo 17", in_force=False, note=derog, chunk_id="r17")
    r18 = chunk(RENATI, "Artículo 18", in_force=False, note=derog, chunk_id="r18")
    text, _ = finalize("Derogado (Reglamento RENATI, art. 17 — texto integrado 03/2023; "
                       "Reglamento RENATI, art. 17 — texto integrado 03/2023; "
                       "Reglamento RENATI, art. 18 — texto integrado 03/2023).", [r17, r18])
    assert text.count("Nota (Reglamento RENATI, art. 17)") == 1
    assert text.index("Nota (Reglamento RENATI, art. 17)") < text.index("Nota (Reglamento RENATI, art. 18)")


def test_disclaimer_is_appended_once():
    once = with_disclaimer("Respuesta.")
    assert once.endswith(DISCLAIMER) and once.count(DISCLAIMER) == 1
    assert with_disclaimer(once).count(DISCLAIMER) == 1


def test_answer_keeps_the_raw_llm_text_apart_from_what_the_code_adds(monkeypatch):
    raw = "Debe pedirla en 30 días hábiles (RNGT art. 11)."
    monkeypatch.setattr(answer_mod.search_mod, "search", lambda q, k, rerank, max_per_doc, variants, extra_cap: [dict(RNGT11)])
    monkeypatch.setattr(answer_mod, "call_llm", lambda prompt: (raw, 100))
    a = answer_mod.answer("¿Plazo de inscripción?")
    assert a.raw == raw
    assert DISCLAIMER not in a.raw and "Nota (" not in a.raw
    assert a.text.startswith("Debe pedirla en 30 días hábiles (RNGT art. 11, modificado por RCD 0003-2026).")
    assert "Nota (RNGT art. 11):" in a.text and a.text.endswith(DISCLAIMER)


# ---------------------------------------------------------------- multi-query: variants from the LLM

def test_parse_variants_strips_numbering_and_bullets_and_keeps_at_most_n():
    raw = "1. Procedimiento de anulación\n- Efectos en el registro\n\n• Plazos para informar\n2) Una cuarta"
    assert answer_mod.parse_variants(raw, "¿Qué pasa?", n=3) == \
        ["Procedimiento de anulación", "Efectos en el registro", "Plazos para informar"]


def test_parse_variants_drops_repeats_and_a_copy_of_the_question():
    raw = "¿Qué pasa si hay plagio?\nNulidad del grado\nnulidad del grado\nCancelación de la inscripción"
    assert answer_mod.parse_variants(raw, "¿Qué pasa si hay plagio?") == \
        ["Nulidad del grado", "Cancelación de la inscripción"]


def test_answer_with_rewrite_searches_the_question_and_its_variants(monkeypatch):
    seen = {}

    def fake_search(q, k, rerank, max_per_doc, variants, extra_cap):
        seen.update(q=q, variants=variants)
        return [dict(RNGT11)]
    replies = iter([("Variante uno\nVariante dos\nVariante tres", 50), ("Plazo (RNGT art. 11).", 100)])
    monkeypatch.setattr(answer_mod.search_mod, "search", fake_search)
    monkeypatch.setattr(answer_mod, "call_llm", lambda prompt: next(replies))
    a = answer_mod.answer("¿Plazo?", rewrite_query=True)
    assert seen == {"q": "¿Plazo?", "variants": ["Variante uno", "Variante dos", "Variante tres"]}
    assert a.variants == seen["variants"] and a.t_rewrite >= 0


def test_answer_without_rewrite_does_not_call_the_llm_for_variants(monkeypatch):
    calls = []
    monkeypatch.setattr(answer_mod.search_mod, "search", lambda q, k, rerank, max_per_doc, variants, extra_cap: [dict(RNGT11)])
    monkeypatch.setattr(answer_mod, "call_llm", lambda prompt: calls.append(prompt) or ("Plazo (RNGT art. 11).", 9))
    a = answer_mod.answer("¿Plazo?", rewrite_query=False)
    assert len(calls) == 1 and a.variants == []


# ---------------------------------------------------------------- extra answer rules (experiment)

def test_without_rules_the_prompt_is_the_base_template():
    from config import PROMPT_TEMPLATE
    base = PROMPT_TEMPLATE.read_text(encoding="utf-8").replace("{contexto}", build_context([dict(RNGT11)]))
    assert answer_mod.build_prompt("¿Plazo?", [dict(RNGT11)], rules=()) == base.replace("{pregunta}", "¿Plazo?")


def test_rules_go_after_the_base_rules_and_before_the_context_once():
    p = answer_mod.build_prompt("¿Plazo?", [dict(RNGT11)], rules=(12, 13))
    assert p.count("\n12. ") == 1 and p.count("\n13. ") == 1
    assert p.index("\n11. ") < p.index("\n12. ") < p.index("\n13. ") < p.index("# CONTEXTO")
    assert "descargos al final.\n12. " in p and "para abreviar.\n\n# CONTEXTO" in p


def test_each_rule_can_be_turned_on_alone():
    only13 = answer_mod.build_prompt("¿Plazo?", [dict(RNGT11)], rules=(13,))
    only12 = answer_mod.build_prompt("¿Plazo?", [dict(RNGT11)], rules=(12,))
    assert "\n13. " in only13 and "\n12. " not in only13
    assert "\n12. " in only12 and "\n13. " not in only12 and "aplica la regla 4." in only12


def test_unknown_rule_number_fails():
    with pytest.raises(ValueError, match="unknown answer rules"):
        answer_mod.extra_rules((14,))


@pytest.mark.parametrize("value, expected", [("12,13", (12, 13)), ("13", (13,)), (" 12 , 13 ", (12, 13)),
                                             ("", ()), ("0", ())])
def test_parse_rules(value, expected):
    assert answer_mod.parse_rules(value) == expected


def test_answer_passes_the_rules_to_the_prompt(monkeypatch):
    prompts = []
    monkeypatch.setattr(answer_mod.search_mod, "search", lambda q, k, rerank, max_per_doc, variants, extra_cap: [dict(RNGT11)])
    monkeypatch.setattr(answer_mod, "call_llm", lambda prompt: prompts.append(prompt) or ("Plazo (RNGT art. 11).", 9))
    answer_mod.answer("¿Plazo?", rules=(13,))
    answer_mod.answer("¿Plazo?")
    assert "\n13. " in prompts[0] and "\n13. " not in prompts[1]


# ---------------------------------------------------------------- neutral prompt (noise floor)

def test_neutral_prompt_rewords_only_rules_1_5_9_and_11():
    from config import NEUTRAL_PROMPT_TEMPLATE, PROMPT_TEMPLATE

    def blocks(path):
        return re.split(r"(?m)^(?=\d+\. |# )", path.read_text(encoding="utf-8"))
    base, neutral = blocks(PROMPT_TEMPLATE), blocks(NEUTRAL_PROMPT_TEMPLATE)
    assert len(base) == len(neutral)
    assert [b.split(".")[0] for b, n in zip(base, neutral) if b != n] == ["1", "5", "9", "11"]


def test_the_neutral_prompt_is_used_only_when_asked():
    from config import NEUTRAL_PROMPT_TEMPLATE
    chunks = [dict(RNGT11)]
    neutral = answer_mod.build_prompt("¿Plazo?", chunks, template_path=NEUTRAL_PROMPT_TEMPLATE)
    assert "Toda afirmación debe apoyarse" in neutral
    assert "Toda afirmación debe apoyarse" not in answer_mod.build_prompt("¿Plazo?", chunks)
