import json

from scripts.compare_retrieval import main


def _run(path, mode, ranks):
    meta = {"meta": {"mode": "retrieval only (no LLM)", "enrich_v2": mode}}
    rows = [{"id": "8", "type": "sunedu", "sources": [{"ref": "RENATI art. 8", "rank": ranks[0], "rank_candidates": ranks[0]}]},
            {"id": "23", "type": "cross_doc", "sources": [{"ref": "X", "rank": ranks[1], "rank_candidates": 27}]}]
    path.write_text("\n".join(json.dumps(x) for x in [meta, *rows]), encoding="utf-8")
    return path


def test_prints_the_summary_and_only_the_changed_sources(tmp_path, capsys):
    a = _run(tmp_path / "a.jsonl", "off", (1, None))
    b = _run(tmp_path / "b.jsonl", "embed_rerank_fit", (1, 1))
    main([a, b], 8)
    out = capsys.readouterr().out
    assert "| off | 2 | 2 | 1 |" in out and "| embed_rerank_fit | 2 | 2 | 2 |" in out
    assert "| 23 | cross_doc | X | — (27) | 1 (27) |" in out
    assert "RENATI art. 8 |" not in out.split("| # |")[1]
