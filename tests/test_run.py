from openpyxl import load_workbook
import pytest

from eval.compare import Checks
from eval.run import _checks, _summary_rows, _type_by_segment_rows, load_rows, segments, write_xlsx


def record(row_id, row_type="ley", failed=False):
    checks = Checks(must_say_missing_full=["x"] if failed else [], coverage="full", coverage_expected="full")
    row = {"expected_answer": "", "must_say": "", "must_not_say": "", "expected_sources": ""}
    return {"id": str(row_id), "type": row_type, "question": "¿?", "row": row, "text": "t", "raw": "t",
            "coverage": "full", "retrieved": [], "checks": _checks(checks), "repeats": [], "t_search": 1.0,
            "t_generate": 1.0, "prompt_tokens": 10}


def test_segments_split_at_row_18():
    names = {name: [r["id"] for r in rs] for name, rs in segments([record(1), record(18), record(19), record(45)])}
    assert names == {"v1 (1–18)": ["1", "18"], "v2-nuevas (19–45)": ["19", "45"], "total": ["1", "18", "19", "45"]}


def test_empty_segment_is_left_out():
    assert [name for name, _ in segments([record(3)])] == ["v1 (1–18)", "total"]


def test_summary_counts_each_segment_then_each_type():
    head, *rows = _summary_rows([record(1), record(2, failed=True), record(19, "utp")])
    ok = head.index("all checks ok")
    assert [(r[0], r[1], r[ok]) for r in rows] == [
        ("v1 (1–18)", 2, 1), ("v2-nuevas (19–45)", 1, 1), ("total", 3, 2), ("ley", 2, 1), ("utp", 1, 1)]


def test_xlsx_summary_sheet_has_the_segments(tmp_path):
    path = tmp_path / "run.xlsx"
    write_xlsx(path, [record(1), record(19)], {"label": "x"})
    first_column = [row[0] for row in load_workbook(path)["summary"].iter_rows(values_only=True)]
    assert first_column[2:6] == ["group", "v1 (1–18)", "v2-nuevas (19–45)", "total"]


def test_type_table_puts_v1_next_to_v2():
    head, *rows = _type_by_segment_rows([record(1), record(2, failed=True), record(19), record(20, "utp")])
    v1_ok, v2_ok = head.index("v1 all checks ok"), head.index("v2-nuevas all checks ok")
    assert [(r[0], r[1], r[v1_ok], r[6], r[v2_ok]) for r in rows] == [("ley", 2, 1, 1, 1), ("utp", 0, 0, 1, 1)]


def test_xlsx_with_only_changed_rows_keeps_the_whole_run_in_the_summary(tmp_path):
    records = [record(1) | {"to_grade": False}, record(19) | {"to_grade": True}]
    write_xlsx(tmp_path / "r.xlsx", records, {"label": "x"}, only_changed=True)
    wb = load_workbook(tmp_path / "r.xlsx")
    assert [r[0] for r in wb["results"].iter_rows(min_row=2, values_only=True)] == [19]
    assert ("total", 2) in [r[:2] for r in wb["summary"].iter_rows(values_only=True)]


def test_a_file_with_a_split_column_needs_the_split(tmp_path):
    path = tmp_path / "q.csv"
    path.write_text("id;verified;split\n1;approved;dev\n2;approved;test\n3;;dev\n", encoding="utf-8-sig")
    assert [r["id"] for r in load_rows(path, "dev")] == ["1"]
    with pytest.raises(ValueError):
        load_rows(path)


def test_rows_of_another_questions_file_are_not_v2():
    assert [name for name, _ in segments([record(101), record(116)])] == ["total"]


def test_source_ranks_take_the_best_alternative_and_report_misses():
    from eval.run import source_ranks
    chunks = [{"chunk_id": "a", "kind": "article"}, {"chunk_id": "b"}, {"chunk_id": "c"}]
    import eval.run as run_mod
    found = {"X": [{"chunk_id": "c"}], "Y": [{"chunk_id": "b"}], "Z": [{"chunk_id": "z"}]}
    orig = run_mod.find
    run_mod.find = lambda ref, _chunks: found[ref]
    try:
        out = source_ranks({"id": "1", "expected_sources": "X / Y; Z"}, [{"chunk_id": "a"}, {"chunk_id": "b"}],
                           [{"chunk_id": "a"}, {"chunk_id": "c"}, {"chunk_id": "b"}], chunks)
    finally:
        run_mod.find = orig
    assert out == [{"ref": "X / Y", "rank": 2, "rank_candidates": 2},
                   {"ref": "Z", "rank": None, "rank_candidates": None}]


def test_retrieval_summary_counts_top_k_extras_and_complete_rows():
    from eval.run import retrieval_summary
    recs = [{"id": "1", "sources": [{"rank": 1}, {"rank": 9}]},     # 9 = an extra chunk, not in the top-8
            {"id": "2", "sources": [{"rank": 3}]},
            {"id": "3", "sources": []},                               # out of scope: not counted
            {"id": "20", "sources": [{"rank": None}]}]
    head, v1, v2, total = retrieval_summary(recs, 8)
    assert v1[1:] == [2, 3, 2, 3, 1, 2.0]
    assert v2[1:] == [1, 1, 0, 0, 0, None]
    assert total[1:4] == [3, 4, 2]
