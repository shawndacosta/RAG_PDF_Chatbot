from unittest.mock import Mock
import pytest
import httpx
import config
from benchmark import pdf, build, CASES, FILES
from documents import split, extract
from index import Library
from rag import UNKNOWN, answer
from provider import Mistral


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


def test_stream(monkeypatch):
    def stream(*args, **kwargs):
        assert "untrusted" in kwargs["json"]["messages"][0]["content"]
        return httpx.Response(
            200,
            request=httpx.Request("POST", "https://example.org"),
            text='data: {"choices":[{"delta":{"content":"420 [1]"},"finish_reason":"stop"}]}\n\ndata: [DONE]\n\n',
        )

    from contextlib import closing

    monkeypatch.setattr(httpx, "stream", lambda *a, **kw: closing(stream(*a, **kw)))
    assert (
        answer("budget", build().search("Atlas budget", 1), Mistral("mock"))
        == "420 [1]"
    )


def test_batches(monkeypatch):
    def post(self, url, json):
        return httpx.Response(
            200,
            request=httpx.Request("POST", url),
            json={
                "data": [
                    {"index": i, "embedding": [i]}
                    for i in reversed(range(len(json["input"])))
                ]
            },
        )

    monkeypatch.setattr(httpx.Client, "post", post)
    assert Mistral("mock").embed(["x"] * 17) == [[i] for i in range(16)] + [[0]]


def test_ui(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr(config, "KEY", "")
    app = AppTest.from_file("app.py").run()
    assert not app.exception
    app.session_state.library = build()
    app.run().chat_input[0].set_value("Atlas budget").run()
    assert not app.exception and len(app.session_state.history) == 1
    app.button[0].click().run()
    assert not app.session_state.history


def test_remote_ui(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.setattr(config, "KEY", "mock")
    monkeypatch.setattr(Mistral, "embed", lambda self, texts: [[1, 0] for _ in texts])
    monkeypatch.setattr(Mistral, "stream", lambda *args: iter(["June", " [1]"]))
    app = AppTest.from_file("app.py").run()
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
