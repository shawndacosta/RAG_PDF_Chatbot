# Folio · PDF questions with Google Gemini

Ask questions across PDFs in Streamlit and inspect the page behind each citation. Folio needs one Google Gemini API key. It stops before upload if the key is missing.

## Quick start

From the repository root with Python 3.13:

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

Open http://localhost:8501, select text PDFs in Library and click **Index files**. Ask a question and expand **Sources** to verify the cited pages. New conversation retains the index. Adding or removing a document resets chat. A new browser session needs a new import.

## Models and privacy

- [gemini-embedding-2](https://ai.google.dev/gemini-api/docs/embeddings) uses separate question and passage instructions, with 768 dimensions to limit memory.
- [gemini-3.5-flash-lite](https://ai.google.dev/gemini-api/docs/models/gemini-3.5-flash-lite) is a stable lightweight model for short grounded answers. This choice has not been benchmarked against other generators.
- Google lists standard text requests for both models on its [free tier](https://ai.google.dev/gemini-api/docs/pricing). Check [project quotas](https://ai.google.dev/gemini-api/docs/rate-limits), availability and billing before use. Paid projects may incur charges. Google may use free-tier data for product improvement. Avoid confidential documents.

Indexing sends extracted text to Google. Asking sends the query for embedding, then the question and retrieved excerpts for generation. Optional follow-ups add the latest eligible question to retrieval. Generation can see two recent exchanges without old citation IDs. Clarifications and abstentions are excluded. Fallback messages use a French/English language heuristic. PDF bytes stay on the Streamlit host. Documents and vectors are held in session memory without a persistent index.

Optional .env overrides: GEMINI_EMBED_MODEL and GEMINI_CHAT_MODEL accept bare compatible model IDs. The encoder must support batchEmbedContents, 768 dimensions and the same input formatting. CHUNK_SIZE defaults to 1000 characters (300–1600), OVERLAP to 120 (0 to one third of size), TOP_K to 3 (1–6).

## Pipeline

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

app.py manages the UI, config.py reads settings, documents.py extracts text, index.py ranks passages, provider.py implements the encoder and generator protocols via HTTPX, and rag.py prepares evidence and validates final output.

## Verification

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
python benchmark.py
```

61 offline tests passed locally. The [evaluation report](EVALUATION.md) separates simulated results from live validation.

**Optional real API test** after checking billing and setting the key:

```bash
python live_eval.py --run-gemini
```

This sends two synthetic passages and one question. Expect 420 euros and a citation to page 2. Without the flag the script exits before network access. CI never enables it.

## Limits

10 files per session, 10 MiB and 300 pages each, 1,500 passages total. Image-only PDFs need external OCR. Complex layouts can lose reading order. HTTP 429 indicates a quota or rate limit. Folio reports daily or per-minute limits and retry delays when supplied. Check your project before retrying. No automatic retries. A positive cosine score does not guarantee relevance. Verify all claims against the actual pages. This small-session app lacks public deployment controls such as authentication and resource isolation.
