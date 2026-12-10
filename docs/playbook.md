# Playbook: a local RAG over legal regulations

[Versión en español](playbook.es.md)

How this repo was built, phase by phase: the decisions and why, the errors and their fixes, and the working
prompts that drove each step, generalized so they can be reused on another RAG. Figures come from
`docs/log.md` (Spanish); question numbers (#N) refer to `eval/questions.csv`.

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
  2. prompt rules on top-8 (above) — tried, rejected; "not covered" by code for #17 — done, adopted. Pending: 12–15
     new questions to confirm both 2026-12-10 defaults, with correct answers that describe without naming (the guard
     would delete them) and the ways of asking for names it misses (#106, #110);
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
