from rag.search import cap_per_document


def hits(*files):
    """Hits in score order; chunk_id = file letter + rank."""
    return [{"chunk_id": f"{f}{i}", "file": f} for i, f in enumerate(files, 1)]


def ids(result):
    return [h["chunk_id"] for h in result]


def test_off_returns_the_plain_top_k():
    h = hits("u", "u", "u", "u", "u", "r")
    assert ids(cap_per_document(h, 5, None)) == ["u1", "u2", "u3", "u4", "u5"]


def test_cap_lets_the_best_chunk_of_another_document_in():
    # case #1: the reranker puts 5 UTP chunks first; RENATI art. 20 is 6th
    h = hits("u", "u", "u", "u", "u", "r", "r", "u")
    assert ids(cap_per_document(h, 5, 4)) == ["u1", "u2", "u3", "u4", "r6"]


def test_cap_keeps_score_order_and_skips_only_the_excess():
    # case #15: the law chunk is already 4th, nothing changes with a cap of 4
    h = hits("u", "u", "u", "l", "u", "u", "l")
    assert ids(cap_per_document(h, 5, 4)) == ["u1", "u2", "u3", "l4", "u5"]


def test_cap_applies_to_every_document():
    h = hits("r", "r", "r", "u", "u", "u", "l")
    assert ids(cap_per_document(h, 5, 2)) == ["r1", "r2", "u4", "u5", "l7"]


def test_too_few_other_candidates_fill_with_the_skipped_ones():
    h = hits("u", "u", "u", "r", "u", "u")
    assert ids(cap_per_document(h, 5, 2)) == ["u1", "u2", "r4", "u3", "u5"]


def test_fewer_hits_than_k():
    assert ids(cap_per_document(hits("u", "r"), 5, 1)) == ["u1", "r2"]
