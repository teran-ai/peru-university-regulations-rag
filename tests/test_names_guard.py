import pytest

from rag import answer as answer_mod
from rag.names_guard import asks_for_names, missing_names, names_in_answer

DENIED = "¿Qué universidades tienen la licencia denegada?"
DESCRIPTION = ("Las universidades públicas con licencia institucional denegada son aquellas que no implementan el Plan "
               "de Emergencia aprobado por el Ministerio de Educación (Ley 30220, Décimo Segunda Disp. Compl. Final).")
LAW = [{"text": "El Ministerio de Educación conforma una Comisión Reorganizadora. La Universidad Nacional Mayor de San "
                "Marcos y la Universidad Nacional de Trujillo. La Escuela Nacional de Administración Pública (ENAP) "
                "otorga grados. La Escuela de Posgrado y las Escuelas Profesionales."}]


@pytest.mark.parametrize("question", [
    DENIED, "¿Cuáles son las escuelas que dan ese grado?", "¿Cuál es la universidad más antigua?",
    "¿Me dan la lista de las universidades que hacen ese trámite?", "¿Cómo se llaman los institutos que sirven?",
    "¿Qué institución lo hace?"])
def test_questions_that_ask_for_names(question):
    assert asks_for_names(question)


@pytest.mark.parametrize("question", [
    "¿Qué documentos acompañan la solicitud de una universidad?", "¿Qué tipos de acceso puede tener una tesis?",
    "¿Qué pasa si una universidad detecta plagio?", "¿Qué requisitos pide la universidad?",
    "¿Qué universidades revalidan mi título?, ¿y cuánto cuesta?"])
def test_other_questions_and_questions_with_several_parts_are_left_alone(question):
    assert not asks_for_names(question)


def test_a_description_without_names_is_not_an_answer():
    assert missing_names(DENIED, DESCRIPTION.replace("el Ministerio de Educación", "el Estado"), LAW)


def test_a_body_that_is_mentioned_but_is_not_what_was_asked_does_not_count():
    assert missing_names(DENIED, DESCRIPTION, LAW)   # case #17


@pytest.mark.parametrize("answer", [
    "Es San Marcos.", "La Universidad Nacional de Trujillo.", "La ENAP (Ley 30220, Tercera Disp. Compl. Final)."])
def test_an_answer_with_a_name_of_the_context_is_kept(answer):
    assert not missing_names(DENIED, answer, LAW)


def test_a_name_that_is_only_in_the_question_does_not_count():
    question = "Voy a postular a San Marcos. ¿Qué escuelas tiene?"
    assert names_in_answer(question, "San Marcos tiene escuelas.", LAW) == []


def test_generic_names_and_names_out_of_the_context_do_not_count():
    assert missing_names(DENIED, "La Escuela de Posgrado y la Universidad Nacional de Marte.", LAW)


def test_an_answer_that_already_says_not_covered_is_kept():
    assert not missing_names(DENIED, "Los documentos no cubren: los nombres de las universidades.", LAW)


def test_a_state_body_counts_only_when_the_question_asks_for_an_institution():
    law = [{"text": "La Oficina Nacional de Procesos Electorales (ONPE) participa en las elecciones."}]
    assert not missing_names("¿Qué institución cuida la votación?", "La ONPE.", law)
    assert missing_names("¿Qué universidades cuidan la votación?", "La ONPE.", law)


def test_two_names_joined_by_y_are_two_names():
    both = "La Universidad Nacional Mayor de San Marcos y la Universidad Nacional de Trujillo"
    assert len(names_in_answer(DENIED, "San Marcos y Trujillo", [{"text": both}])) == 2


def test_the_guard_is_off_by_default_and_replaces_the_answer_when_on(monkeypatch):
    chunk = {"chunk_id": "ley30220-0174", "file": "ley-30220_actualizada_2026-07-02.pdf", "kind": "disposition",
             "article": "Disposiciones Complementarias Finales – Décimo Segunda", "in_force": True, "note": "",
             "text": LAW[0]["text"]}
    monkeypatch.setattr(answer_mod.search_mod, "search", lambda *a, **k: [dict(chunk)])
    monkeypatch.setattr(answer_mod, "call_llm", lambda prompt: (DESCRIPTION, 9))
    # off by default since the blind run (docs/log.md, 2026-12-11)
    off, on = answer_mod.answer(DENIED), answer_mod.answer(DENIED, names_guard=True)
    assert (off.guarded, off.coverage, off.raw) == (False, "full", DESCRIPTION)
    assert (on.guarded, on.coverage, on.raw) == (True, "none", DESCRIPTION)
    assert on.text.startswith(answer_mod.NOT_COVERED) and not any(c["cited"] for c in on.retrieved)
