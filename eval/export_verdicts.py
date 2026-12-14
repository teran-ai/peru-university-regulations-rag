"""Write eval/results/verdicts.csv: the manual grades of every run, without answers or regulation text.

    .venv/Scripts/python -m eval.export_verdicts

Reads the "results" sheet of each eval/results/*.xlsx (versioned: the evidence of the manual grade, with the full
answers) and keeps only id, run, verdict, comment and checks_failed. An ungraded run is listed with an empty verdict;
runs made with --retrieval-only have no "results" sheet and are skipped. Same CSV dialect as eval/questions.csv.
"""
import csv
import pathlib

from openpyxl import load_workbook

RESULTS_DIR = pathlib.Path(__file__).parent / "results"
OUT = RESULTS_DIR / "verdicts.csv"
FIELDS = ("id", "run", "verdict", "comment", "checks_failed")


def rows_of(path: pathlib.Path) -> list[dict]:
    wb = load_workbook(path, read_only=True)
    if "results" not in wb.sheetnames:
        return []
    head, *rows = list(wb["results"].iter_rows(values_only=True))
    col = {name: head.index(name) for name in FIELDS if name != "run"}
    return [{"run": path.stem, **{k: "" if r[i] is None else str(r[i]) for k, i in col.items()}}
            for r in rows if r[col["id"]] is not None]


def collect(results_dir: pathlib.Path = RESULTS_DIR) -> list[dict]:
    out = []
    for path in sorted(results_dir.glob("*.xlsx")):
        out += sorted(rows_of(path), key=lambda r: int(r["id"]))
    return out


def write(rows: list[dict], path: pathlib.Path = OUT) -> None:
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS, delimiter=";")
        w.writeheader()
        w.writerows(rows)


def main() -> None:
    rows = collect()
    write(rows)
    print(f"→ {OUT} ({len(rows)} rows, {len({r['run'] for r in rows})} runs)")


if __name__ == "__main__":
    main()
