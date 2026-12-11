from rag import search as search_mod
from rag.search import add_extra, cap_per_document, fuse, rrf, search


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


# ---------------------------------------------------------------- exp-extra: a looser cap adds chunks after the top-k

def test_extra_keeps_the_capped_top_k_first_and_appends_what_the_looser_cap_lets_in():
    h = hits("u", "u", "u", "u", "u", "u", "u", "r", "r", "r", "r")
    assert ids(cap_per_document(h, 8, 4)) == ["u1", "u2", "u3", "u4", "r8", "r9", "r10", "r11"]
    assert ids(add_extra(h, 8, 4, 6)) == ["u1", "u2", "u3", "u4", "r8", "r9", "r10", "r11", "u5", "u6"]


def test_extra_adds_nothing_when_both_caps_agree():
    h = hits("u", "r", "u", "r", "u", "r", "u", "r", "u")
    assert ids(add_extra(h, 8, 4, 6)) == ids(cap_per_document(h, 8, 4))


def test_extra_respects_its_maximum():
    h = hits("u", "u", "u", "u", "u", "u", "u", "r", "r", "r", "r")
    assert len(add_extra(h, 8, 4, 8, max_extra=1)) == 9


def test_extra_applies_by_default_and_not_with_rewriting(monkeypatch):
    h = hits("u", "u", "u", "u", "u", "u", "u", "r", "r", "r", "r")
    monkeypatch.setattr(search_mod, "_ranked", lambda q, n, rerank: [dict(x) for x in h])
    assert len(search("q")) == 10
    assert len(search("q", extra_cap=None)) == len(search("q", variants=["v"])) == 8


# ---------------------------------------------------------------- multi-query: RRF fusion

def test_rrf_sums_reciprocal_ranks_over_the_lists():
    a = hits("u", "r")              # u1, r2
    b = [{"chunk_id": "r2", "file": "r"}, {"chunk_id": "u1", "file": "u"}]
    fused = rrf([a, b], k=60)
    assert {h["chunk_id"]: round(h["score"], 6) for h in fused} == \
        {"u1": round(1 / 61 + 1 / 62, 6), "r2": round(1 / 62 + 1 / 61, 6)}


def test_rrf_rewards_chunks_found_by_several_queries():
    # x is 1st in one list only; y is 2nd in three lists: consensus wins
    lists = [[{"chunk_id": "x", "file": "u"}, {"chunk_id": "y", "file": "r"}],
             [{"chunk_id": "z", "file": "u"}, {"chunk_id": "y", "file": "r"}],
             [{"chunk_id": "w", "file": "u"}, {"chunk_id": "y", "file": "r"}]]
    assert ids(rrf(lists))[0] == "y"


def test_rrf_keeps_one_hit_per_chunk_with_its_metadata_and_first_seen_order_on_ties():
    fused = rrf([[{"chunk_id": "a", "file": "u", "text": "A"}], [{"chunk_id": "b", "file": "r", "text": "B"}]])
    assert ids(fused) == ["a", "b"] and fused[0]["text"] == "A" and fused[0]["file"] == "u"


def test_rrf_smaller_k_weights_the_top_ranks_more():
    # x is 1st in one list; y is 3rd in two lists
    lists = [[{"chunk_id": "x", "file": "u"}],
             [{"chunk_id": "z", "file": "u"}, {"chunk_id": "v", "file": "u"}, {"chunk_id": "y", "file": "u"}],
             [{"chunk_id": "w", "file": "u"}, {"chunk_id": "t", "file": "u"}, {"chunk_id": "y", "file": "u"}]]
    assert ids(rrf(lists, k=0))[0] == "x"         # 1/1 > 1/3 + 1/3
    assert ids(rrf(lists, k=60))[0] == "y"        # 1/63 + 1/63 > 1/61


def test_fuse_caps_each_list_then_the_fused_list():
    # case #1: the original query brings five UTP chunks first; a variant brings the RENATI ones up
    original = hits("u", "u", "u", "u", "u", "r")                    # u1..u5, r6
    variant = [{"chunk_id": "r6", "file": "r"}, {"chunk_id": "r7", "file": "r"}, {"chunk_id": "u1", "file": "u"}]
    top = fuse([original, variant], k=5, max_per_doc=4)
    assert len(top) == 5 and sum(h["file"] == "u" for h in top) <= 4
    assert {"r6", "r7"} <= set(ids(top))


def test_fuse_with_a_single_list_is_the_capped_search():
    h = hits("u", "u", "u", "u", "u", "r", "r")
    assert ids(fuse([h], k=5, max_per_doc=4)) == ids(cap_per_document(h, 5, 4))


class _FakeCollection:
    def query(self, query_embeddings, n_results):
        return {"ids": [["a", "b"]], "documents": [["texto a", "texto b"]], "distances": [[0.1, 0.2]],
                "metadatas": [[{"file": "x", "context": "ctx a"}, {"file": "y", "context": "ctx b"}]]}


class _FakeVectors(list):
    def tolist(self):
        return list(self)


def _fake_models(monkeypatch, mode):
    seen = {"pairs": None, "collection": None}

    class Embedder:
        def encode(self, texts, normalize_embeddings):
            return _FakeVectors([[0.0]])

    class Reranker:
        def predict(self, pairs):
            seen["pairs"] = pairs
            return [0.1, 0.9]   # b first

    def collection(name):
        seen["collection"] = name
        return _FakeCollection()

    monkeypatch.setattr(search_mod, "ENRICH_V2", mode)
    monkeypatch.setattr(search_mod, "_embedder", lambda: Embedder())
    monkeypatch.setattr(search_mod, "_reranker", lambda: Reranker())
    monkeypatch.setattr(search_mod, "_collection", collection)
    monkeypatch.setattr(search_mod, "_release_gpu_cache", lambda: None)
    return seen


def test_enrich_off_uses_the_base_collection_and_original_text(monkeypatch):
    seen = _fake_models(monkeypatch, "off")
    hits_ = search_mod._ranked("q", 2, True)
    assert seen["collection"] == "pe_regs"
    assert seen["pairs"] == [("q", "texto a"), ("q", "texto b")]
    assert [h["text"] for h in hits_] == ["texto b", "texto a"]


def test_enrich_embed_reranks_the_original_text(monkeypatch):
    seen = _fake_models(monkeypatch, "embed")
    search_mod._ranked("q", 2, True)
    assert seen["collection"] == "pe_regs_ctx_v2"
    assert seen["pairs"] == [("q", "texto a"), ("q", "texto b")]


def test_enrich_embed_rerank_reranks_context_and_text_but_returns_the_original(monkeypatch):
    seen = _fake_models(monkeypatch, "embed_rerank")
    hits_ = search_mod._ranked("q", 2, True)
    assert seen["collection"] == "pe_regs_ctx_v2"
    assert seen["pairs"] == [("q", "ctx a\n\ntexto a"), ("q", "ctx b\n\ntexto b")]
    assert [h["text"] for h in hits_] == ["texto b", "texto a"]   # the answering LLM gets the original


def test_unknown_enrich_mode_fails(monkeypatch):
    _fake_models(monkeypatch, True)
    try:
        search_mod._ranked("q", 2, True)
    except ValueError as e:
        assert "ENRICH_V2" in str(e)
    else:
        raise AssertionError("expected ValueError")


def test_enrich_embed_rerank_fit_uses_context_only_when_the_pair_fits(monkeypatch):
    seen = _fake_models(monkeypatch, "embed_rerank_fit")
    monkeypatch.setattr(search_mod, "fits_reranker", lambda q, text: text.startswith("ctx a"))
    hits_ = search_mod._ranked("q", 2, True)
    assert seen["collection"] == "pe_regs_ctx_v2"
    assert seen["pairs"] == [("q", "ctx a\n\ntexto a"), ("q", "texto b")]   # b does not fit: original
    assert sorted(h["text"] for h in hits_) == ["texto a", "texto b"]


def test_fits_reranker_counts_the_question_and_the_text(monkeypatch):
    class Tok:
        def __call__(self, q, t):
            return {"input_ids": [0] * (len(q.split()) + len(t.split()) + 4)}

    class R:
        tokenizer = Tok()

    monkeypatch.setattr(search_mod, "_reranker", lambda: R())
    monkeypatch.setattr(search_mod, "RERANKER_MAX_LENGTH", 10)
    assert search_mod.fits_reranker("a b", "c d e f")          # 2 + 4 + 4 = 10
    assert not search_mod.fits_reranker("a b c", "c d e f")    # 11
