from eval.check_questions import check_row, copied_runs, row_sources

LEY = "ley-30220_actualizada_2026-07-02.pdf"
SOURCE = "Artículo 43. La maestría tiene una duración mínima de dos (2) semestres académicos."


def chunk(text, article="Artículo 43"):
    return {"file": LEY, "article": article, "kind": "article", "in_force": True, "note": "",
            "chunk_id": "x-0001", "text": text}


def test_three_words_are_fine_and_four_are_a_copy():
    assert copied_runs("¿Cuál es la duración mínima de mi posgrado?", SOURCE) == []
    assert copied_runs("¿Tiene una duración mínima?", SOURCE) == ["tiene una duracion minima"]


def test_ignores_case_accents_and_punctuation_and_reports_the_longest_run():
    assert copied_runs("¿LA MAESTRIA, tiene una duracion fija?", SOURCE) == ["la maestria tiene una duracion"]


def test_numeral_in_parentheses_does_not_hide_a_copy():
    assert copied_runs("¿Son de dos semestres académicos?", SOURCE) == ["de dos semestres academicos"]


def test_matches_whole_words_only():
    assert copied_runs("¿una duración mínima de do?", SOURCE) == ["una duracion minima de"]
    assert copied_runs("¿duración mínima de do?", SOURCE) == []


def test_empty_question_has_no_copies():
    assert copied_runs("", SOURCE) == []


def test_row_sources_includes_the_alternatives():
    assert row_sources({"expected_sources": "Ley 30220 art. 43 / Ley 30220 art. 45; RNGT art. 4"}) == \
        ["Ley 30220 art. 43", "Ley 30220 art. 45", "RNGT art. 4"]
    assert row_sources({"expected_sources": ""}) == []


def test_check_row_skips_the_heading_path_and_reports_missing_sources():
    chunks = [chunk("Ley 30220 > CAPÍTULO V ORGANIZACIÓN ACADÉMICA > Artículo 43\n" + SOURCE)]
    row = {"question": "¿Qué dice el capítulo V organización académica?",
           "expected_sources": "Ley 30220 art. 43; Ley 30220 art. 999"}
    assert check_row(row, chunks) == ([], ["Ley 30220 art. 999"])
    row["question"] = "¿La maestría tiene una qué?"
    assert check_row(row, chunks)[0] == [("Ley 30220 art. 43", "la maestria tiene una")]
