import pytest

from scripts.show_source import alternatives, chunk_key, find, ref_key, split_refs

LEY = "ley-30220_actualizada_2026-07-02.pdf"
RENATI = "sunedu_renati_texto-integrado_2023.pdf"
RCD = "sunedu_rcd-0003-2026.pdf"
UTP = "utp_ggtt_v13_2026.pdf"


def chunk(file, article, kind="article", chunk_id="x-0001"):
    return {"file": file, "article": article, "kind": kind, "in_force": True, "note": "", "chunk_id": chunk_id,
            "text": "..."}


@pytest.mark.parametrize("meta, ref", [
    (chunk(LEY, "Artículo 45"), "Ley 30220 art. 45"),
    (chunk(LEY, "Disposiciones Complementarias Finales – Primera", "disposition"), "Ley 30220 Primera Disp. Compl. Final"),
    (chunk(RENATI, "Artículo 20"), "RENATI art. 20"),
    (chunk(RCD, "RNGT art. 11 (amended by RCD 0003-2026 art. 1)"), "RNGT art. 11"),
    (chunk(RCD, "RNGT art. 17-A (incorporated by RCD 0003-2026 art. 2)"), "RNGT art. 17-A"),
    (chunk(RCD, "Artículo 3"), "RCD 0003-2026 art. 3"),
    (chunk(UTP, "Artículo 26"), "UTP v13 art. 26"),
])
def test_eval_reference_matches_its_chunk(meta, ref):
    assert chunk_key(meta) == ref_key(ref)


def test_reference_ignores_case_accents_commas_and_dots():
    assert ref_key("Reglamento RENATI, art. 20") == ref_key("renati art 20") == "renati art 20"
    assert ref_key("Ley 30220, Décimo Primera Disp. Compl. Final") == ref_key("ley 30220 decimo primera disp compl final")


def test_find_returns_every_part_and_no_neighbour_articles():
    parts = [chunk(RENATI, "Artículo 8", chunk_id=f"r8-{i}") for i in (1, 2, 3)]
    others = [chunk(RENATI, "Artículo 18", chunk_id="r18"), chunk(RCD, "RNGT art. 17 (amended by RCD 0003-2026 art. 1)",
                                                                chunk_id="n17")]
    assert [c["chunk_id"] for c in find("RENATI art. 8", parts + others)] == ["r8-1", "r8-2", "r8-3"]
    assert [c["chunk_id"] for c in find("RNGT art. 17-A", others)] == []


def test_split_refs_accepts_eval_cell_format():
    assert split_refs(["RNGT art. 17; RNGT art. 17-A", "RENATI art. 20", ""]) == \
        ["RNGT art. 17", "RNGT art. 17-A", "RENATI art. 20"]


def test_alternatives_split_on_slash_with_spaces():
    assert alternatives("Ley 30220 art. 43 / Ley 30220 art. 45") == ["Ley 30220 art. 43", "Ley 30220 art. 45"]
    assert alternatives("RNGT art. 17-A") == ["RNGT art. 17-A"]
