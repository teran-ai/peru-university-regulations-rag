import csv

from openpyxl import Workbook

from eval import export_verdicts as ev


def _xlsx(path, sheet, head, rows):
    wb = Workbook()
    ws = wb.active
    ws.title = sheet
    ws.append(head)
    for r in rows:
        ws.append(r)
    wb.save(path)


def test_keeps_only_the_grade_columns_and_skips_retrieval_only_runs(tmp_path):
    head = ["id", "question", "answer (full)", "checks_failed", "verdict", "comment"]
    _xlsx(tmp_path / "2026-01-01_run.xlsx", "results", head,
          [[10, "q10", "long answer quoting a rule", "", None, None],
           [2, "q2", "another answer", "citation", "✅", "ok"]])
    _xlsx(tmp_path / "2026-01-02_retrieval.xlsx", "retrieval", ["id", "recall"], [[1, 0.5]])
    rows = ev.collect(tmp_path)
    assert rows == [
        {"run": "2026-01-01_run", "id": "2", "checks_failed": "citation", "verdict": "✅", "comment": "ok"},
        {"run": "2026-01-01_run", "id": "10", "checks_failed": "", "verdict": "", "comment": ""},
    ]
    ev.write(rows, tmp_path / "verdicts.csv")
    with open(tmp_path / "verdicts.csv", encoding="utf-8-sig", newline="") as f:
        out = list(csv.DictReader(f, delimiter=";"))
    assert list(out[0]) == list(ev.FIELDS)
    assert "quoting" not in (tmp_path / "verdicts.csv").read_text(encoding="utf-8-sig")
