from pathlib import Path
from unittest.mock import Mock
import pytest
import httpx
from folio import config
from scripts.benchmark import pdf, build, CASES, FILES
from folio.documents import split, extract
from folio.index import Library
from folio.rag import UNKNOWN, answer
from folio.provider import Gemini


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"%PDF-broken",
        pdf(""),
        pdf("secret", password="test"),
        b"%PDF-" + b"a" * config.MAX_BYTES,
    ],
    ids=["empty", "broken", "blank", "locked", "large"],
)
def test_invalid(data):
    with pytest.raises(config.UserError):
        extract("bad.pdf", data, 1000, 120)


def test_pages():
    chunks, missing = extract("a.pdf", pdf("", "hello"), 1000, 120)
    assert missing == 1 and chunks[0].page == 2 and chunks[0].text == "hello"


def test_split():
    chunks = list(split("abcdefghijklmno", 8, 2))
    assert chunks == ["abcdefgh", "ghijklmn", "mno"]
    assert list(split("alpha beta gamma", 12, 2))[0] == "alpha beta"


@pytest.mark.parametrize("q,n,p,a", CASES)
def test_reference(q, n, p, a):
    hit = build().search(q, 1)[0]
    assert (hit.name, hit.page) == (n, p) and a in hit.text


def test_sessions():
    a, b = build(), build()
    a.docs.pop(next(iter(a.docs)))
    assert not a.search("Atlas", 3) and b.search("Atlas", 3)
    with pytest.raises(config.UserError):
        b.add("atlas.pdf", pdf("new"))


def test_vectors():
    encoder = Mock()
    encoder.embed.side_effect = [[[1, 0], [0, 2]], [[0, 1]], ValueError()]
    lib = Library(encoder, 1000, 120)
    assert lib.add("a.pdf", FILES["atlas.pdf"])
    assert not lib.add("other.pdf", FILES["atlas.pdf"])
    assert lib.search("budget", 1)[0].page == 2
    with pytest.raises(ValueError):
        lib.add("b.pdf", FILES["orion.pdf"])
    assert len(lib.docs) == 1 and encoder.embed.call_count == 3


def test_abstain():
    model = Mock()
    assert answer("rainfall", build().search("rainfall", 3), model) == UNKNOWN
    model.stream.assert_not_called()
    for output in ("UNKNOWN", "invented", "invented [9]"):
        model.stream.return_value = [output]
        if output == "UNKNOWN":
            assert answer("rainfall", build().search("Atlas", 1), model) == UNKNOWN
        else:
            with pytest.raises(config.UserError):
                answer("rainfall", build().search("Atlas", 1), model)


def test_missing_key(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr(config, "KEY", "")
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
    assert not app.exception and "GEMINI_API_KEY" in app.error[0].value
    assert not app.chat_input and not app.get("file_uploader")


def test_batches(monkeypatch):
    sizes = []

    def post(self, url, json):
        assert url.endswith(":batchEmbedContents")
        sizes.append(len(json["requests"]))
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={"embeddings": [{"values": [1] * 768} for _ in json["requests"]]},
        )

    monkeypatch.setattr(httpx.Client, "post", post)
    assert len(Gemini("mock").embed(["x"] * 17)) == 17
    assert sizes == [16, 1]


def test_remote_ui(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr(config, "KEY", "mock")
    monkeypatch.setattr(
        Gemini, "embed", lambda self, texts, **kwargs: [[1, 0] for _ in texts]
    )
    monkeypatch.setattr(Gemini, "stream", lambda *args: iter(["June", " [1]"]))
    app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py")).run()
    app.session_state.library.add("atlas.pdf", FILES["atlas.pdf"])
    app.run().chat_input[0].set_value("launch").run()
    assert not app.exception and app.session_state.history[-1][1] == "June [1]"
    app.checkbox[0].check().run()
    app.chat_input[0].set_value("when?").run()
    assert not app.exception and len(app.session_state.history) == 2
    next(button for button in app.button if button.label == "Remove").click().run()
    assert (
        not app.exception
        and not app.session_state.history
        and not app.session_state.library.docs
    )
