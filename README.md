# Folio | RAG PDF Chatbot

Search several PDFs in a private Streamlit session and inspect page-level evidence. With a Mistral key, ask natural-language questions and receive streamed answers with numbered citations. Without a key, search by keyword and read matching passages locally.

## Quick start

Use Python 3.13 (tested on Windows with 3.13.5). From the repository root:

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS/Linux instead: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the sidebar, select PDFs, then click **Index files**. Expand Sources to verify each claim. New conversation retains the index. Adding or removing a document clears chat to prevent stale citations. Changing modes clears both. History retains 20 turns. The optional follow-up checkbox includes up to two recent exchanges (160 question and 220 answer characters per turn) in retrieval and generation.

For remote answers, copy .env.example to .env, set MISTRAL_API_KEY and restart. Environment variables take precedence. A configured key enables remote mode by default. Switch it off before importing sensitive documents. Never commit secrets.

| Variable | Default | Meaning |
|---|---|---|
| EMBED_MODEL | mistral-embed | Embeddings for both passages and questions |
| CHAT_MODEL | mistral-large-latest | Generation, capped at 600 output tokens |
| CHUNK_SIZE | 1000 | Characters per passage, 300–1600 |
| OVERLAP | 120 | Characters shared before trimming, 0 to one third of size |
| TOP_K | 3 | Maximum distinct excerpts, 1–6 |

## Architecture

```mermaid
flowchart LR
  A[Streamlit form] --> B[Session SHA-256 lookup]
  B -->|new| C[pypdf page extraction]
  C --> D[Boundary-aware splitting]
  D -->|remote| E[Mistral batch embeddings]
  E --> F[Session NumPy index]
  Q[Question] --> G[Query embedding]
  G --> F
  F --> H[Cosine top k]
  H --> I[Streamed chat and citation checks]
  D -->|local| J[BM25]
  Q --> J
  J --> K[Page excerpts]
  I --> K
```

- **app.py** owns UI state and timings. **config.py** validates retrieval settings and defines limits.
- **documents.py** reads bytes in memory, rejects invalid or encrypted files and counts textless pages. Splitting stays within each page and prefers paragraphs, lines, sentences and words.
- **index.py** publishes complete documents only. SHA-256 skips identical files even after renaming. Different contents under an existing name require a rename. Identical passages within an import share an embedding. Duplicate search results show only one occurrence.
- **provider.py** separates Encoder and Generator protocols. HTTPX batches up to 16 inputs per [embedding request](https://docs.mistral.ai/api/endpoint/embeddings) and consumes [chat streams](https://docs.mistral.ai/inference/conversations/chat-completion). One query embedding and at most one chat request per turn. No automatic retries.
- **rag.py** separates system instructions from untrusted JSON evidence. Empty retrieval and explicit UNKNOWN yield an insufficient-information message. Each factual line must end with valid excerpt IDs and its numbers must appear in those excerpts. Failed validation or incomplete streaming discards the draft. This cannot prove entailment.

## Decisions and baseline audit

At 94f80f1, app.py rewrote the PDF on each rerun, with cleanup only on success. rag.py appended to a shared persistent Chroma directory without stable IDs or session filtering. RetrievalQA requested sources and discarded them. No upload limits, recovery path, history, tests or CI. Four LangChain packages were pinned to early releases while Chroma, Streamlit and pypdf floated. No specific version conflict was established.

For ten PDFs and 1,500 passages per session, exact cosine scoring avoids a shared database, approximate search tuning and persistent cleanup. Float32 storage costs 4 × dimensions × passages bytes plus text, temporary arrays and runtime overhead. Search is linear. Restore a tenant-scoped database if persistence or scale becomes necessary. Direct HTTP removes orchestration dependencies and exposes batching and streaming explicitly.

Mistral preserves the existing multilingual workflow and avoids running a model server. Latency, prices, language quality and available context depend on the selected models and account. Character caps bound prompt growth but do not guarantee token limits. A local multilingual encoder and local generator could improve confidentiality at the cost of model downloads, hardware and deployment work. Local keyword mode requires neither model. Evaluate hybrid fusion for rare identifiers and reranking for ambiguous questions on a larger labeled corpus before adding latency.

## Offline evaluation

```bash
python -m pip install pytest==8.3.4
python -m pytest -q
python benchmark.py
python evaluate.py
```

49 tests passed locally in 5.11 s, including Streamlit AppTest and simulated HTTP responses. GitHub Actions runs the suite on Python 3.13. Direct dependencies are pinned, transitive versions may vary.

Windows, Python 3.13.5, 100 repetitions per operation, median milliseconds. Two tiny generated PDFs, four pages total. Timings are independent and exclude UI, network and model inference.

| Local operation | ms |
|---|---:|
| Extract and split both files | 1.382 |
| Build fresh keyword library including extraction | 1.694 |
| Resubmit both files to existing library | 0.0034 |
| Search Atlas budget, k=3 | 0.0132 |

Keyword retrieval found the expected page and answer string for 4/4 literal questions at k=1, 3 and 4. This easy set cannot establish semantic quality. Kept k=3 for multi-passage questions with a default ceiling of 3,000 excerpt characters. On a repeated 10,000-character fixture using the new splitter:

| Size / overlap | Passages | Total trimmed characters |
|---|---:|---:|
| 600 / 120 | 21 | 12,359 |
| 1000 / 200 | 13 | 12,387 |
| 1000 / 120 | 12 | 11,297 |
| 1400 / 120 | 8 | 10,825 |

The default keeps the original passage size while reducing repeated text. Larger passages consume more context per hit. These are configuration comparisons only. The original import failed locally because langchain_community was absent. No live API, original end-to-end timing, generation quality, memory peak or cost comparison was measured.

For an authorized comparison, use isolated environments at 94f80f1 and this branch, the same single synthetic PDF, model IDs and questions. Start each trial with an empty index. Record initial import, repeated interactions, API calls, tokens, retrieval and generation times separately. Compare median and p95 across repeated trials and manually grade expected facts, citation support and refusal on missing facts. Include paraphrases, multilingual queries and adversarial passages.

## Reliability review

See [evaluation and engineering report](EVALUATION.md) for the bilingual benchmark, scalability, threat model, alternative providers and remaining validation. Local search is BM25 without semantic inference. The remote path uses exact cosine search. The form submission sends document text when Mistral mode is enabled. Account charges depend on provider pricing, input volume and generated tokens.

Optional live evaluation requires a configured key and **explicit paid opt-in** via `python live_eval.py --allow-paid-mistral`. This sends synthetic documents and 16 questions to Mistral and prints retrieval and generation timings for manual review. It is excluded from CI. No local models, OCR engines or additional packages are needed for the offline suite.

## Privacy and limits

Local means the Streamlit host. Remote mode sends extracted text for embedding and queries, optional recent question and answer snippets and selected excerpts to Mistral. Provider charges and retention policies may apply. Clearing the library drops application references and cannot retract provider requests. No application-managed temporary PDF or persistent vector store. Existing legacy chroma_db directories are ignored and left untouched.

10 MiB and 300 pages per file. Strict parsing can reject recoverable PDFs. Textless pages may be scans or blank. Run OCR externally before uploading. Tables and reading order may degrade. Positive cosine scores can still be irrelevant. Prompt injection and hallucinations remain possible. Local search uses BM25 with a small English/French stop list.

Designed for trusted small-scale use. Upload limits cannot bound decompression or parser resource use. Before public deployment isolate parsing with CPU and memory limits, add authentication, request quotas and monitoring, review dependencies and verify provider access. Session state is volatile. Reloading may require a new import.
