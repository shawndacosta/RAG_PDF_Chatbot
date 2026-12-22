from dataclasses import dataclass
from io import BytesIO
import logging
from collections.abc import Iterator
from pypdf import PdfReader
from folio.config import MAX_BYTES, MAX_CHUNKS, UserError

logging.getLogger("pypdf").setLevel(logging.ERROR)


@dataclass(frozen=True, slots=True)
class Passage:
    name: str
    page: int
    text: str


def split(text: str, size: int, overlap: int) -> Iterator[str]:
    """Prefer paragraph, line, sentence and word boundaries in the latter half."""
    if not 0 <= overlap < size // 2:
        raise ValueError("Invalid overlap")
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            for sep in ("\n\n", "\n", ". ", " "):
                pos = text.rfind(sep, start + size // 2, end)
                if pos >= 0:
                    end = pos + len(sep)
                    break
        if chunk := text[start:end].strip():
            yield chunk
        if end == len(text):
            break
        start = end - overlap


def extract(
    name: str, data: bytes, size: int, overlap: int
) -> tuple[list[Passage], int]:
    if (
        not name.lower().endswith(".pdf")
        or not data.startswith(b"%PDF-")
        or len(data) > MAX_BYTES
    ):
        raise UserError("Select a valid PDF up to 10 MiB.")
    chunks = []
    missing = 0
    try:
        reader = PdfReader(BytesIO(data), strict=True)
        if reader.is_encrypted:
            raise UserError("Unlock the PDF before uploading.")
        if len(reader.pages) > 300:
            raise UserError("Limit each file to 300 pages.")
        for number, page in enumerate(reader.pages, 1):
            text = (page.extract_text() or "").strip()
            missing += int(not text)
            for part in split(text, size, overlap):
                chunks.append(Passage(name, number, part))
                if len(chunks) > MAX_CHUNKS:
                    raise UserError("Too many passages. Split the document.")
    except UserError:
        raise
    except Exception:
        raise UserError("Unreadable PDF. Try exporting it again.") from None
    if not chunks:
        raise UserError("No readable text. For scans, run OCR before upload.")
    return chunks, missing
