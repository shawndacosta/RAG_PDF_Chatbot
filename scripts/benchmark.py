"""Offline fixture and repeatable microbenchmark."""

from io import BytesIO
from statistics import median
from time import perf_counter
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
from folio.index import Library
from folio.documents import extract, split


def pdf(*pages: str, password: str = "") -> bytes:
    writer = PdfWriter()
    for text in pages:
        page = writer.add_blank_page(width=600, height=800)
        font = DictionaryObject(
            {
                NameObject("/Type"): NameObject("/Font"),
                NameObject("/Subtype"): NameObject("/Type1"),
                NameObject("/Encoding"): NameObject("/WinAnsiEncoding"),
                NameObject("/BaseFont"): NameObject("/Helvetica"),
            }
        )
        page[NameObject("/Resources")] = DictionaryObject(
            {NameObject("/Font"): DictionaryObject({NameObject("/F1"): font})}
        )
        stream = DecodedStreamObject()
        text = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        stream.set_data(f"BT /F1 12 Tf 32 700 Td ({text}) Tj ET".encode("cp1252"))
        page[NameObject("/Contents")] = writer._add_object(stream)
    if password:
        writer.encrypt(password)
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


FILES = {
    "atlas.pdf": pdf("Atlas launch: June.", "Atlas budget: 420 euros."),
    "orion.pdf": pdf("Orion launch: March.", "Orion lead: Ada."),
}
CASES = [
    ("Atlas budget", "atlas.pdf", 2, "420"),
    ("Orion lead", "orion.pdf", 2, "Ada"),
    ("Orion launch", "orion.pdf", 1, "March"),
    ("Atlas launch", "atlas.pdf", 1, "June"),
]


class Synthetic:
    """Fixed test vectors for the four fixtures. No semantic model."""

    def embed(self, texts, *, query=False):
        mapping = {q: i for i, (q, *_) in enumerate(CASES)}
        mapping.update(
            {
                "Atlas launch: June.": 3,
                "Atlas budget: 420 euros.": 0,
                "Orion launch: March.": 2,
                "Orion lead: Ada.": 1,
                "Atlas": 0,
                "budget": 0,
            }
        )
        return [[float(i == mapping.get(t, 4)) for i in range(5)] for t in texts]


def build() -> Library:
    lib = Library(Synthetic(), 1000, 120)
    for name, data in FILES.items():
        lib.add(name, data)
    return lib


if __name__ == "__main__":
    import numpy as np

    class RandomVectors:
        def embed(self, texts, *, query=False):
            return np.random.default_rng(42).standard_normal(
                (len(texts), 768), dtype=np.float32
            )

    for n in (30, 300, 1500):
        lib = Library(RandomVectors(), 1000, 120)
        files = [
            pdf(*(f"Record {i} page {j}" for j in range(min(n, 300))))
            for i in range((n + 299) // 300)
        ]
        start = perf_counter()
        for i, data in enumerate(files):
            lib.add(f"{i}.pdf", data)
        elapsed = perf_counter() - start
        times = []
        for _ in range(100):
            start = perf_counter()
            lib.search("Record", 3)
            times.append((perf_counter() - start) * 1000)
        print(
            f"{n} passages | build {elapsed:.3f}s | retrieval median {median(times):.3f}ms p95 {sorted(times)[94]:.3f}ms"
        )
