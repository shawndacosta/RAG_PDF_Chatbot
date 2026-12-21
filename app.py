import logging
from time import perf_counter
import streamlit as st
import config
from index import Library
from documents import Passage
from provider import Mistral
from rag import answer

st.set_page_config(page_title="Folio · PDF research", layout="centered")
state = st.session_state
try:
    size, overlap, k = config.settings()
except config.UserError as error:
    st.error(str(error))
    st.stop()


def reset() -> None:
    state.history = []
    state.follow = False


def report(error: Exception) -> None:
    logging.warning("Operation failed (%s)", type(error).__name__)
    st.error(
        str(error)
        if isinstance(error, config.UserError)
        else "Operation failed. Check your connection, API settings and quota, then retry."
    )


def display(result: str, hits: list[Passage], elapsed: float) -> None:
    st.text(result)
    if hits:
        with st.expander(f"Sources · {len(hits)}", expanded=not remote):
            for i, c in enumerate(hits, 1):
                st.text(f"[{i}]  {c.name}  ·  p. {c.page}")
                st.caption("Excerpt")
                st.text(c.text)
    st.caption(f"{elapsed:.2f} s")


with st.sidebar:
    st.header("Library")
    remote = st.toggle("Mistral AI", value=bool(config.KEY), disabled=not config.KEY)
    st.caption(
        "Mistral receives extracted text, queries and selected passages. API charges may apply."
        if remote
        else "Local keyword search only. Configure MISTRAL_API_KEY for answers."
    )
    model = Mistral(config.KEY) if remote else None
    if state.get("mode") != (remote, size, overlap):
        state.mode = (remote, size, overlap)
        state.library = Library(model, size, overlap)
        reset()
    library = state.library
    st.caption("Switching modes clears the library.")
    with st.form("import", clear_on_submit=True):
        files = st.file_uploader(
            "PDFs · 10 MiB each", type="pdf", accept_multiple_files=True
        )
        submit = st.form_submit_button("Index files", type="primary")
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
st.caption("PDF research  /  " + ("Grounded answers" if remote else "Local search"))
if not library.docs:
    st.info("Open Library in the sidebar, select PDFs and click Index files.")
else:
    st.button("New conversation", on_click=reset)
    for question, result, hits, elapsed in state.history:
        with st.chat_message("user"):
            st.text(question)
        with st.chat_message("assistant"):
            display(result, hits, elapsed)
    if remote:
        st.checkbox("Include previous question for follow-ups", key="follow")
    if q := st.chat_input(
        "Ask about your documents" if remote else "Search for keywords", max_chars=800
    ):
        with st.chat_message("user"):
            st.text(q)
        with st.chat_message("assistant"):
            preview = st.empty()
            try:
                start = perf_counter()
                previous = (
                    state.history[-1][0] if state.follow and state.history else ""
                )
                with st.spinner(
                    "Searching…" if not remote else "Searching and drafting…"
                ):
                    hits = library.search((previous + " " + q).strip(), k)
                    result = answer(q, hits, model, previous, preview.text)
                preview.empty()
                elapsed = perf_counter() - start
                display(result, hits, elapsed)
                state.history = (state.history + [(q, result, hits, elapsed)])[-20:]
            except Exception as error:
                preview.empty()
                report(error)
