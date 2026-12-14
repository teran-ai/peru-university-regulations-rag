import dataclasses
import hashlib
import re

from ingest.sources import ALL_DOCS, UTP_V13
from scripts import fetch_sources as fs

BODY = b"%PDF-1.7 official"
SPEC = dataclasses.replace(UTP_V13, sha256=hashlib.sha256(BODY).hexdigest())


def fake_get(body):
    def get(url, dest):
        dest.write_bytes(body)
    return get


def test_every_available_document_can_be_fetched_or_says_how_to_make_it():
    for spec in ALL_DOCS:
        if not spec.available:
            continue
        if spec.download_url:
            assert spec.download_url.startswith("https://"), spec.file
            assert re.fullmatch(r"[0-9a-f]{64}", spec.sha256), spec.file
        else:
            assert spec.doc_id in fs.MANUAL, spec.file


def test_downloads_a_missing_file_when_the_sha256_matches(tmp_path):
    ok, _ = fs.fetch(SPEC, tmp_path, get=fake_get(BODY))
    assert ok and (tmp_path / SPEC.file).read_bytes() == BODY


def test_never_writes_a_download_whose_sha256_differs(tmp_path):
    ok, msg = fs.fetch(SPEC, tmp_path, get=fake_get(b"changed upstream"))
    assert not ok and "not written" in msg
    assert list(tmp_path.iterdir()) == []


def test_keeps_a_different_local_file_unless_forced(tmp_path):
    (tmp_path / SPEC.file).write_bytes(b"saved from the browser")
    ok, _ = fs.fetch(SPEC, tmp_path, get=fake_get(BODY))
    assert not ok and (tmp_path / SPEC.file).read_bytes() == b"saved from the browser"
    ok, _ = fs.fetch(SPEC, tmp_path, force=True, get=fake_get(BODY))
    assert ok and (tmp_path / SPEC.file).read_bytes() == BODY


def test_a_document_made_by_hand_is_only_checked_for_presence(tmp_path):
    spec = next(s for s in ALL_DOCS if s.available and not s.download_url)
    assert fs.fetch(spec, tmp_path)[0] is False
    (tmp_path / spec.file).write_bytes(b"printed")
    assert fs.fetch(spec, tmp_path)[0] is True
