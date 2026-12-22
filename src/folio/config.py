import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env", interpolate=False)
KEY = os.getenv("GEMINI_API_KEY", "").strip()
CHAT = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite")
EMBED = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-2")
MAX_CHUNKS = 1500
MAX_BYTES = 10 * 1024**2
BATCH = 16


class UserError(Exception):
    """Safe message suitable for display."""


def settings() -> tuple[int, int, int]:
    try:
        size, overlap, k = [
            int(os.getenv(key, default))
            for key, default in [
                ("CHUNK_SIZE", "1000"),
                ("OVERLAP", "120"),
                ("TOP_K", "3"),
            ]
        ]
        if 300 <= size <= 1600 and 0 <= overlap <= size // 3 and 1 <= k <= 6:
            return size, overlap, k
    except ValueError:
        pass
    raise UserError("Check CHUNK_SIZE, OVERLAP and TOP_K in .env.")
