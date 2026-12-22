# 📄 RAG PDF Chatbot

## Project Overview

**Folio** lets you ask questions across PDFs and check the page behind each claim. It retrieves passages from your documents, sends them to Google Gemini and streams an answer with numbered citations.

[See the eight live tests](docs/EVALUATION.md#final-live-campaign) · [Review the architecture](#architecture)

## 🚀 Run the Project

```bash
git clone https://github.com/shawndacosta/RAG_PDF_Chatbot.git
cd RAG_PDF_Chatbot
```

Run all commands from the repository root with Python 3.13. The requirements file installs the folio package in editable mode. Repeat the installation when upgrading from the previous layout.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On macOS or Linux activate with `source .venv/bin/activate`. Create a [Google AI Studio key](https://aistudio.google.com/apikey). Create or edit the ignored file `.env` next to app.py:

```dotenv
GEMINI_API_KEY=your_key_here
```

Replace the placeholder. Environment variables override the file. Restart after edits. Never commit or share the key.

```bash
python -m streamlit run app.py
```

## 🛠️ Tech Stack

| Component | Role |
|---|---|
| Python 3.13 and Streamlit | Document library, session state and chat |
| pypdf | Text extraction with physical page numbers |
| Gemini Embedding 2 and NumPy | 768-dimensional vectors and cosine search |
| Gemini 3.5 Flash-Lite and HTTPX | Streamed answers through the Gemini REST API |
| pytest and GitHub Actions | Offline regression tests |

## 📑 Table of Contents

1. [How it Works](#how)
2. [Architecture](#architecture)
3. [Interface](#interface)
4. [Conclusion](#conclusion)

<a id="how"></a>
## I. How it Works 🔍

1. Select one or more text PDFs. A SHA-256 check skips identical uploads before extraction.
2. Folio splits each page into overlapping passages and retains the filename and page number.
3. Gemini embeds distinct passages in batches. NumPy stores normalized vectors in the current session.
4. Folio embeds the question and retrieves up to three distinct passages by default.
5. Gemini streams an answer. Folio checks citation IDs and literal numbers before saving the turn. Open the sources to verify meaning and context.

<a id="architecture"></a>
## II. Architecture 🏗️

```mermaid
flowchart LR
  A[PDF] --> B[SHA-256 and pypdf]
  B --> C[Page-aware chunks]
  C --> D[Gemini embeddings]
  D --> E[Session NumPy matrix]
  Q[Question] --> F[Gemini query embedding]
  E --> G[Cosine top k]
  F --> G
  G --> H[Gemini streamed answer]
  H --> I[Citation checks and page excerpts]
```

| Path | Responsibility |
|---|---|
| [app.py](app.py) | Streamlit interface and session state |
| [src/folio/](src/folio/) | Configuration, extraction, vector search, Gemini adapter and answer validation |
| [tests/](tests/) | Offline tests and Streamlit checks |
| [scripts/](scripts/) | Synthetic benchmark and optional live Gemini smoke test |
| [docs/](docs/) | Technical evaluation and historical results |

### Models, privacy and configuration

- [gemini-embedding-2](https://ai.google.dev/gemini-api/docs/embeddings) uses separate question and passage instructions, with 768 dimensions to limit memory.
- [gemini-3.5-flash-lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) is a stable lightweight model for short grounded answers. This choice has not been benchmarked against other generators.
- Google lists standard text requests for both models on its [free tier](https://ai.google.dev/gemini-api/docs/pricing). Check [project quotas](https://ai.google.dev/gemini-api/docs/rate-limits), availability and billing before use. Paid projects may incur charges. Google may use free-tier data for product improvement. Avoid confidential documents.

Indexing sends extracted text to Google. Asking sends the query for embedding, then the question and retrieved excerpts for generation. Optional follow-ups add the latest eligible question to retrieval. Generation can see two recent exchanges without old citation IDs. Clarifications and abstentions are excluded. Fallback messages use a French/English language heuristic. PDF bytes stay on the Streamlit host. Documents and vectors are held in session memory without a persistent index.

Optional .env overrides: GEMINI_EMBED_MODEL and GEMINI_CHAT_MODEL accept bare compatible model IDs. The encoder must support batchEmbedContents, 768 dimensions and the same input formatting. CHUNK_SIZE defaults to 1000 characters (300–1600), OVERLAP to 120 (0 to one third of size), TOP_K to 3 (1–6).

<a id="interface"></a>
## III. Interface 🖥️

Open http://localhost:8501, select text PDFs in Library and click **Index files**. Ask a question and expand **Sources** to verify the cited pages. New conversation retains the index. Adding or removing a document resets chat. A new browser session needs a new import.

Enable **Use last two exchanges for follow-ups** to refer to an earlier answer. For example, ask how two profiles differ, then ask how to close the gap between them.

<a id="conclusion"></a>
## IV. Conclusion ✔️

**8/8 passed in one uninterrupted live Gemini run** on [5d0891b](https://github.com/shawndacosta/RAG_PDF_Chatbot/commit/5d0891b). Eight French questions tested two English NIST publications, the [Cybersecurity Framework 2.0 (CSF)](https://nvlpubs.nist.gov/nistpubs/CSWP/NIST.CSWP.29.pdf) and the [Small Business Quick-Start Guide](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.1300.pdf). Mean response time was 3.805 s and median response time was 3.284 s. This is a small regression set used during development. It does not estimate accuracy on unseen PDFs.

| Test | What it checks | Verified evidence (PDF page) | Result | Time |
|---|---|---|---|---:|
| 1 · Long PDF | Find the Tier 1 priority rule in an appendix table. | CSF 29 | Pass | 2.814 s |
| 2a · Select the guide | Identify which accounts need MFA first and give two checklist examples. | Guide 5 | Pass | 3.369 s |
| 2b · Switch documents | Return to the framework to explain RC.RP-03. | CSF 28 | Pass | 2.943 s |
| 3 · Combine sources | Connect routine backups with the check before restoration. | Guide 5, CSF 28, Guide 8 | Pass | 3.752 s |
| 4 · Missing information | Ask for a mandatory euro budget for a company with 37 employees. | No citation needed | Pass | 2.401 s |
| 5a · Start a conversation | Compare Current and Target Profiles without asking for clarification. | Guide 9, CSF 11 | Pass | 6.289 s |
| 5b · Resolve a reference | Interpret “ces deux profils” using 5a and explain how to close the gap. | CSF 12 | Pass | 3.199 s |
| 5c · Continue the conversation | Resolve “ce plan” from 5b and identify the next action and update. | CSF 12, 16 | Pass | 5.672 s |

### Run the tests

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q tests
python -m scripts.benchmark
```

61 offline tests passed locally. The [evaluation report](docs/EVALUATION.md) separates simulated results from live validation.

**Optional real API test** after checking billing and setting the key:

```bash
python -m scripts.live_eval --run-gemini
```

This sends two synthetic passages and one question. Expect 420 euros and a citation to page 2. Without the flag the script exits before network access. CI never enables it.

### Known limits

10 files per session, 10 MiB and 300 pages each, 1,500 passages total. Image-only PDFs need external OCR. Complex layouts can lose reading order. HTTP 429 indicates a quota or rate limit. Folio reports daily or per-minute limits and retry delays when supplied. Check your project before retrying. No automatic retries. A positive cosine score does not guarantee relevance. Verify all claims against the actual pages. This small-session app lacks public deployment controls such as authentication and resource isolation.

## Possible Improvements

- Evaluate unseen documents and repeat conversations to measure variability.
- Check reading order on more complex tables and multi-column layouts.
