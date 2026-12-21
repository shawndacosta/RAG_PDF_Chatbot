# Folio reliability review · PR #1

## Scope and reproducibility

Baseline ed310b8. Run the README test commands from the repository root. Windows, Python 3.13.5, 49 tests passed in 5.11 s. pip check reported no broken requirements in the installed environment. All measurements below are offline. No API requests, paid inference, real user files or downloaded models. Hardware, interpreter and allocator affect timings.

## Retrieval experiment

evaluate.py generates 53 single-passage pages in four PDFs (2, 5, 6 and 40 pages). The English and French fixtures include repetitive distractors, conflicting budgets, paraphrases and comparisons. Twelve queries have predeclared sets of relevant (filename, page) pairs. Four additional negative queries have no answer. Labels are intentionally narrow and do not exhaust translations or every plausible interpretation.

The baseline reproduces the previous word intersection and original stop words. The candidate combines cached token counts, expanded stop words and BM25 (k1 1.2, b 0.75). This comparison does not isolate the effect of the scoring formula. Macro Recall@K averages the fraction of labeled pages found per question. MRR@K averages reciprocal rank of the first matching page, scoring misses zero.

| Method | Recall@1 / 3 / 5 | MRR@1 / 3 / 5 | Empty on negatives |
|---|---|---|---|
| Intersection | .625 / .833 / .833 | .750 / .778 / .778 | 2/4 |
| BM25 | .667 / .833 / .917 | .833 / .875 / .875 | 2/4 |

First query repeated 100 times, median / nearest-rank p95 in ms: intersection 0.687 / 1.160, BM25 0.136 / 0.351. The candidate pays tokenization and storage costs during ingestion. The four-page benchmark in README is a separate workload. These small fixtures are development data, not a held-out evaluation.

Keep three passages by default. Five improved local recall but did not change MRR and could increase remote context. Both paths drop nonpositive scores and collapse whitespace-equivalent excerpts. A partial subject match still retrieves unrelated facts. Near duplicates can crowd out evidence and identical quotes from different documents show one location. There is no calibrated semantic rejection threshold. A relative cutoff can remove the second side of a comparison. RRF could combine BM25 and cosine ranks without aligning scales, but requires both indexes and real semantic relevance judgments. Defer fusion, adaptive cutoffs and cross-encoder reranking until a held-out comparison justifies their latency and memory. No semantic gain is claimed.

## Scale

Synthetic pages contain a unique identifier and repeated short text. One page per passage, up to 300 pages per file and five files. Median extraction plus splitting and full build each use five independent runs, so durations cannot be subtracted reliably. Build includes parsing. Search uses 100 runs. Vector tests use generated float32 arrays with 1,024 dimensions including synthetic query generation. They measure computation only and have no relevance meaning. Memory is current / peak traced allocations during a separate build, excluding prebuilt PDF bytes and any untracked native allocations. It is not process RSS or a concurrency budget.

| Passages | Parse ms | Mode | Build ms | Search median / p95 ms | Traced MiB |
|---:|---:|---|---:|---:|---:|
|30|15.86|BM25|15.34|0.062 / 0.069|0.47 / 0.47|
|30|15.86|Synthetic vectors|22.08|0.058 / 0.184|0.61 / 0.76|
|300|168.67|BM25|179.82|0.524 / 1.153|1.92 / 2.56|
|300|168.67|Synthetic vectors|171.22|0.176 / 0.358|3.59 / 4.85|
|1500|893.42|BM25|984.15|2.752 / 4.329|9.73 / 10.15|
|1500|893.42|Synthetic vectors|938.10|0.853 / 1.413|11.32 / 12.58|

Retain limits. Dense pages, decompression, concurrent sessions and HTTP JSON arrays can cost far more. Exact search was practical on this fixture. A database would add operational complexity. Retain volatile indexes until authenticated storage exists. A future opt-in cache should authorize owner access on every operation, partition by tenant, document hash, parser, chunk settings and pinned model revision, encrypt stored data, enforce expiry and delete all derived records. A content hash alone is not authorization. Model aliases can drift even under the same name.

## Reliability findings and changes

- Previously a terminal marker could accept a truncated answer. The [Mistral chat endpoint](https://docs.mistral.ai/api/endpoint/chat) uses SSE and a DONE sentinel. Require text, normal stop and sentinel. Handle comments, multiline events and usage-only frames. Fail closed on non-text deltas, premature EOF, unexpected finish reasons or malformed data. Unsupported formats may discard usable responses. Timeouts are per network operation. No automatic retry or double billing from retries.
- Previous embedding validation allowed numeric strings and incompatible document widths. Check batch indexes, numeric types, shape, finite nonzero norms and dimensions before publishing. Changing the configured embedding model clears session data on reconfiguration. Restart after editing environment settings.
- Prior answers could cite a valid ID for an unrelated number. Enforce line citations and match literal numbers to cited text. Labels for provisional output and cited passages distinguish drafts from retained answers. Formatting changes, dates, lists and calculated results may cause false rejection. Matching numbers can still be attributed to the wrong entity. Never rely on this as a factual guarantee.
- Recent context now includes two bounded question/answer pairs when enabled. It can bias retrieval. Conflict, clarification, insufficient evidence and injection handling rely partly on model behavior. Mock tests check prompt boundaries and validation, not real model obedience.
- Tests cover a 301-page rejection, empty and mixed textless pages, encryption, broken files, accented Latin text and a positioned two-column table fixture. Only token presence was checked for layout. No proof of reading order, cell associations, image-only scan recognition or non-Latin accuracy. Keep page-local extraction. For future Windows OCR, [Tesseract](https://tesseract-ocr.github.io/tessdoc/Downloads) requires a binary, language data and PDF rasterization. Compare French and English character error rates and latency against manual transcripts before adding opt-in OCR on textless pages. No OCR benchmark was run.

## Alternatives and next validation

Mistral remains the default configured provider via HTTPX. No quality, pricing or speed advantage over another provider was established. Verify current alias availability, context and pricing before enabling. The [Large 3 card](https://docs.mistral.ai/models/model-cards/mistral-large-3-25-12) illustrates why a versioned model lifecycle matters. Do not equate an alias with a fixed revision.

For optional private multilingual retrieval, [multilingual-e5-small](https://huggingface.co/intfloat/multilingual-e5-small) is a candidate with 384-dimensional outputs, a 512-token input limit and query/passage prefixes. Proposed integration only: separate query and passage methods, optional sentence-transformers installation, explicit local model path, offline loading, token-aware chunks and a separate index namespace. CPU inference avoids API charges but adds weights, RAM, installation and startup time. Sending resulting excerpts to cloud chat would still disclose content. For fully local generation, evaluate a small quantized multilingual instruct model via a local runtime. Measure available RAM, actual context, tokens per second, French accuracy and citation fidelity on target hardware. Larger context increases memory demand. A smaller hosted Mistral model can reuse the same adapter but requires a paid quality and cost comparison.

Before release, run live_eval.py only after cost approval. Log model versions, API usage, failures, latency and source matches. Manually score each claim against its cited passage, contradictions, ambiguous follow-ups and negative questions. Add adversarial PDFs, unseen bilingual queries, concurrent sessions and a browser review on desktop and mobile. No real generation latency or model accuracy has been measured.
