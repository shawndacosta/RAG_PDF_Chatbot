import logging
import httpx
from time import perf_counter
import streamlit as st
from folio import config
from folio.index import Library
from folio.documents import Passage
from folio.provider import Gemini, quota_message
from folio.rag import answer, context

st.set_page_config(page_title="Folio · PDF research", layout="centered")
state = st.session_state
try:
    size, overlap, k = config.settings()
    model = Gemini(config.KEY)
except config.UserError as error:
    st.error(str(error))
    st.stop()


def reset() -> None:
    state.history = []
    state.follow = False


def report(error: Exception) -> None:
    logging.warning("Operation failed (%s)", type(error).__name__)
    if isinstance(error, httpx.TimeoutException):
        st.error("Request timed out. Please retry.")
        return
    if isinstance(error, httpx.HTTPStatusError):
        status = error.response.status_code
        step = (
            "embeddings"
            if error.request.url.path.endswith(":batchEmbedContents")
            else "chat"
        )
        detail = {
            400: "Check GEMINI_API_KEY and the model settings.",
            401: "Check the Gemini key.",
            402: "Billing or subscription access required. Check the workspace linked to your API key.",
            403: "Model access denied.",
            404: "Check the configured model and endpoint.",
            422: "The provider rejected the request format.",
            503: "Gemini is temporarily unavailable. Please try again later.",
        }.get(status, "Provider request failed.")
        if status == 429:
            detail = quota_message(error.response)
        st.error(f"Gemini · {step} · HTTP {status} — {detail}")
        return
    st.error(
        str(error)
        if isinstance(error, config.UserError)
        else "Operation failed. Check your connection, API settings and quota, then retry."
    )


def display(result: str, hits: list[Passage], elapsed: float) -> None:
    st.text(result)
    st.caption(f"Total response time · {elapsed:.2f} s")
    if hits:
        with st.expander(f"Sources · {len(hits)}"):
            for i, c in enumerate(hits, 1):
                st.text(f"[{i}]  {c.name}  ·  p. {c.page}")
                st.caption(
                    "Cited in answer" if f"[{i}]" in result else "Retrieved passage"
                )
                st.text(c.text)


with st.sidebar:
    st.header("Library")
    st.info(
        "Indexing sends extracted text to Google Gemini. Questions send excerpts and optional recent exchanges. Free-tier data may be used for product improvement. Check quotas before uploading."
    )
    signature = (size, overlap, config.EMBED)
    if state.get("signature") != signature:
        state.signature = signature
        state.library = Library(model, size, overlap)
        reset()
    library = state.library
    with st.form("import", clear_on_submit=True):
        files = st.file_uploader(
            "PDFs · 10 MiB each", type="pdf", accept_multiple_files=True
        )
        submit = st.form_submit_button("Index files", type="primary")
    if submit and not files:
        st.info("Select at least one PDF first.")
    if submit:
        for file in files:
            try:
                start = perf_counter()
                with st.spinner("Reading and indexing…"):
                    added = library.add(file.name, file.getvalue())
                if added:
                    reset()
                    st.success(f"Indexed in {perf_counter()-start:.2f} s")
                else:
                    st.info("Already indexed")
            except Exception as error:
                st.text(file.name)
                report(error)
    st.subheader(f"Indexed · {len(library.docs)}")
    for key, doc in list(library.docs.items()):
        with st.container(border=True):
            st.text(doc.chunks[0].name)
            st.caption(f"{len(doc.chunks)} passages")
            if doc.missing:
                st.warning(f"{doc.missing} pages without text. Consider OCR.")
            if st.button("Remove", key=key):
                del library.docs[key]
                reset()
                st.rerun()
    if st.button("Clear library", disabled=not library.docs):
        library.docs.clear()
        reset()
        st.rerun()
st.title("Folio")
st.caption("PDF research · Google Gemini")
if not library.docs:
    st.info("Open Library in the sidebar, select PDFs and click Index files.")
else:
    st.button("New conversation", on_click=reset)
    for question, result, hits, elapsed in state.history:
        with st.chat_message("user"):
            st.text(question)
        with st.chat_message("assistant"):
            display(result, hits, elapsed)
    st.checkbox("Use last two exchanges for follow-ups", key="follow")
    if q := st.chat_input("Ask about your documents", max_chars=800):
        with st.chat_message("user"):
            st.text(q)
        with st.chat_message("assistant"):
            preview = st.empty()
            try:
                start = perf_counter()
                query, previous = context(
                    q,
                    [(t[0], t[1]) for t in state.history[-2:]] if state.follow else [],
                )
                with st.spinner("Searching and drafting…"):
                    hits = library.search(query, k)
                    result = answer(
                        q,
                        hits,
                        model,
                        previous,
                        lambda draft: preview.text(
                            "Unverified draft · checking citations…\n" + draft
                        ),
                    )
                preview.empty()
                elapsed = perf_counter() - start
                display(result, hits, elapsed)
                state.history = (state.history + [(q, result, hits, elapsed)])[-20:]
            except Exception as error:
                preview.empty()
                report(error)
