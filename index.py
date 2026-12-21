from dataclasses import dataclass
from hashlib import sha256
import re
from collections import Counter
from math import log1p
import numpy as np
from config import MAX_CHUNKS, UserError
from documents import extract, Passage
from provider import Encoder


STOP = set(
    "the is are in what of for and to le la les des de du un une est quel quelle en et how much who when where was does did has have on qui quand combien pour dans sur".split()
)


def tokens(text: str) -> list[str]:
    return [
        word for word in re.findall(r"\w{2,}|\d", text.casefold()) if word not in STOP
    ]


def terms(text: str) -> set[str]:
    return set(tokens(text))


def normalized(rows: list[list[float]], count: int) -> np.ndarray:
    matrix = np.asarray(rows, dtype=np.float32)
    if matrix.ndim != 2 or len(matrix) != count:
        raise ValueError("Invalid response shape")
    lengths = np.linalg.norm(matrix, axis=1, keepdims=True)
    if not np.isfinite(lengths).all() or (lengths == 0).any():
        raise ValueError("Invalid vector")
    return matrix / lengths


@dataclass
class Document:
    chunks: list[Passage]
    missing: int
    vectors: np.ndarray | None
    counts: list[Counter[str]]
    frequencies: Counter[str]
    length: int


class Library:
    """One bounded index per browser session. Publish only complete imports."""

    def __init__(self, encoder: Encoder | None, size: int, overlap: int):
        self.encoder = encoder
        self.size = size
        self.overlap = overlap
        self.docs: dict[str, Document] = {}

    def add(self, name: str, data: bytes) -> bool:
        key = sha256(data).hexdigest()
        if key in self.docs:
            return False
        if len(self.docs) >= 10:
            raise UserError("Remove a document first (10 maximum).")
        if any(
            d.chunks[0].name.casefold() == name.casefold() for d in self.docs.values()
        ):
            raise UserError(
                "Filename already used. Rename the file or remove the old version."
            )
        chunks, missing = extract(name, data, self.size, self.overlap)
        if sum(len(d.chunks) for d in self.docs.values()) + len(chunks) > MAX_CHUNKS:
            raise UserError("Session limit reached (1,500 passages).")
        vectors = None
        if self.encoder:
            unique = list(dict.fromkeys(c.text for c in chunks))
            matrix = normalized(self.encoder.embed(unique), len(unique))
            lookup = dict(zip(unique, matrix))
            vectors = np.stack([lookup[c.text] for c in chunks])
            if any(d.vectors.shape[1] != vectors.shape[1] for d in self.docs.values()):
                raise UserError("Embedding dimensions changed. Rebuild the library.")
        counts = [] if self.encoder else [Counter(tokens(c.text)) for c in chunks]
        self.docs[key] = Document(
            chunks,
            missing,
            vectors,
            counts,
            Counter(w for row in counts for w in row),
            sum(row.total() for row in counts),
        )
        return True

    def search(self, question: str, k: int) -> list[Passage]:
        if k <= 0 or not self.docs or not question.strip():
            return []
        query = (
            normalized(self.encoder.embed([question]), 1)[0] if self.encoder else None
        )
        words = terms(question)
        ranked = []
        if query is None:
            n = sum(len(d.chunks) for d in self.docs.values())
            avg = sum(d.length for d in self.docs.values()) / n or 1
            idf = {}
            for word in words:
                df = sum(d.frequencies[word] for d in self.docs.values())
                if df:
                    idf[word] = log1p((n - df + 0.5) / (df + 0.5))
            if not idf:
                return []
        for doc in self.docs.values():
            if doc.vectors is not None:
                scores = np.einsum("ij,j->i", doc.vectors, query)
            else:
                # BM25 with k1=1.2 and b=0.75
                scores = [
                    sum(
                        weight
                        * tf
                        * 2.2
                        / (tf + 1.2 * (0.25 + 0.75 * row.total() / avg))
                        for word, weight in idf.items()
                        if (tf := row.get(word))
                    )
                    for row in doc.counts
                ]
            ranked.extend(
                (score, c) for score, c in zip(scores, doc.chunks) if score > 0
            )
        seen = set()
        hits = []
        for _, chunk in sorted(ranked, key=lambda pair: pair[0], reverse=True):
            identity = " ".join(chunk.text.split())
            if identity not in seen:
                hits.append(chunk)
                seen.add(identity)
            if len(hits) == k:
                break
        return hits
