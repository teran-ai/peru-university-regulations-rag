"""Project configuration: paths, models and chunking parameters."""

from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / "data"
PROCESSED_DIR = DATA_DIR / "processed"
CHUNKS_PATH = PROCESSED_DIR / "chunks.jsonl"
INDEX_DIR = DATA_DIR / "index"

# Embeddings (Hugging Face name, never a local path). Also used to count tokens.
EMBEDDING_MODEL = "BAAI/bge-m3"
EMBEDDING_BATCH_SIZE = 16


def embedding_device() -> str:
    """'cuda' when a CUDA build of torch sees a GPU, otherwise 'cpu' (slower, same results).
    A function so that importing config does not import torch."""
    import torch
    return "cuda" if torch.cuda.is_available() else "cpu"


# Retrieval: RERANK_CANDIDATES by embeddings, reordered by the reranker, TOP_K go to the LLM
RERANKER_MODEL = "BAAI/bge-reranker-v2-m3"   # Apache-2.0, no trust_remote_code
RERANKER_MAX_LENGTH = 512
RERANK_CANDIDATES = 50
TOP_K = 8   # 5 until exp-topk8 (docs/log.md, 2026-12-08)
# At most this many chunks of one document in the top-k, so that a question about the law is not answered only
# from the UTP rules. None or 0 = off. Adopted after exp-diversity (docs/log.md, 2026-12-08).
MAX_PER_DOC = 4
# After the top-k, add up to MAX_EXTRA_CHUNKS chunks that a looser cap of EXTRA_CAP per document would have let in.
# The top-k itself does not change. None or 0 = off. Adopted with NAMES_GUARD (docs/log.md, 2026-12-10).
EXTRA_CAP: int | None = 6
MAX_EXTRA_CHUNKS = 2
# Experiment (off by default): the LLM rewrites the question into REWRITE_VARIANTS variants in regulatory
# vocabulary; each query is searched (rerank + cap), the lists are fused with RRF (k=RRF_K) and the cap is applied
# again to the fused list. See docs/log.md, exp-rewrite.
QUERY_REWRITE = False
REWRITE_VARIANTS = 3
RRF_K = 60

# Generation: local LLM in Ollama
OLLAMA_URL = "http://localhost:11434"
LLM_MODEL = "gemma4:26b"
LLM_TEMPERATURE = 0
LLM_SEED = 42
LLM_NUM_CTX = 8192          # fail if the prompt reaches it (prompt_eval_count)
LLM_THINK = False           # gemma4 supports thinking: off, we want the answer only
LLM_TIMEOUT_S = 300
PROMPT_TEMPLATE = ROOT / "prompts" / "answer_es.txt"
# Noise floor only (eval.run --prompt neutral): the same 11 rules, with 1, 5, 9 and 11 in other words
NEUTRAL_PROMPT_TEMPLATE = ROOT / "prompts" / "answer_es_neutral.txt"
REWRITE_PROMPT = ROOT / "prompts" / "rewrite_es.txt"
# Experiment (off by default): extra answer rules, numbered as in ANSWER_RULES_PROMPT, inserted after the base rules
# (12: "not covered" when a concrete item is asked and absent; 13: keep the figures, deadlines and requirements asked
# for). E.g. (12, 13) or (13,). See docs/log.md, exp-rules.
ANSWER_RULES: tuple[int, ...] = ()
ANSWER_RULES_PROMPT = ROOT / "prompts" / "answer_rules_es.txt"
# When the question asks for names ("¿qué universidades…?") and the answer gives none of the context, the code answers
# "not covered" (rag/names_guard.py). Adopted with EXTRA_CAP on 2026-12-10; switched off on 2026-12-11 by the frozen
# criterion of the blind run: it deleted one correct answer (#214). eval.run --names-guard turns it on.
NAMES_GUARD = False

# Chroma
COLLECTION = "pe_regs"

# Experiment exp-enrich-v2 (Contextual Retrieval; off by default): the LLM writes 1-2 sentences of context per chunk
# (ingest/enrich.py, cached in CONTEXTS_V2_PATH) and context + "\n\n" + text is embedded in COLLECTION_V2. The LLM that
# answers always gets the original text. Modes: "off" = pe_regs, as before · "embed" = COLLECTION_V2, the reranker
# reads the original text · "embed_rerank" = COLLECTION_V2, the reranker reads context + text ·
# "embed_rerank_fit" = like embed_rerank, but only when (question, context + text) fits in RERANKER_MAX_LENGTH tokens;
# otherwise the reranker reads the original text.
ENRICH_V2 = "off"
ENRICH_V2_MODES = ("off", "embed", "embed_rerank", "embed_rerank_fit")
COLLECTION_V2 = "pe_regs_ctx_v2"
CONTEXTS_V2_PATH = PROCESSED_DIR / "contexts_v2.jsonl"
CONTEXT_PROMPT = ROOT / "prompts" / "context_es.txt"
CONTEXT_NUM_PREDICT = 120   # max output tokens of the context LLM (80 cut 9 of 331 mid-sentence)

# Chunking (tokens counted with the EMBEDDING_MODEL tokenizer)
MAX_TOKENS = 600   # an article above this is split by numeral
MIN_TOKENS = 40    # below this a chunk is reported as "very short" (not merged: one article = one chunk)
