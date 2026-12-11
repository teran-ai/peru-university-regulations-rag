import re

from config import ROOT
from ingest.sources import ALL_DOCS


def _sources_md_links() -> dict[str, str]:
    """file name → official link, from the table in docs/sources.md."""
    text = (ROOT / "docs" / "sources.md").read_text(encoding="utf-8")
    return {m.group(1): m.group(2) for m in re.finditer(r"^\| \d+ \| `([^`]+)` \|.*\| <([^>]+)> \|$", text, re.M)}


def test_every_document_has_an_official_https_url():
    for spec in ALL_DOCS:
        assert spec.url.startswith("https://"), spec.file


def test_urls_match_docs_sources_md():
    links = _sources_md_links()
    assert set(links) == {s.file for s in ALL_DOCS}
    for spec in ALL_DOCS:
        assert spec.url == links[spec.file], spec.file
