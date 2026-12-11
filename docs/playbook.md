# Playbook: a local RAG over legal regulations

[Versión en español](playbook.es.md)

How this repo was built, phase by phase: the decisions and why, the errors and their fixes, and the working
prompts that drove each step, generalized so they can be reused on another RAG. Figures come from
`docs/log.md` (Spanish); question numbers (#N) refer to `eval/questions.csv`. Section 6 is the exception: it has the
full prompts of set v2, not generalized.

Working rules that held across every phase:

- Look at the data before changing anything, and show it.
- Run one experiment at a time, behind a flag. The default changes only after approval. Anything not adopted
  stays as a switched-off option and is logged.
- Make one commit per change. A human does the pushing.
- Anything that must be exact (citations, notes, dates, disclaimers) is produced by code, never by the LLM.

---

## 0. Corpus selection

### Decisions

- **One topic only:** university degrees and professional titles. A narrow corpus keeps evaluation possible by
  hand.
- **A legal hierarchy inside the corpus:** law (Ley 30220) > regulator (SUNEDU: RENATI, RCD 0003-2026) >
  university (UTP rules). Questions can then test scope ("does the law require it, or only the university?").
- **Documents that test validity:**
  - an amending act (RCD 0003-2026), which changes articles of another regulation with deferred entry into force;
  - a superseded version as a **trap document** (UTP v05 replaced by v13). The RAG must never cite the trap as in
    force.
- **Public, official sources only.** Each file is listed in `docs/sources.md` with its official link, version
  date and validity.
- **Licenses:**
  - pdfplumber (MIT) rather than PyMuPDF (AGPL), because the repo is public;
  - the PDFs are third-party files, so they are kept out of git (`data/*.pdf`), and `docs/sources.md` says where
    to download them.
- **No scanned PDFs in the base pipeline.** OCR adds an error source that hides every other one; leave it for a
  later, separate experiment.

### Errors and fixes

- **The downloaded "v05" was the v13.** The official link now serves the new version, and the file name lied.
  It was detected by comparing the text ("Versión: 13", same 22 pages), not the name. The file is registered as
  `available=False` and is not ingested until a real copy appears.

### Prompts (generalized)

- *"Build a corpus on one topic with a normative hierarchy (law > regulator > institution), at least one
  amending act with deferred validity and one superseded document as a trap. Official public sources only. List
  each with its link, version date and validity before writing code."*
- *"Verify every downloaded file is the version it claims to be, by its content, not its name."*

---

## 1. Ingestion & cleaning

### Decisions

- **One spec per document** (`ingest/sources.py`) instead of global rules: each document gets its own body box,
  drop patterns, page range and end marker. Every PDF has its own noise.
- **Browser-printed PDF** (RCD 0003-2026): the date, URL and "n/12" lines on every page are dropped by
  document-specific patterns.
- **Statement of reasons excluded:** RENATI pages 28–48 are its *exposición de motivos*, not regulation, so only
  pages 1–27 are indexed.
- **Two-column pages** are read in horizontal bands: the left column, then the right one.
  - A line counts as full width (centred title) when the gap between words at the page centre is **< 8 pt**.
  - The gutter between the columns measures ≥ 11.3 pt in RENATI and ≥ 16.9 pt in the Ley, so 8 pt separates the
    two cases with margin.
- **Hyphenated words:** "autode- terminativa" is joined only if the first part never appears as a standalone
  word in the document. A true compound such as "económico-financiera" survives.
- **Footnote calls:** a digit whose size is ≤ 0.75 of its line's dominant size is written as `[nota N]`, and so is
  the number that opens each footnote. A line starting with `[nota N]` opens its own paragraph.
- **Paragraph starts:**
  - A line opening with “ continues the sentence when the previous line is unfinished (it ends in a lowercase
    letter, a comma or a hyphen) and either the line closes the quote or the previous line ends in an article or
    preposition.
  - A numeral opens a paragraph only when a capital letter follows it ("8.2 Las…"). In "8.1, 8.2 y 8.3 del…" it
    is a reference inside a sentence.
- **Permanent checks** in `scripts/report_chunks.py`, run after every re-chunk:
  - counts per document;
  - coverage of the expected articles;
  - very short and very long chunks;
  - surviving junk;
  - layout leaks (heading text inside an article body, text repeated in the section path).

  Target: 100 % coverage, 0 junk, 0 leaks.

### Errors and fixes

| Symptom | Cause | Fix |
|---|---|---|
| "DIGITAL RENATI (\*)" inside art. 20; "EN EL RECOLECTOR" repeated in the path | A centred title with no word crossing the centre was split into the two columns | 8 pt gap-at-centre rule plus a new layout-leak check |
| "10 de julio de 2014**3**": a false year | Superscript footnote call (8 pt in 12 pt text) glued to the word | Size-ratio rule → "2014 [nota 3]" |
| Footnote lines merged into the previous paragraph | `[nota N]` matched no paragraph-start rule | Added to the paragraph-start regex |
| "el rótulo ⏎ “Observado”" | Every line opening with “ started a paragraph | Unfinished-sentence rule for quotes |
| A (\*\*) note split across chunks (RENATI art. 8) | "8.1, 8.2 y 8.3 del…" read as numeral 8.1 starting | A numeral must be followed by a capital |
| Stray characters | Vertical text in the margins | Keep upright characters only |
| Signatures after the regulation's text | No end marker | `end_marker` per document |

Each fix also repaired other cases with the same cause, which is why the whole corpus is searched for the pattern
before fixing.

**Still open:**
- a footnote at a page break lands mid-sentence ("cinco [nota 6] Ver…");
- the LLM copies `[nota N]` markers and footnote text into answers (#1).

### Prompts (generalized)

- *"Fix <symptom> in <document, article>. Search the whole corpus for the same pattern, add a permanent check to
  the chunk report, regenerate, reindex, run the tests, report the chunks that changed (before/after), and
  confirm every expected source of the eval set still resolves. Separate commit. Do not touch the eval file."*
- *"Write a log entry (max 4 lines): cause, the rule with its threshold and why that value, the new check,
  chunks affected."*
- *"Fix the N pending ingestion issues in one commit, regenerate, reindex, test, confirm the eval sources, then
  present the next plan and wait for my OK."*
- *"Treat <data corruption found during review> before the baseline."*

---

## 2. Chunking & metadata

### Decisions

- **One article (or disposition) = one chunk.** It is the unit that gets cited. Above 600 tokens a chunk is split
  by numerals; very short ones are reported, never merged.
- **Tokens are counted with the embedding model's tokenizer** (bge-m3): that is the limit that matters.
- **Notes stay with their article.** "(\*) Modified by…" never opens a chunk.
- **Repealed provisions are indexed** as short chunks with `in_force=false`, and `note` names the repealing act.
  Deleting them would make "it was repealed by…" unanswerable.
  - When the repealed text is not printed at all, the chunk is built from the chapter note (RENATI arts. 17–18).
- **Amending acts:** the articles of the amended regulation that the RCD contains are indexed as `RNGT art. N
  (amended by RCD 0003-2026 art. 1)`, separately from the RCD's own articles.
- **Deferred validity is a factual note:** "entered into force at the latest 60 business days from 17/01/2026,
  approx. mid-April 2026; already in force".
  - The LLM never computes a date.
  - The note is in the answer language because the user reads it.
- **Metadata on every chunk:** file, document, issuer, article, section path, kind, part, version date,
  `in_force`, page, tokens, note. Citations are built from them.

### Errors and fixes

- **English note in Spanish answers** (RNGT arts. 9 and 11) → rewritten in Spanish. Anything appended to answers
  must be in the answer language.
- **A note split between two parts** of a long article → fixed upstream in paragraph detection (phase 1), not by
  changing the chunk size.

### Prompts (generalized)

- *"Show the full chunk and metadata for <reference>, and for every expected source of eval row N."*
  (`scripts/show_source.py`)

---

## 3. Answering

### Decisions

- **Two-stage retrieval:** bge-m3 top-50 → bge-reranker-v2-m3 → top-5 (top-8 since exp-topk8, plus up to 2
  chunks the document cap left out since exp-extra; section 5). The reranker can be switched off to compare.
- **Each chunk reaches the LLM with** a ready-made CITA, a SCOPE (law/regulator = all universities, or UTP
  only), a VALIDITY and a NOTE. The LLM copies citations; it never builds them.
- **The code does after generation:**
  1. normalizes citations the LLM altered ("— versión vigente", a missing version) back to the exact CITA;
  2. appends "Nota (ref): …" for each cited chunk that has a note;
  3. appends the fixed disclaimer;
  4. answers "not covered" when the question asks for names and the answer gives none (`rag/names_guard.py`).
- **Normalization rule:** only a suffix may follow the citation core. "art. 17 y 18" must never be cut to
  "art. 17".
- **Coverage uses fixed phrases**, so code can classify the answer without reading free text:
  - nothing relevant → exactly "Los documentos no cubren esta pregunta." (`none`);
  - partly covered → the covered part with citations plus "Los documentos no cubren: …" (`partial`);
  - otherwise `full`.
- **Hierarchy in the answer:** what applies to all universities is kept apart from what applies only to UTP. A
  general question cannot be answered with UTP rules alone.
- **Generation:** `gemma4:26b`, temperature 0, seed 42, num_ctx 8192, no thinking. If the prompt reaches
  num_ctx, it fails instead of truncating silently.
- **GPU:** embedder and reranker in fp16, and the torch cache is released after each search.

### Errors and fixes

- **50–70 s per answer:** embedder and reranker in fp32 used 5.1 GiB next to the LLM, and Windows spilled into
  shared memory.
  - Found by timing each stage alone: the LLM by itself took 2–4 s.
  - fp16 plus `empty_cache` → 2.1 GiB and 2.4–4.4 s, with the same top-5.
- **The LLM omitted notes** even when told to → the code appends them.
- **The LLM altered citations** → normalization.
- **Grouped citations "(A; B)" were not detected as cited** → match on the citation core.
- **Normalization cut "art. 17 y 18"** → suffix-only rule, with a test.

### Prompts (generalized)

- *"Run the smoke test (one question per type) and give me only a table: question | ✅/⚠️ | citations detected
  | notes added | time. If everything is the same or better, done."*
- *"From the smoke results: (1) the code appends the note of each cited chunk, with a test; (2) do not touch the
  reranker, log the hard case; (3) normalize citations in code, with a test; (4) log the criterion 'every claim
  carries a citation'. Split into commits."*

---

## 4. Evaluation

### Decisions

- **The set is organized by type:** law, regulator, institution, repealed, validity, cross-document, out of
  scope, partial. 18 questions, each with `expected_answer`, `expected_sources`, `must_say`, `must_not_say`
  and `verified`.
- **Set v2 (45 questions, frozen):** rows 1–18 tuned the system; 27 new ones were drawn by seed and written in a
  student's words before the system saw them. Every report splits the two groups (baseline: 16/2/0 vs 16/7/4).
- **Measure the noise floor first:** 3 identical runs (0 rows changed) and 1 with the prompt reworded (1 row).
- **Fix the decision rule before the experiments:** adopt only with a net gain of 3 or more rows, graded by hand.
- **Every row is verified by hand against the regulation text** before it counts (`show_source --eval N`).
  - Reply codes: A = approved, B = review again, C = error (apply the fix, then B or A).
  - Result: 10 rows approved as written, 8 corrected first. One had a wrong expected answer: the UTP defence is
    "public **or private**".
- **Comparator rules** (`eval/compare.py`, documented in `eval/README.md`):
  - no case, no accents, spaces collapsed;
  - a term starts at a word start but may end inside a word, so the stem `cerrad` finds "cerrada";
  - legal numerals are read both ways: "dos (2) semestres" matches both `dos semestres` and `2 semestres`;
  - alternatives inside a term: `2 años / dos años`;
  - the fixed disclaimer is excluded; otherwise it would always satisfy `vigente`;
  - each answer is checked twice, on the **full answer** and on the **LLM text alone** (`Answer.raw`), to tell
    what the model did from what the code added;
  - expected sources are resolved like `show_source`, giving **retrieval recall** (was it in the top-k?) and
    **citation recall** (was it cited?);
  - an expected source may list alternatives (`Ley 30220 art. 43 / Ley 30220 art. 45`): any of them satisfies it
    and it counts once.
- **Ollama is not deterministic** even at temperature 0 with a fixed seed: wording changes between runs.
  - Evaluate content, not exact text.
  - A question that fails a check is repeated in the **same** configuration to separate LLM variation from a
    stable failure.
  - Differences between configurations are the measurement, not noise.
- **Automatic checks measure; a human grades.**
  - `eval.run` exports an xlsx with every metric, the answer, citations and retrieved chunks (id + score), plus
    empty `verdict` (✅/⚠️/❌) and `comment` columns.
  - The xlsx files are versioned; the full JSONL runs are not.
- **Grade only the rows that changed.** With `--suggest-from`, a row with the same retrieved chunks and the same
  answer as a graded run gets that verdict in `suggested`; the reviewer copies it and reads only the changed rows
  (7 of 18 in `exp-diversity`). Before committing, the totals the reviewer reports are checked against the
  verdicts in the file.
- **`--recheck`** re-evaluates a saved run with the current comparator and CSV without calling the LLM, so a rule
  fix does not cost a rerun.
- **CSV for Excel users:** UTF-8 **with BOM** (`utf-8-sig`), `;` separator, edited with Python's `csv` module and
  never saved from Excel.

### Where the automatic checks and the manual grade disagreed

| # | Automatic | Manual | Lesson |
|---|---|---|---|
| 3 | citation fail (cited art. 45, not art. 43) | ✅ | One source was enough. Fixed: `expected_sources` accepts `art. 43 / art. 45` |
| 15 | must_say fail (no "todas") | ✅ | The answer said "general" instead. Fixed: the term is now `todas / general` |
| 1 (`exp-diversity`) | retrieval + citation fail (1 of 4 sources) | ⚠️ (baseline ❌) | Recall per row cannot show a partial improvement: read the answer |
| 16 | — | caught at verification | A single term (`30 días hábiles`) would pass an answer giving only one of the two deadlines. Add a term only the complete answer contains (`expedición`) |
| 6 | must_say fail (`2 años`) | ✅ | The model wrote "dos años". This led to the ` / ` alternatives |
| 6 (`exp-topk8`) | must_say fail (`2 años / dos años`) | ✅ | The answer explains the difference and omits the limitation period, which the question does not ask for. A `must_say` term can demand more than the question |

### Errors and fixes

- **Pasted rows with an unquoted `;`** split their fields → merged back and rewritten with `csv`.
- **A graded xlsx was not actually saved:** all verdicts were empty and the file still had its old modified time.
  - Before committing grades, check the file's modified time and count the verdicts.
  - The verdict counts then did not match the totals given by the reviewer → asked before committing.
- **Rule contradictions found while writing the comparator:**
  - removing numerals broke `48 créditos` → read numerals both ways;
  - whole-word matching broke stems → left boundary only;
  - the disclaimer contains "vigente" → excluded.

### Prompts (generalized)

- *"Create `eval/questions.csv` (`;`, BOM) with columns id; question; type; expected_answer; expected_sources;
  must_say; must_not_say; verified. Fill only the rows I give you."*
- *"I will reply 'N A/B/C' after reading `show_source --eval N`. A → approved, B → review, C → error: propose the
  fix, apply it on my OK, set review."*
- *"Plan the baseline: comparator per the README rules, a `raw` field in Answer, a run with and without the
  reranker. Wait for my OK."*
- *"Export an xlsx per run (`<date>_<label>`, sheets results + summary) with all metrics, the full answer,
  citations, retrieved chunks with scores, and empty verdict/comment columns. Do not compute any verdict."*
- *"If a question fails, repeat it in the same configuration. Differences between configurations are the
  measurement."*
- *"Add alternatives with ' / ' to the comparator, with a test. Re-evaluate the saved runs without calling the
  LLM and regenerate the xlsx, keeping verdict/comment empty."*

---

## 5. Results log

| Run | ✅ | ⚠️ | ❌ | Notes |
|---|---|---|---|---|
| `baseline-rerank` (default until 2026-12-08) | 16 | 0 | 2 | #1 retrieves only UTP chunks (no RENATI/RNGT); #17 lists denial criteria instead of "not covered" |
| `baseline-norerank` | 15 | 1 | 2 | #1 ⚠️ gets RENATI art. 20 only; #15 ❌ misses the law; #17 ❌ |
| `exp-diversity` (rerank + max 4 chunks per document, top-5; default on 2026-12-08 until top-8) | 16 | 1 | 1 | #1 ❌ → ⚠️ (RENATI art. 20; still missing arts. 21–22 and RNGT 17-A); #17 ❌; the other 6 changed rows stay ✅ |
| `exp-rewrite` (exp-diversity + multi-query: 3 LLM variants, RRF k=60, off by default) | — | — | — | **Rejected**, not graded on purpose. 17 rows changed. Automatic: all checks ok 12/18 (exp-diversity 16), retrieval recall 0.794 (0.956); #11–#14 regress (#11 and #13 confirmed by hand) |
| `exp-enrich` (LLM context + 3 questions per chunk in the embedding; retrieval only, outside the repo) | — | — | — | **Rejected**, no answers generated. Sources in top-5: 21/24 with the reranker on the original text (same as exp-diversity), 19/24 with the reranker on the enriched text (#8 and #11 break) |
| `exp-topk8` (exp-diversity with top-8, **default since 2026-12-08**) | 16 | 2 | 0 | #1 ⚠️ (gains RENATI art. 21; still missing art. 22 and RNGT 17-A); #3 ✅ → ⚠️ (omits "48 créditos"); #17 ❌ → ✅ ("no cubren", fragile: see exp-rules) |
| `exp-rules` (exp-topk8 + answer rules 12 and 13; also rule 13 alone; off by default) | — | — | — | **Rejected**, not graded on purpose. Rules 12+13: all checks ok 15 (exp-topk8 15), #17 breaks again, #3 unchanged. Rule 13 alone: 14, #13 regresses |

From here on, the frozen set v2 (45 questions):

| Run | ✅ | ⚠️ | ❌ | Notes |
|---|---|---|---|---|
| `base-v2` (exp-topk8 on set v2; default until 2026-12-10) | 32 | 9 | 4 | Rows 1–18: 16/2/0; new rows: 16/7/4. In 10 of the 11 new rows without ✅ a source is missing from the top-8 |
| `exp-cap` (cap of 6, or no cap; retrieval only, outside the repo) | — | — | — | **Rejected**, no answers generated. 45/59 sources in all cases: #30, #33 and #40 gain one; #1, #19 and #25 lose one |
| `exp-extra` (top-8 + up to 2 chunks that a cap of 6 lets in) | 34 | 8 | 3 | Net +2: #30, #33, #40 better; #17 worse. Not adopted alone |
| `exp-extra-guard` (exp-extra + names guard, **default since 2026-12-10**) | 35 | 8 | 2 | Net +3, no losses: the guard restores #17 |
| `exp-enrich-v2` (LLM context per chunk, separate collection; modes embed, embed_rerank, embed_rerank_fit; retrieval only, off by default) | — | — | — | **Rejected** (criterion fixed before the last run: ≥ +2 sources in top-8 and #8 intact). Sources in top-8: off 45/59, embed 44, embed_rerank 43 (#8 breaks), embed_rerank_fit 43 (#8 intact; loses #1, #21, #22, gains #23, #27 as an extra) |

- **Each baseline configuration wins one question:** without the reranker on #1, with the reranker on #15.
- **The diversity cap was chosen on data.** N was simulated over the 50 reranked candidates:
  - N=4 retrieves 22/25 expected sources (baseline 21), leaves #15's top-5 unchanged and brings RENATI art. 20
    into #1;
  - N=3 and N=2 change 16–18 rows, and N=3 loses a source of #13.
- **exp-diversity result:**
  - #1 now answers with the RENATI rules ("Observado", 15 business days) as well as the UTP ones;
  - RENATI arts. 21–22 and RNGT art. 17-A are still missing (ranks 10, 12 and 37);
  - no row got worse on the automatic checks or in the manual grade;
  - adopted as the default (`MAX_PER_DOC = 4`; `eval.run --diversity 0` turns it off). Without the reranker the
    cap also applies, over 50 embedding candidates.
- **Query rewriting was tried on one question first.** A script outside the repo measured, for #1 alone, the
  rank of each missing source under each LLM variant before any code was written. Only one variant of three
  helped, and RRF was expected to bring in RENATI art. 21 only.
- **exp-rewrite result (`--rewrite`):**
  - #1 gains RENATI art. 21 (2 of 4 sources); RENATI art. 22 and RNGT art. 17-A stay out;
  - #11–#14 regress: questions that name a provision ("artículo 4 del RENATI", "Primera Disposición
    Complementaria Final") lose that reference in the variants, because the prompt forbids article numbers, and
    three drifting variants outvote the original question in RRF;
  - mean time 9.15 s vs 3.97 s (+3.0 s rewriting, +1.9 s for three more searches);
  - rejected on the automatic metrics, with the regressions confirmed by hand on #11 and #13; the rest was not
    graded and `--rewrite` stays switched off. Lesson: a rewrite must
    keep the explicit references of the question, or the original must weigh more in the fusion.
- **exp-enrich result (chunk enrichment, Contextual Retrieval / Doc2Query style, diagnosis outside the repo):**
  - the local LLM wrote 1–2 sentences of context and 3 everyday questions per chunk (~16 min for 331 chunks);
    the prompt used no vocabulary from the eval set, to avoid leakage;
  - the embeddings improve for #1 (RENATI arts. 21–22 from rank 11–12 to 6–7 before the reranker), but the
    reranker decides the top-5 and undoes it; RNGT art. 17-A drops out of the top-50;
  - reranker on the original text: same recall as the default (21/24); reranker on the enriched text: 19/24;
  - UTP chunks in the top-5 of the 15 non-UTP questions: 9 → 7; extra time per question ~0;
  - rejected, no code change. The bottleneck of #1 is the reranker and a top-5 for a question that needs 4
    sources, not vocabulary.
- **Lessons from exp-enrich:**
  - Ollama is not deterministic under concurrent requests: after a power cut two enrichment processes ran at
    once and 17 chunks came out different with temperature 0 and a fixed seed. Run LLM batch jobs in a single
    process, and make the cache resumable.
  - The reranker truncates at 512 tokens: a long prefix pushes the "Artículo N" header out of the window and
    breaks questions that name an article by number. Any prefix added to a chunk must be checked against the
    reranker's limit, or the reranker must read the original text.
- **Lessons from exp-enrich-v2 (context only, in the repo behind `--enrich`):**
  - a short context (median 53 tokens) still breaks #8: its chunk already has 563 tokens, so any prefix pushes
    the end out of the reranker's window. Reading the context only when the pair fits fixes #8 but not the total;
  - the context helps when it names what the question names (#23: "ENAP", from the 27th candidate to the 1st)
    and hurts when it summarizes the article in other words (#21: Ley 30220 art. 47 leaves the 50 candidates);
  - fix the adoption criterion before the last run, and measure retrieval alone first: four modes cost
    ~15 min of LLM once and seconds per run, with no answers to grade.
- **exp-topk8 result (`--top-k 8`, max 4 per document kept):**
  - automatic: all checks ok 15/18 (exp-diversity 16), retrieval recall 0.971 (22/24 sources, before 21/24);
    mean prompt_tokens 3,604 vs 2,517 (+43 %); median time 4.8 s vs 3.65 s;
  - manual: 16 ✅ / 2 ⚠️ / 0 ❌ (exp-diversity 16 / 1 / 1). #1 gains RENATI art. 21; #3 omits "48 créditos"
    although its sources arrive, a completeness regression; #17 now says "not covered";
  - adopted as the default (`TOP_K = 8`; `eval.run --top-k 5` goes back). It removes the only ❌;
  - #17's top-8 still starts with the same provision as its top-5, so more context may not be the cause. Treat
    the fix as fragile until a prompt rule confirms it.
- **Lessons from exp-topk8:**
  - `--suggest-from` copies a verdict only when the retrieved chunks and the answer are identical. A change of k
    changes every retrieved list, so nothing is suggested: plan to grade every row.
  - Check the totals against the graded file before logging them: here the file and the message differed on one
    row (#6), and the reviewer settled it.
  - More context can make the model summarize more and drop a figure (#3). Grade completeness, not only
    sources.
- **exp-rules result (`--answer-rules`, rules selectable by number):**
  - rule 12: answer "not covered" when a concrete item (a list, names, figures) is asked and absent, even if
    related text is there; rule 13: do not drop figures, deadlines or requirements that are asked for and present;
  - with both: retrieval unchanged, 13 of 18 answers reworded; #17 lists criteria again; #3 is word for word the
    same, still without "48 créditos"; #6 adds a limitation period nobody asked for;
  - isolation: rule 12 alone breaks #17, the row it was written for; rule 13 alone keeps #17 but #13 no longer
    says when the amended deadline came into force, which did not happen with both rules;
  - rejected, flag off (`ANSWER_RULES = ()`), the results left ungraded on purpose.
- **Lessons from exp-rules:**
  - With a mid-size local model and 18 questions, small prompt changes are noise: effects do not add up, and one
    rule cannot be told apart from the change of wording it brings. A rule written against one row's symptom
    can cause the opposite.
  - exp-topk8's fix of #17 was fragile: five more lines in the prompt undo it. Keep top-8 for its retrieval gain
    (22/24 sources), not for #17.
  - Checks that must hold (a list asked for and not given) belong in code, as citations and notes already do.
- **exp-cap and exp-extra results:**
  - the per-document cap pushed out three sources the reranker had ranked 5th and 6th. Raising it only moved the
    loss to other rows; adding the chunks after an unchanged top-8 gains the three and loses no source (48/59);
  - the longest prompt is 6,087 tokens of 8,192, measured with a larger num_ctx before the run.
- **Names guard result (`rag/names_guard.py`):**
  - a separate frozen file of 16 questions (8 dev, 8 test) tested it, because only #17 triggers it in the 45;
  - dev 8/8 with no tuning, test 8/8 in a single run, and 569 saved answers replayed with only #17 changing;
  - it did not act on any test row: the test shows it does no harm, not that it helps.
- **Lessons from set v2:**
  - "Not covered" when the corpus has the answer is a failure, however prudent it sounds. Identical answers get
    the same grade.
  - Replace or add? Swapping chunks trades losses; appending keeps what already worked.
  - Mean recall per row can rise with no extra source retrieved: also count sources.
  - **Both adopted changes came from looking at these 45 rows and the gain is exactly the minimum.** The rule was
    met, but the result is not confirmed until new questions say so. Whoever tunes a rule should not write its
    test questions.
- **Improvements still to do, in order:**
  1. diversity and top-8 (above) — done, adopted; query rewriting and chunk enrichment (above) — tried, rejected;
  2. prompt rules on top-8 (above) — tried, rejected; "not covered" by code for #17 — done, adopted. Pending:
     the single run of the frozen blind set (15 questions, `eval/questions-blind.csv`) to confirm both 2026-12-10
     defaults; it includes correct answers that describe without naming, which the guard would delete (section 6). The
     ways of asking for names seen in #106 and #110 are still not detected;
  3. prompt: notes are left to the code (repeated notes in #13 and #16);
  4. ingestion: remove the `[nota N]` markers, and check the format of the text the LLM gets for Ley 30220
     art. 45 (#3 drops "48 créditos" with every prompt);
  5. eval: alternatives in `expected_sources` (row 3) and in #15's terms — done.

### Prompts (generalized)

- *"Commit the graded xlsx files. Log the manual totals per configuration and the next improvements in order.
  Separate commits, no push."*
- *"Run improvement N without waiting for my OK: a flag (default unchanged) with its parameter justified by the
  data of the cases it targets; tests; run the full set with the baseline's repeats; an xlsx with empty verdicts
  and a `suggested` column holding my baseline verdict only for identical rows; a per-question table in the log.
  If something fails or needs an important decision, stop and write it in the log."*
- *"I graded the xlsx: totals X/Y/Z. Check them against the file, make the setting the default in code and README,
  fix the eval row the metric got wrong without rerunning, log the result and the metric/manual disagreements.
  Separate commits, show me the diff first, no push."*
- *"Design only, do not implement: propose the prompt for <technique>, run it on question N alone with a script
  outside the repo, give the rank of each missing source per variant, and propose the fusion and its time cost."*
- *"Implement <technique> as proposed: a flag (off by default), the prompt in its own file, tests for the fusion,
  its intermediate output saved in the results xlsx, the full set with `--suggest-from` the current default; report
  changed rows, metrics vs the default and mean time, with attention to <rows>."*
- *"Diagnosis only, outside the repo: enrich every chunk with the local LLM (context + questions a user would ask),
  with no eval vocabulary in the prompt; show me the prompt on 3 chunks and wait for my OK; then build a temporary
  collection and compare retrieval only against the default, with the reranker reading the enriched vs the original
  text."*
- *"After the experiment, write the playbook for this repo: per phase, decisions, errors and fixes, generalized
  prompts, and a checklist."*

---

## 6. Work journal: set v2, day by day

Two days of work with their full prompts, not generalized. They were written in Spanish; this page has their
translation, in the order they were sent, and the [Spanish version](playbook.es.md) has the original text. Commands
and one-line replies ("yes", a single grade) are not listed. The details of each experiment are in section 5 and in
`docs/log.md`.

### Wednesday 2026-12-09 (as planned): writing set v2

**Actual dates:** the plan (`docs/plan-eval-v2.md`) put this part on Wednesday. The draw of the articles was moved up
to Tuesday 2026-12-08; according to git, the template, the questions and their adjustments were done on Thursday
2026-12-10, from 07:42 to 07:57. There are no commits from 2026-12-09.

#### Prompts, in order

1. Template and anti-copy check:

```text
Create eval/questions-v2-draft.csv with the 27 new rows of docs/eval-v2-sorteo.md:
id, type, drawn source(s), question (empty). Do not write questions or answers.
Also add the check from the plan: warn if any question copies 4 or more consecutive
words of the source article. Commit in English, no push.
```

2. Writing the 27 questions:

```text
Write the 27 questions of eval/questions-v2-draft.csv (rows 19–45) from
docs/eval-v2-sorteo.md and the text of each source. Do NOT run the RAG or look at what it retrieves.

Rules:
1. Voice of a Peruvian student or graduate with a real problem, in everyday language
   ("my thesis", "they charge me", "my diploma"). No "according to art. X" and no technical terms
   of the regulation that a student would not use (e.g. "refrendar", "revalidación", "Dirgratu").
2. Avoid the article's vocabulary on purpose: use synonyms or describe the situation.
3. cross_doc (19–27): each part of the question must need a different source of the row;
   if one source is removed, the answer is incomplete.
4. derogated: ask about what the provision said as if it were still in force.
5. validity: do not mention dates or the amendment.
6. out_of_scope (41–44): believable questions on the topic whose fact is NOT in the corpus; respect
   the subtype (a)–(e) of the draw. Row 45: the neighbouring article must seem to answer, without doing so.
7. partial: the regulation covers only one part of what is asked.
8. Run eval.check_questions and rewrite any question with a copy warning.

Show them to me in a table: row | type | question | which source answers each part.
Do not write expected answers. Commit in English, no push, only after my OK.
Note in eval/README.md that the v2 questions were written by an LLM with human review.
```

3. First review:

```text
OK with changes:
- 34: add the Única DCT of RENATI as an alternative source (with /).
- 36: accept Ley arts. 13 and 22 as alternatives.
- 33: it stays; note the limitation in eval-v2-sorteo.md (the corpus does not keep the text).
- 24: leave a note for the expected answer: it must mention the clash UTP art. 31 vs Ley art. 100.
- 35, 36 and 37 (validity): before the commit, tell me in one line per row which amendment or
  validity it tests and what a system using the old version would answer wrong.
  If any of them does not test validity, propose how to rewrite it.
Then commit in English, no push.
```

4. Second review (first half of the message; the other half opens Thursday):

```text
Approved: rewrite 36 (single source Ley art. 13, chosen and not drawn; note it in
eval-v2-sorteo.md), swap the types of 29 and 35, and verify that art. 13.4
in the corpus says that the license does not expire. Leave as an optional pending item in the log comparing
arts. 5 and 8 with the 2015 RNGT. Commit in English, no push.
```

#### Decisions

- **A template with empty questions** (`eval/questions-v2-draft.csv`: id, type, drawn sources, question). It fixes which
  articles are asked about before writing, so nobody picks the ones the system finds easy.
- **Anti-copy check** (`eval/check_questions.py`): it warns when a question repeats 4 or more consecutive words of its
  source. It only warns; it fails only if the source is not in the corpus.
- **An LLM wrote the questions, with human review.** The plan asked the project's author to write them. It changed
  because the author is not a specialist in university law.
  - Cost: the LLM saw the articles while writing, so some vocabulary bias may remain that the check does not detect. It
    is noted in `eval/README.md`.
  - Counterweight: a student's voice, avoiding the regulation's vocabulary on purpose, and not looking at what the RAG
    retrieves.
- **#34 accepts an alternative source:** RENATI's Única Disposición Complementaria Transitoria, in force, covers the same
  case as the repealed chapter.
- **#33 stays, with its limit noted:** the corpus does not keep the text of the repealed provision. The row measures
  whether the system says it is repealed, not whether it explains what it said.

#### Errors and how they were solved

- **#36 did not test validity.** With the drawn art. 15, the old version of the law gave the same answer. Arts. 13 and 22
  were first approved as alternatives; asking what a system with the old version would get wrong showed that this was
  not enough.
  - It was rewritten on the permanent license, with a single source: art. 13 of Ley 30220 (item 13.4, amended by Ley
    32105). It is noted as chosen, not drawn.
- **#29 and #35 had each other's type.** The recitals of RCD 0003-2026 say the amendment adds deadlines (#29), and it was
  not confirmed that the earlier art. 5 said anything different (#35). #29 became `validity` and #35 `sunedu`; the
  totals per type do not change.
- **The 2015 regulation could not be read** to confirm it, because gob.pe blocks automated reading. It is an optional
  pending item in the log.

#### Reusable lessons

- Draw the sources before writing the questions.
- For each validity question, say what the old version would get wrong; if nothing, the question is useless.
- If the writer does not master the topic, let an LLM draft from the source and a person review, and write that down.
- A copy check detects repeated phrases, not vocabulary bias.
- Note which rows were chosen by hand and which came from the draw.

### Thursday 2026-12-10: verification, baseline and experiments

#### Prompts, in order

1. Expected answers, batch 1 (second half of the previous message):

```text
Then, batch 1 (rows 19–31): write the expected answer of each row with the same method
as the 18. Only from the text of the regulations, without running the RAG:
- short expected_answer, expected_sources (alternatives with /) and must_say.
- In 24, mention the clash between UTP art. 31 and Ley art. 100.
- If a question cannot be answered well with its sources, flag it; do not force it.
Show them to me row by row so I can review them with show_source --eval N. No commit until my OK.
```

2. Verdicts of batch 1:

```text
19 B: change the question to "I got my bachelor's degree at UTP in 2010..." (art. 13 is about the
bachelor's degree); the rest stays.
20 B: change the last part of the question to "and who has to sign the diploma?" and
remove "it applies to all universities" from the answer (in the Ley, the government of
art. 62 is that of public ones; UTP is private). Sources: Ley 30220 art. 62 / UTP v13 art. 69.
26: verify that the answer does not claim that art. 69 applies to private universities.
21 A / 22 A / 23 A / 24 A / 25 A / 26 A / 27 A / 28 A / 29 A / 30 A / 31 A
Run check_questions again for the changed questions. Commit in English, no push.
Then go on with batch 2 (rows 32–45), same format.
```

3. Verdicts of batch 2 and freeze:

```text
19: yes, change "mi título" to "mi grado"; 19 and 20 become approved.
32 A / 33 B: must_say only "derogad" (the RCD number is not required) / 34 A /
35 A / 36 A / 37 A / 38 A / 39 A (art. 47 stays required) / 40 A / 41 A / 42 A /
43 A / 44 A / 45 A
Commit batch 2 in English.

Then freeze the set: merge the 45 rows into eval/questions.csv, delete or archive the draft,
run check_questions and the tests, and make the commit "freeze eval set v2 (45 questions)"
BEFORE running the system on the new questions. No push; I do it.
```

4. Report by segment and noise floor:

```text
Yes:
1. Add to eval.run the split v1 (1–18) / v2-nuevas (19–45) / total. Only the report;
   tests and commit in English.
2. Baseline run = run 1 of the noise floor. Then runs 2 and 3, identical
   (same config as exp-diversity + top-8, temp 0, seed 42). All in sequence.
3. Before run 4, show me the prompt reworded neutrally (same meaning,
   other words, no new rules) and wait for my OK.
4. Automatic metrics only, no manual grading (that is tomorrow). Report per run
   and per segment (v1 / v2 / total), and list the rows whose result changes
   between identical runs: that is the noise.
Commit the ungraded results, in English, no push.
```

5. Run with the neutral prompt:

```text
The neutral prompt is approved as is. It goes in a separate file, with the option off by default.
Launch it as run 4 as soon as 1, 2 and 3 finish, in sequence. Commit in English, no push.
At the end: metrics per run and per segment, rows that change between 1-2-3 (noise)
and rows that change in 4 with respect to the three (sensitivity to the prompt).
```

6. Diagnosis by type and by missing source:

```text
Good. Two things, without running anything new:
1. Add to the report of run 1 the table by type (ley, sunedu, utp, cross_doc,
   derogated, validity, out_of_scope, partial), v1 vs v2-nuevas, to tell overfitting
   from difficulty.
2. For the 10 rows that fail because of the search: in which position does the missing source appear
   if you fetch the top-20? (is it close, or does it not even appear?). Diagnosis only, outside the repo.
Note in docs/log.md: the decision rule (≥3 rows), and #21 as a known false negative
of must_say. Commit in English, no push.
```

7. Grading the baseline. First, an image with the corrected grades and this text: "please fix this in my excel." After
   the doubts were reviewed:

```text
Yes: 1 and 3 to ⚠️ (consistency with exp-topk8). Commit the graded Excel and an entry in
docs/log.md with the v2 baseline: v1 16/2/0, v2-nuevas 16/7/4, total 32/9/4. Note the
grading lesson: "not covered" when the fact is there = failure (false negative), and
identical answers = same grade. Commit in English, no push.
```

8. exp-cap:

```text
Experiment exp-cap: cap per document. Step 1, retrieval only (no LLM), outside the repo:
- Compare cap 4 (current), 6 and no cap, all with top-8 and reranker.
- For the 45 rows: source recall per row, which rows gain sources and which lose them.
- Watch #1 and #15 (the cap was adopted because of them) and #30, #33, #40.
Step 2, with my OK: full run of the best variant only if its net gain of
sources is positive. Then I grade by hand only the rows that change.
Rule: it is adopted only with a net gain of ≥3 rows confirmed by hand.
```

9. Closing exp-cap, and exp-extra:

```text
Yes: close exp-cap as not adopted in docs/log.md, with the correction of the noise floor
(the search varies slightly between processes: #22 and #38). Commit in English.

Then exp-extra: current top-8 + up to 2 extra chunks that cap 6 brings in (max. 10),
behind a flag that is off by default.
- Before running, check Ollama's num_ctx and that the longest prompt of the 45 fits
  whole, without truncation. Report the maximum number of tokens.
- Full run of the 45. List the rows whose text or checks change vs base-v2-run1
  and build the xlsx with only those rows for me to grade.
- Note the overfitting risk in the log (the idea came from looking at these 45 rows).
Commit in English, no push.
```

10. Closing exp-extra, and the proposal of the names guard:

```text
I corrected the grading for consistency with the baseline: #1, #3, #19, #29 and #34 stay at ⚠️
(same defect as in base-v2). [I graded #25 and #26.]
Compute the net gain. If it is +2: close exp-extra as "not adopted, promising": its only
loss is #17, which depends on improvement 2 (detecting "not covered" by code).
Log and commit in English, no push.

Then, a proposal of improvement 2 without implementing it: detect by code when the question asks
"what/which X?" and the answer mentions no specific X from the context.
How would you test it without overfitting to #17 (which other rows of the set would trigger it?).
```

11. Questions for the names guard:

```text
Yes, write the 16 as a draft, with the same rules as set v2:
- Student's voice, anti-copy check, without running the RAG or looking at what it retrieves.
- 8 negative: verify by searching the corpus that the fact is NOT there.
- 8 positive: the name is in the corpus; give the source and the expected names.
- Only one-part questions (as we agreed to start with).
- Separate file: eval/questions-names.csv (it does not touch the frozen set v2).
- dev/test split with a fixed seed: 4+4 and 4+4, balanced. Note it in the file.
Show them to me in a table for review. No commit until my OK.
Adoption criterion of the rule: yours (no correct answer deleted, ≥3 of 4 negative test rows
say "not covered", and in the 45 only #17 changes).
```

12. Review of those questions, and implementation:

```text
101 A / 102 B: verify that no private university named in the corpus (e.g. 5th DCF)
appears as associative or non-profit; if one does, rewrite 102 or replace it
with another negative of the same split / 103 A / 104 A / 105 A / 106 A / 107 A / 108 A /
109 A / 110 A with must_say of any 3 names of the 12 (not the 12) / 111 A /
112 A / 113 A / 114 A / 115 A / 116 A.
Approved adjustment: do not count names that are already in the question.
Commit the frozen file. Then implement the rule behind a flag (off),
with tests, and tune it ONLY with the 8 dev rows. Do not run the test rows. Report the dev results and the
regression check on the 45 (only #17 should change). Commits in English, no push.
```

13. Single run of the `test` rows, and full run:

```text
Yes: run the 8 test rows once with --names-guard. After that the rule is not touched.
Report against the criterion: no correct answer deleted and ≥3 of 4 negatives say "not covered".
Note in the log: the test result, that the test was not blind for whoever wrote the questions,
and as pending the case "correct descriptive answer without names" (limit 1).

If it passes: full run of the 45 with exp-extra + --names-guard. List the rows that
change vs base-v2-run1 and build the xlsx with only those rows for grading.
If it does not pass: do not adopt; any widening of the pattern will need new test questions.
Commits in English, no push.
```

14. Adoption:

```text
I confirm the 22 suggested grades; copy them to verdict and close the grading.
Decision: exp-extra and --names-guard are adopted as the new defaults, because
they meet the decision rule fixed beforehand (net +3, 0 losses).
In docs/log.md: the result 35/8/2, the overfitting warning (both ideas came from
these 45 rows; gain exactly at the minimum) and the pending confirmation: 12–15 new
questions, including the case "correct descriptive answer without names" and the ways of
asking for names that it misses (#106, #110).
Update the playbook (en/es). Run the full suite. Commits in English, no push.
```

15. Blind set, first request. The session that had tuned the rule did not carry it out, because it already knew the
    rule's weak spots, and proposed an isolated folder:

```text
Isolated task. Read ONLY data/ (the corpus of chunks) and show_source. Do NOT read eval/, docs/,
prompts/, the code of answer/ or the git history: you must not know how the
system works or how it is evaluated.

Write 15 questions that a Peruvian student or graduate would ask about degrees, titles,
theses and universities, in everyday language, without copying phrases from the regulations:
- 5 that are answered with a single article.
- 3 that need to combine 2 different documents.
- 4 whose fact is NOT in the corpus (verify it by searching), of which 2 ask for names
  ("what/which universities…", "list of…") and 2 ask for something else.
- 3 where the correct answer is a description, even though the question asks "which
  universities…?" (e.g. a kind of university, not specific names).
Use varied ways of asking. Deliver a table: question | type | source(s) or "not there".
Save it in a new file eval/blind-draft.md. Do not commit.
```

16. Blind set, isolated folder. The assignment the other session read (`TAREA.md`) adapts the previous prompt:

```text
Yes, create D:\tmp\preguntas-ciegas\ with chunks.jsonl and TAREA.md. Note the limit in the log
(the assignment steers towards the "descriptive answer" case).
When you bring the draft: anti-copy, sources and verification of the "not there" ones; point out
errors without rewriting.
```

17. Review of the draft:

```text
It finished. Bring D:\tmp\preguntas-ciegas\blind-draft.md to eval/blind-draft.md and do your
review (anti-copy, sources, "not there" verified, descriptive ones without specific names).
Point out errors without rewriting. Mark overlaps with set v2 (e.g. duplicate of the diploma = #43).
Note in the log the clues the writer reported: the folder name, the fields of
chunks.jsonl and the eval-driven-rag skill in its environment (it did not open it).
```

18. Replacements. After "I approve all three. Give me the exact message for the isolated session.", this was the
    message for that session (written by the assistant):

```text
I need to replace two questions of your table: the fourth (the surname misspelled at Sunedu) and the ninth (the
universities left without a license).

Write a new question for each, of the same type as the original:
- Replacement of the fourth: it is answered with a single article.
- Replacement of the ninth: it asks for names and the fact is not in chunks.jsonl (verify it by searching).

Each one must deal with a topic different from those of your 15 questions. The rules of TAREA.md still apply: everyday
language, no phrases copied from the regulations, and reading only chunks.jsonl.

Do not change blind-draft.md. Save the two rows in a new file, blind-draft-2.md, with the same table:
question | type | source(s) or "not there".
```

19. Building the blind set:

```text
It finished. Bring blind-draft-2.md: the 2 replace #4 and #9. Do your review
(anti-copy, source, "not there" verified). If they pass: build the blind set of 15
(eval/questions-blind.csv), write the expected answers only from the regulations (#14 with
both answers accepted) and show them to me for A/B/C. Mark the overlaps with set v2.
No commit until my OK. Do not run the system.
```

20. Verdicts, criterion and freeze:

```text
201 B: keep "the Estatuto may provide for it from the third time" only if it is literally in
art. 102; if not, remove it. / 202 A / 203 A / 204 A / 205 A / 206 A / 207 A / 208 A /
209 A / 210 A / 211 A / 212 A / 213 A / 214 A / 215 A
Criterion approved, written in the file and in the log BEFORE running: it is for confirmation
(not getting worse), not for adoption.
Freeze the set with a commit in English. Do not run it today: the single run is tomorrow.
```

#### Decisions

- **Expected answers only from the regulations**, without running the RAG, verified with A/B/C in two batches (19–31 and
  32–45).
- **Set v2 frozen before the system saw the new rows** (`582c0da`). From then on only errors against the regulation are
  fixed; a row is never rewritten because the system fails.
- **Separate report: `v1` (1–18), `v2-nuevas` (19–45, the new rows) and total.** The system was tuned looking at `v1`.
  Automatic checks of the baseline: 15/18, 14/27 and 29/45.
- **Noise floor before the experiments.**
  - Three identical runs: 0 of 45 rows change. With the neutral prompt the text changes in 25 of 45, but only one row
    changes its result.
  - It means that a difference of 1 row may be wording alone. That is why the rule asks for a net gain of 3 rows or more,
    confirmed by hand.
- **Diagnose before proposing.** 12 sources were missing in 10 rows:
  - cap: 3 were left out by the limit per document;
  - near: 4 were ranked between 9 and 20;
  - far: 1 was ranked 27 and 4 were outside the 50 candidates.
  - The mix of types does not explain the drop: with `v1`'s rates per type about 22 of 27 were expected, and 14 came out.
- **Baseline graded by hand: 32/9/4** (✅/⚠️/❌). It is the reference for the experiments.
- **exp-cap, rejected:** 45 of 59 sources with cap 4, with cap 6 and with no cap. It was rejected without spending an LLM
  run.
- **exp-extra, not adopted but promising:** 34/8/3, net +2. It adds chunks without removing any; its only loss is #17.
- **Names guard, with its own set:** 16 questions, 8 `dev` for tuning and 8 `test` for a single run, because only #17
  triggers it in the 45. Dev 8/8 and test 8/8.
- **Joint adoption: 35/8/2**, net +3 and 0 losses. It meets the rule fixed beforehand.
  - Warning: both ideas came from looking at these 45 rows and the gain is exactly the minimum. It still has to be
    confirmed.
- **Blind set of 15 questions** (`eval/questions-blind.csv`), written in an isolated session that only had the corpus.
  - The criterion was fixed before running and is for confirmation (not getting worse), not for adoption: the names guard
    is turned off if it deletes one correct answer; the extra chunks stay if they do not lose more rows than they gain.
  - At the end of the day it is frozen and has not been run.

#### Errors and how they were solved

- **Rows corrected in the verification:**
  - #19: it said "I got my title", but its article is about the bachelor's degree; the question was changed;
  - #20: the last part now asks who signs the diploma, and the claim that the article applies to all universities was
    removed from the answer;
  - #33: `must_say` required the number of the resolution, which is not mandatory; only `derogad` remains.
- **False negatives graded ✅.** "The documents do not cover it" sounds prudent, but it is a failure if the fact is in the
  corpus. It was corrected in a second pass against the expected answer: ❌ if it denies everything, ⚠️ if it denies one
  part.
- **Different grades for identical answers.** #1 and #3 went back to ⚠️, as in the previous run.
- **The exp-extra corrections were not in the saved Excel.** The grades stated in the message were applied, and the two
  empty rows (#25 and #26) were asked about before the commit.
- **The noise floor is not always 0.** exp-cap showed that the search varies slightly between processes (#22 and #38
  changed 1 of 8 chunks). It was corrected in the log; the cause was not investigated.
- **Two blind questions almost repeated rows of set v2** (#4 with #5, #9 with #17). The isolated session wrote the
  replacements (204 and 209) without being told why.
- **#14 of the blind draft had two defensible answers.** Both are accepted (row 214), without rewriting it.

#### Limits still open

- The names guard did not act on any `test` row: the test showed that it does no harm, not that it helps. Whoever tuned
  it also wrote those questions.
- The blind set is not fully blind: the assignment steers towards descriptive answers, the expected answers were written
  by the session that tuned the system, and 6 rows resemble others already used (results will be reported with and
  without them).

#### Reusable lessons

- Freeze the set with a commit before the first run.
- Always separate the questions used to tune the system from those it never saw.
- Measure the noise and fix the minimum gain before the first experiment.
- Locate where each source is lost (cap, near, far) before choosing the improvement.
- Test retrieval alone first: it is cheap and can reject the idea without using the LLM.
- Count sources as well as mean recall, which can rise without retrieving a single extra one.
- Adding context at the end is safer than replacing the context that already works.
- Check that the longest prompt fits in the window before adding context.
- Grade against the expected answer, not by how reasonable it sounds.
- Give identical answers the same grade, across runs too.
- Open the graded file and count the grades before the commit.
- If only one row triggers a rule, create a dedicated set with `dev` and `test`.
- A test in which the rule does not act only proves that it does no harm.
- An improvement that came from looking at the set is confirmed with new questions.
- Whoever tunes a rule does not write the questions that test it.
- Isolate the writer in a separate folder: a new session in the same repo still sees clues.
- Write the decision criterion before seeing the results, and say whether it is for adopting or for confirming.

---

## 7. 11/12 - enrichment v2 + blind run

### Context prompt of `exp-enrich-v2`

Rejected (see section 5 and `docs/log.md`). File: `prompts/context_es.txt`, exact text:

```text
Vas a situar un fragmento de una norma universitaria peruana dentro de su documento, para mejorar la búsqueda.

NORMA: {documento}
NOMBRE CORTO: {nombre_corto}
EMISOR: {emisor}

FRAGMENTO:
"""
{fragmento}
"""

Escribe como máximo 2 frases en español que digan qué norma es, qué artículo o sección es y de qué trata el fragmento.
Empieza con el nombre corto de la norma y el artículo o sección, seguidos de dos puntos (por ejemplo: "Reglamento RENATI, art. 8: ...").
Usa solo lo que dice el fragmento; no agregues datos que no estén en él.
Responde solo con las frases, sin comillas, viñetas ni encabezados.
```

- **Model:** `gemma4:26b` in Ollama, called by `ingest/enrich.py`, one chunk at a time in a single process.
- **Parameters:** temperature 0, seed 42, `num_predict` 120 (80 cut 9 of 331 contexts mid-sentence), `think` off.
- **Input:** title (`{documento}`), short name (`{nombre_corto}`) and issuer (`{emisor}`) of the document, from
  `ingest/sources.py`, plus the chunk text (`{fragmento}`). Nothing from the eval set.

### Blind run: rules as applied

- **Frozen configuration:** commit `579688b` with a clean tree; no code or prompt changed before or during the runs.
  `gemma4:26b`, temperature 0, seed 42, reranker, top-8, max 4 chunks per document, `ENRICH_V2` off.
- **One run per configuration**, in sequence, single process, no parallel requests to Ollama, `--repeats 0` (each
  question generated once): previous (`--extra-cap 0 --no-names-guard`) and current (`EXTRA_CAP` 6 + `NAMES_GUARD`).
- **Manual grade** (✅ / ⚠️ / ❌) in the xlsx, previous run first; the current run keeps the model's text before the
  names guard (`raw`), graded apart for the rows the guard replaced.
- **Same answer, same grade:** `eval.pair_verdicts` marks the rows identical to the previous run
  (`igual_a_anterior`), puts the different ones first and copies the grade to the identical ones (10 of 15).
- **Overlap:** the result is reported in total and without the 6 rows with high or medium overlap with other sets
  (#202, #205, #207, #211, #213, #215).
- **No fixes from its failures:** the blind set only confirms or switches off; nothing is tuned by looking at it,
  and its questions and criterion do not change after the run.

### The two frozen criteria and their result

| Run | Total (15) | Without overlap (9) |
|---|---|---|
| Previous (no extra chunks, no names guard) | 13 ✅ / 1 ⚠️ / 1 ❌ | 7 / 1 / 1 |
| Current, before the names guard | 13 / 1 / 1 | 7 / 1 / 1 |
| Current | 12 / 1 / 2 | 6 / 1 / 2 |

- **Extra chunks stay if they lose no more rows than they win** (previous vs current before the guard): they
  changed the text of #201, #206, #207, #208 and #214 and no grade; 0 won, 0 lost → **kept** (`EXTRA_CAP = 6`).
- **Names guard is switched off if it deletes a single correct answer:** it replaced #214 with "not covered" while
  the model's text was ✅ → **switched off** (`NAMES_GUARD = False`, `eval.run --names-guard` turns it on).
- Retrieval (sources in top-8): blind 13/14 (93 %), dev set 45/59 (76 %); the extra chunks brought no expected
  source. Resulting defaults: those of `exp-extra` (34 ✅ / 8 ⚠️ / 3 ❌ on set v2).

### Pending

- **#204** (taking a break from studies): the question does not use the regulatory term "reserva de matrícula";
  Ley 30220 art. 100 is not retrieved in either configuration (❌).
- **#208** (embargoed thesis): the answer does not say that the metadata stay visible during the embargo (⚠️).
- **The next tuning needs a new blind set:** this one is spent. A change made after reading its failures can no
  longer be confirmed on it.

## Checklist: next RAG

1. **Pick one topic** with a normative hierarchy, an amending act and a superseded trap document. Use public
   sources and avoid scans.
2. **Inventory the sources** (link, version date, validity, license). Verify each file's content against its
   claimed version. Keep the PDFs out of git.
3. **Write one ingestion spec per document:** body box, drop patterns, page range, end marker, number of columns.
4. **Look at real pages** before writing rules: columns (measure the gutter), headers and footers, margins,
   superscripts (measure the font sizes), hyphenation, quotes and numerals at line starts.
5. **Chunk by the unit that is cited.** Keep notes inside their unit, index repealed text with `in_force=false`
   and a note, and resolve dates into factual notes in the answer language. Count tokens with the embedder's
   tokenizer.
6. **Write a chunk report** with counts, coverage, length outliers, junk and layout leaks. Hold it at 100 % / 0 / 0
   and rerun it after every change.
7. **Index while storing the model name and dimension.** Reindex whenever the model changes.
8. **Use two-stage retrieval** with a switch for the reranker. Use fp16 and release the GPU cache if the LLM
   shares the GPU, and time every stage.
9. **Write a prompt** with scope and validity per chunk and fixed coverage phrases. Citations, notes and the
   disclaimer are built by code. Keep the raw LLM text.
10. **Build the eval set by type** and verify every row by hand against the source text before using it.
11. **Write the comparator rules** (normalization, word start, numerals both ways, alternatives, disclaimer
    excluded, full vs LLM-only) and test them on the real rows.
12. **Run the baseline** in each configuration. Repeat the failures in the same configuration, export an xlsx
    with empty verdicts, grade it by hand, then commit the graded files.
13. **Run one improvement at a time** behind a flag, chosen on data, against the same set. Pre-fill verdicts only
    for identical rows, grade the rest, and adopt only on approval. Set the minimum gain beforehand, above the
    noise floor, and confirm on new questions any idea that came from the set itself.
14. **Log every step:** cause, rule, affected chunks, figures.
