"""Pair two runs of the same questions for the manual grade: the current run's xlsx gets "igual_a_anterior".

    .venv/Scripts/python -m eval.pair_verdicts prepare 2026-12-11_blind-prev 2026-12-11_blind-current
    .venv/Scripts/python -m eval.pair_verdicts copy    2026-12-11_blind-prev 2026-12-11_blind-current

prepare: adds the column "igual_a_anterior" (sí = same full answer text as the previous run, the text that is graded)
to the sheet "results" of the current xlsx and puts the rows that differ first (then by id).
copy: once the previous xlsx is graded, copies its verdict to every "sí" row of the current xlsx whose verdict is
empty, and notes it in "comment". A verdict already written by hand is never overwritten.
Both work on eval/results/<stem>.xlsx and eval/runs/<stem>.jsonl and only touch the current run's xlsx.
"""

import argparse
import json
import sys

from openpyxl import load_workbook

from eval.run import RESULTS_DIR, RUNS_DIR

SAME_COL = "igual_a_anterior"


def _records(stem: str) -> dict[str, dict]:
    with open(RUNS_DIR / f"{stem}.jsonl", encoding="utf-8") as f:
        return {r["id"]: r for r in (json.loads(line) for line in f) if "id" in r}


def _sheet(stem: str):
    path = RESULTS_DIR / f"{stem}.xlsx"
    wb = load_workbook(path)
    ws = wb["results"]
    return path, wb, ws, [c.value for c in ws[1]]


def same_answer(prev: dict[str, dict], cur: dict[str, dict]) -> dict[str, bool]:
    if set(prev) != set(cur):
        raise SystemExit(f"the runs have different questions: {sorted(set(prev) ^ set(cur))}")
    return {i: prev[i]["text"] == cur[i]["text"] for i in cur}


def prepare(prev_stem: str, cur_stem: str) -> None:
    same = same_answer(_records(prev_stem), _records(cur_stem))
    path, wb, ws, head = _sheet(cur_stem)
    if SAME_COL in head:
        raise SystemExit(f"{path.name} already has '{SAME_COL}'")
    id_col = head.index("id")
    rows = [list(r) for r in ws.iter_rows(min_row=2, max_col=len(head), values_only=True)]
    rows.sort(key=lambda r: (same[str(r[id_col])], int(r[id_col])))
    col = len(head) + 1
    ws.cell(row=1, column=col, value=SAME_COL)._style = ws.cell(row=1, column=col - 1)._style
    for i, r in enumerate(rows, start=2):
        for j, v in enumerate(r, start=1):
            ws.cell(row=i, column=j, value=v)
        ws.cell(row=i, column=col, value="sí" if same[str(r[id_col])] else "no")
        ws.cell(row=i, column=col)._style = ws.cell(row=i, column=1)._style
    ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = 16
    ws.auto_filter.ref = ws.dimensions
    wb.save(path)
    n_diff = sum(not s for s in same.values())
    print(f"{path.name}: {n_diff} rows differ (first), {len(same) - n_diff} identical")


def copy(prev_stem: str, cur_stem: str) -> None:
    _, _, pws, phead = _sheet(prev_stem)
    verdict = {str(r[phead.index("id")]): r[phead.index("verdict")]
               for r in pws.iter_rows(min_row=2, max_col=len(phead), values_only=True)}
    path, wb, ws, head = _sheet(cur_stem)
    if SAME_COL not in head:
        raise SystemExit(f"run prepare first: {path.name} has no '{SAME_COL}'")
    c_id, c_same, c_v, c_c = (head.index(h) + 1 for h in ("id", SAME_COL, "verdict", "comment"))
    copied, missing = [], []
    for i in range(2, ws.max_row + 1):
        rid = str(ws.cell(row=i, column=c_id).value)
        if ws.cell(row=i, column=c_same).value != "sí" or ws.cell(row=i, column=c_v).value:
            continue
        if not verdict.get(rid):
            missing.append(rid)
            continue
        ws.cell(row=i, column=c_v, value=verdict[rid])
        note = f"nota copiada de {prev_stem} (respuesta idéntica)"
        old = ws.cell(row=i, column=c_c).value
        ws.cell(row=i, column=c_c, value=f"{old} · {note}" if old else note)
        copied.append(rid)
    wb.save(path)
    print(f"{path.name}: copied {len(copied)} verdicts {copied}"
          + (f" · not graded in the previous run: {missing}" if missing else ""))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("action", choices=["prepare", "copy"])
    p.add_argument("previous", help="stem of the previous run, e.g. 2026-12-11_blind-prev")
    p.add_argument("current", help="stem of the current run, e.g. 2026-12-11_blind-current")
    a = p.parse_args()
    (prepare if a.action == "prepare" else copy)(a.previous, a.current)
