import json
from types import SimpleNamespace

import pytest

from scripts import export_demo as ex


def _rec(text="Respuesta (Ley 30220, art. 45 — versión 02/07/2026).", n=10):
    retrieved = [{"label": "ABCDEFGHIJ"[i], "chunk_id": f"ley30220-{i:04d}", "score": 0.9 - i / 100,
                  "citation": f"(Ley 30220, art. {i})", "cited": i == 0} for i in range(n)]
    checks = {"failed": [], "retrieval_recall": 1.0, "citation_recall": 1.0, "sources_not_retrieved": [],
              "must_say_missing_full": [], "coverage_ok": True}
    return {"text": text, "raw": "Respuesta", "coverage": "full", "retrieved": retrieved, "checks": checks,
            "t_search": 0.3, "t_generate": 3.1, "prompt_tokens": 4000}


LEY = "ley-30220_actualizada_2026-07-02.pdf"
ROW = {"id": "2", "question": "¿Qué se requiere?", "type": "ley", "expected_answer": "Bachiller y tesis",
       "expected_sources": "Ley 30220 art. 45; RENATI art. 8", "verified": "approved"}


def test_config_mismatches_is_empty_for_the_adopted_config_and_names_each_difference():
    assert ex.config_mismatches() == []
    other = SimpleNamespace(**(ex.ADOPTED | {"NAMES_GUARD": True, "ENRICH_V2": "embed"}))
    assert ex.config_mismatches(other) == ["NAMES_GUARD = True, expected False", "ENRICH_V2 = 'embed', expected 'off'"]


def test_grade_is_inherited_only_when_the_answer_is_identical():
    grades = {"2": {"verdict": "ok", "text": "A", "source": "run"}}
    assert ex.grade_for("2", "A", grades) == {"verdict": "ok", "status": "inherited", "source": "run"}
    assert ex.grade_for("2", "A ", grades) == {"verdict": None, "status": "to_grade", "source": "run"}
    assert ex.grade_for("3", "A", grades)["status"] == "to_grade"


def test_question_record_marks_the_chunks_after_the_top_k_as_extra_and_keeps_the_cited_ones():
    q = ex.question_record(ROW, _rec(), {})
    assert [x["rank"] for x in q["retrieved"]] == list(range(1, 11))
    assert [x["extra"] for x in q["retrieved"]] == [False] * 8 + [True] * 2
    assert q["citations"] == [{"citation": "(Ley 30220, art. 0)", "chunk_id": "ley30220-0000"}]
    assert q["expected_sources"] == ["Ley 30220 art. 45", "RENATI art. 8"]
    assert (q["id"], q["segment"]) == (2, "v1")


def _chunk(file, text):
    return {"chunk_id": "x-0001", "file": file, "document": "D", "article": "Artículo 1", "page": 3, "page_end": 3,
            "section": "", "kind": "article", "part": "", "note": "", "in_force": True, "text": text}


def test_chunk_entry_splits_the_heading_and_cuts_only_utp_text_to_an_excerpt():
    long = "palabra " * 100
    utp = ex.chunk_entry(_chunk("utp_ggtt_v13_2026.pdf", "UTP > Artículo 1\n" + long), {"utp_ggtt_v13_2026.pdf": "utp"})
    assert utp["heading"] == "UTP > Artículo 1" and utp["excerpt"]
    assert len(utp["text"]) <= ex.EXCERPT_CHARS + 2 and utp["text"].endswith(" …")
    law = ex.chunk_entry(_chunk(LEY, "Ley > Artículo 1\n" + long), {LEY: "general"})
    assert not law["excerpt"] and law["text"] == long


def test_official_grades_of_the_current_configuration_are_34_8_3():
    grades = ex.load_grades()
    rows = ex.load_questions()
    assert set(grades) == {r["id"] for r in rows}
    t = ex.tally([g["verdict"] for g in grades.values()])
    assert (t["ok"], t["partial"], t["fail"]) == (34, 8, 3)


def test_evaluation_splits_by_segment_and_counts_answers_to_grade():
    grades = {"2": {"verdict": "ok", "text": "x", "source": "r"}, "20": {"verdict": "fail", "text": "y", "source": "r"}}
    qs = [ex.question_record(ROW, _rec(text="x"), grades),
          ex.question_record(ROW | {"id": "20", "type": "utp"}, _rec(text="changed"), grades)]
    ev = ex.evaluation(qs, grades)
    assert ev["development"]["by_segment"]["v1"]["ok"] == 1
    assert ev["development"]["by_segment"]["v2-nuevas"]["fail"] == 1
    assert (ev["export"]["ok"], ev["export"]["to_grade"]) == (1, 1)
    assert ev["automatic"]["sources_expected"] == 4


def test_every_experiment_points_to_an_existing_log_entry():
    rows = ex.load_experiments()
    assert {r["decision"] for r in rows} <= {"adopted", "rejected", "reverted", "reference", "confirmation"}


def test_find_leaks_reports_a_private_text_and_ignores_texts_shared_with_the_public_set(tmp_path):
    private = ex.private_texts()
    assert private and all("no cubren esta pregunta" not in ex._norm(t) for t in private)
    (tmp_path / "questions.json").write_text(json.dumps([{"question": private[0].upper()}], ensure_ascii=False),
                                             encoding="utf-8")
    assert len(ex.find_leaks(tmp_path, private)) == 1


@pytest.mark.skipif(not (ex.OUT_DIR / "questions.json").exists(), reason="web/data not exported yet")
def test_published_demo_data_never_contains_a_blind_or_names_set_text():
    assert ex.find_leaks() == []
