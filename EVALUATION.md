# Folio · verification notes

## Offline results

Windows, Python 3.13.5. 51 pytest cases passed in 5.69 seconds. pip check reported no broken requirements. A headless Streamlit server returned ok at /_stcore/health. AppTest checks missing-key behavior, chat, follow-ups, document removal and failure recovery.

The HTTP simulations cover request batching, separate question and document prefixes, malformed vectors, HTTP errors, interruptions, blocked prompts, truncated generation, hidden thought parts and successful streaming. The synthetic end-to-end test exercises PDF extraction through a cited answer with mocked HTTP responses. The fixed fixture vectors encode expected relationships by design and cannot measure semantic quality.

## Reproduce with python benchmark.py

The benchmark uses synthetic 768-dimensional float32 vectors, short one-passage pages and up to five PDFs. Build is a single timed run per size including parsing and simulated embeddings. Retrieval includes synthetic query generation and cosine ranking over 100 iterations. p95 uses nearest rank.

| Passages | Build (s) | Median retrieval (ms) | p95 (ms) |
|---:|---:|---:|---:|
|30|0.062|0.047|0.064|
|300|0.089|0.139|0.178|
|1500|0.485|0.601|0.870|

No Gemini calls were made. These measurements exclude real inference and network time. No claim is made about live quality, latency, cost or quota availability.

## Implementation and review

The SHA-256 index skips identical uploads before extraction. A file is published only after all vector batches validate. Up to 16 distinct texts per [batch](https://ai.google.dev/api/embeddings), one request item per passage to avoid aggregation. Repeated passages in one file reuse their embedding. Search normally makes one query embedding request followed by at most one [streaming generation](https://ai.google.dev/api/generate-content) request. Retrieval filters nonpositive scores and whitespace-equivalent duplicates. Identical quotes may show only one source.

Drafts remain provisional until a normal STOP and citation checks. Each factual line must end with valid excerpt IDs. Literal numbers must occur in those excerpts. Formatting differences can reject correct answers, and matching figures may still refer to the wrong entity. Treat injection resistance, conflicting evidence and factual accuracy as open review items. History retains 20 turns, with optional context limited to two turns of 160 question and 220 answer characters each.

Run the explicit live smoke test in README before relying on the integration. Manually check French and English paraphrases, unrelated questions, contradictory PDFs and source attribution. The smoke test alone does not establish reliability on real documents.
