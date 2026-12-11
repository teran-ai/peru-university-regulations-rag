import json

from openpyxl import Workbook, load_workbook

from eval import pair_verdicts as pv


def _write(tmp_path, stem, texts, verdicts=None):
    (tmp_path / "runs").mkdir(exist_ok=True)
    (tmp_path / "results").mkdir(exist_ok=True)
    with open(tmp_path / "runs" / f"{stem}.jsonl", "w", encoding="utf-8") as f:
        f.write(json.dumps({"meta": {}}) + "\n")
        for i, t in texts.items():
            f.write(json.dumps({"id": i, "text": t}) + "\n")
    wb = Workbook()
    ws = wb.active
    ws.title = "results"
    ws.append(["id", "answer (full)", "verdict", "comment"])
    for i, t in texts.items():
        ws.append([int(i), t, (verdicts or {}).get(i), None])
    wb.save(tmp_path / "results" / f"{stem}.xlsx")


def test_prepare_marks_and_sorts_then_copy_fills_only_identical_empty_rows(tmp_path, monkeypatch):
    monkeypatch.setattr(pv, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(pv, "RESULTS_DIR", tmp_path / "results")
    _write(tmp_path, "prev", {"1": "a", "2": "b", "3": "c"}, {"1": "✅", "2": "⚠️", "3": "❌"})
    _write(tmp_path, "cur", {"1": "a", "2": "B", "3": "c"})
    pv.prepare("prev", "cur")
    ws = load_workbook(tmp_path / "results" / "cur.xlsx")["results"]
    assert [(r[0], r[1], r[-1]) for r in ws.iter_rows(min_row=2, values_only=True)] == \
        [(2, "B", "no"), (1, "a", "sí"), (3, "c", "sí")]

    wb = load_workbook(tmp_path / "results" / "cur.xlsx")
    wb["results"]["C4"] = "⚠️"            # row 3 graded by hand: must not be overwritten
    wb.save(tmp_path / "results" / "cur.xlsx")
    pv.copy("prev", "cur")
    rows = list(load_workbook(tmp_path / "results" / "cur.xlsx")["results"].iter_rows(min_row=2, values_only=True))
    assert [(r[0], r[2]) for r in rows] == [(2, None), (1, "✅"), (3, "⚠️")]
    assert "copiada de prev" in rows[1][3] and rows[2][3] is None
