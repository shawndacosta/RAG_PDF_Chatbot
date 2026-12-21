from dataclasses import dataclass
from hashlib import sha256
import re
import numpy as np
from config import MAX_CHUNKS, UserError
from documents import extract, Passage
from provider import Encoder


def terms(text: str) -> set[str]:
    return set(re.findall(r"\w{2,}", text.casefold())) - set(
        "the is are in what of for and to le la les des de du un une est quel quelle en et".split()
    )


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
        self.docs[key] = Document(chunks, missing, vectors)
        return True

    def search(self, question: str, k: int) -> list[Passage]:
        if not self.docs or not question.strip():
            return []
        query = (
            normalized(self.encoder.embed([question]), 1)[0] if self.encoder else None
        )
        words = terms(question)
        ranked = []
        for doc in self.docs.values():
            if doc.vectors is not None:
                scores = doc.vectors @ query
            else:
                scores = [len(words & terms(c.text)) for c in doc.chunks]
            ranked.extend(
                (score, c) for score, c in zip(scores, doc.chunks) if score > 0
            )
        seen = set()
        hits = []
        for _, chunk in sorted(ranked, key=lambda pair: pair[0], reverse=True):
            if chunk.text not in seen:
                hits.append(chunk)
                seen.add(chunk.text)
            if len(hits) == k:
                break
        return hits
