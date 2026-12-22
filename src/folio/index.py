from dataclasses import dataclass
from hashlib import sha256
import numpy as np
from folio.config import MAX_CHUNKS, UserError
from folio.documents import extract, Passage
from folio.provider import Encoder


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
    vectors: np.ndarray


class Library:
    """One bounded index per browser session. Publish only complete imports."""

    def __init__(self, encoder: Encoder, size: int, overlap: int):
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
        unique = list(dict.fromkeys(c.text for c in chunks))
        matrix = normalized(self.encoder.embed(unique), len(unique))
        if any(d.vectors.shape[1] != matrix.shape[1] for d in self.docs.values()):
            raise UserError("Embedding dimensions changed. Rebuild the library.")
        if len(unique) != len(chunks):
            lookup = dict(zip(unique, matrix))
            matrix = np.stack([lookup[c.text] for c in chunks])
        self.docs[key] = Document(chunks, missing, matrix)
        return True

    def search(self, question: str, k: int) -> list[Passage]:
        if k <= 0 or not self.docs or not question.strip():
            return []
        query = normalized(self.encoder.embed([question], query=True), 1)[0]
        ranked = []
        for doc in self.docs.values():
            if doc.vectors.shape[1] != query.size:
                raise UserError("Embedding dimensions changed. Rebuild the library.")
            scores = np.einsum("ij,j->i", doc.vectors, query)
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
