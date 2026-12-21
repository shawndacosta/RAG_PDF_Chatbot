"""Offline fixture and repeatable microbenchmark."""

from io import BytesIO
from statistics import median
from time import perf_counter
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject, NameObject, DecodedStreamObject
from index import Library
from documents import extract, split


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


def build() -> Library:
    lib = Library(None, 1000, 120)
    for name, data in FILES.items():
        lib.add(name, data)
    return lib


def measure(fn, repeats: int = 100) -> float:
    times = []
    for _ in range(repeats):
        start = perf_counter()
        fn()
        times.append((perf_counter() - start) * 1000)
    return median(times)


if __name__ == "__main__":
    lib = build()
    print(
        "extract+split ms",
        measure(lambda: [extract(n, d, 1000, 120) for n, d in FILES.items()]),
    )
    print("fresh ms", measure(build))
    print("duplicate ms", measure(lambda: [lib.add(n, d) for n, d in FILES.items()]))
    print("search ms", measure(lambda: lib.search("Atlas budget", 3)))
    for k in (1, 3, 4):
        print(
            k,
            sum(
                any(
                    (c.name, c.page) == (n, p) and a in c.text for c in lib.search(q, k)
                )
                for q, n, p, a in CASES
            ),
            "/4",
        )
    for size, overlap in [(600, 120), (1000, 200), (1000, 120), (1400, 120)]:
        chunks = list(split("Atlas has a June launch. " * 400, size, overlap))
        print(size, overlap, len(chunks), sum(map(len, chunks)))
