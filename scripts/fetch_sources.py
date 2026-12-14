"""Download the corpus PDFs from their official links into data/ and check each one against its sha256.

    .venv/Scripts/python -m scripts.fetch_sources            # download what is missing, check what is there
    .venv/Scripts/python -m scripts.fetch_sources --force    # download again and replace files that differ

The links and hashes live in ingest/sources.py (DocSpec.download_url and DocSpec.sha256). A download whose sha256
does not match is never written: the issuer changed the file, so check the new version before indexing it.
A file already in data/ with another sha256 is reported and kept (it can be an older download or a copy saved from
the browser); --force replaces it with the official one.

Documents without download_url are made by hand (the note printed says how); unavailable ones are skipped.
Exits with 1 if any document is missing or does not match.
"""
import argparse
import hashlib
import pathlib
import sys
import tempfile
import urllib.request

from config import DATA_DIR
from ingest.sources import ALL_DOCS, DocSpec

USER_AGENT = "Mozilla/5.0 (compatible; corpus-fetch)"   # some official sites refuse urllib's default agent
MANUAL = {
    "rcd0003": "El Peruano only serves it as a web page (its PDF is a 4-page newspaper layout the chunker does not "
               "parse). Open the link in Chrome, print it to PDF (A4, default margins) and save it with this name.",
}


def sha256_of(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def download(url: str, dest: pathlib.Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=120) as resp, open(dest, "wb") as f:
        while block := resp.read(1 << 20):
            f.write(block)


def fetch(spec: DocSpec, data_dir: pathlib.Path, force: bool = False, get=download) -> tuple[bool, str]:
    """(ok, message) for one document. get(url, dest) is the downloader, replaced in the tests."""
    target = data_dir / spec.file
    if not spec.available:
        return True, "skipped: not available (see docs/sources.md)"
    if not spec.download_url:
        if target.exists():
            return True, "present (made by hand, no sha256 to check)"
        return False, f"missing, make it by hand from {spec.url}\n    {MANUAL.get(spec.doc_id, '')}".rstrip()
    if target.exists():
        if sha256_of(target) == spec.sha256:
            return True, "ok (sha256 matches)"
        if not force:
            return False, "present but its sha256 differs from the official file: kept; --force replaces it"
    with tempfile.TemporaryDirectory(dir=data_dir) as tmp:
        part = pathlib.Path(tmp) / spec.file
        get(spec.download_url, part)
        got = sha256_of(part)
        if got != spec.sha256:
            return False, f"downloaded, but sha256 {got} != expected {spec.sha256}: not written (the source changed?)"
        part.replace(target)
    return True, "downloaded (sha256 matches)"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--force", action="store_true", help="replace files in data/ whose sha256 differs")
    args = ap.parse_args()
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    failed = 0
    for spec in ALL_DOCS:
        try:
            ok, msg = fetch(spec, DATA_DIR, args.force)
        except OSError as e:
            ok, msg = False, f"download failed: {e}"
        failed += not ok
        print(f"{'OK ' if ok else 'ERR'} {spec.file}: {msg}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
