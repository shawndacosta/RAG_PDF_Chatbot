"""Gemini Developer API adapter. Secrets travel in headers only."""

from collections.abc import Iterator
from typing import Protocol
import json
import math
import re
import httpx
from folio import config

BASE = "https://generativelanguage.googleapis.com/v1beta/models/"


def quota_message(response: httpx.Response) -> str:
    """Expose only structured quota hints, never raw provider messages."""
    try:
        details = response.json()["error"]["details"]
        limits = [
            v.get("quotaId", "").lower()
            for d in details
            for v in d.get("violations", [])
        ]
        if any("perday" in limit or "daily" in limit for limit in limits):
            return "Daily quota exhausted. Check Google AI Studio before retrying."
        delay = next((d["retryDelay"] for d in details if "retryDelay" in d), "")
    except (ValueError, TypeError, KeyError, AttributeError, httpx.ResponseNotRead):
        delay = ""
        limits = []
    delay = response.headers.get("Retry-After", delay)
    if isinstance(delay, str) and re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]+)?s?", delay):
        seconds = math.ceil(float(delay.rstrip("s")))
        return f"Rate limit reached. Wait at least {seconds} s before retrying."
    if any("perminute" in limit for limit in limits):
        return "Per-minute limit reached. Wait before retrying."
    return "Quota limit reached. Check usage in Google AI Studio."


class Encoder(Protocol):
    def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]: ...


class Generator(Protocol):
    def stream(self, system: str, payload: str) -> Iterator[str]: ...


class Gemini:
    def __init__(self, key: str):
        if not key:
            raise config.UserError("Set GEMINI_API_KEY in .env and restart Folio.")
        if not all(
            re.fullmatch(r"[a-zA-Z0-9._-]+", name)
            for name in (config.EMBED, config.CHAT)
        ):
            raise config.UserError("Use bare Gemini model IDs in .env.")
        self.headers = {"x-goog-api-key": key}
        self.model = config.EMBED
        self.chat = config.CHAT

    def embed(self, texts: list[str], *, query: bool = False) -> list[list[float]]:
        prefix = (
            "task: question answering | query: " if query else "title: none | text: "
        )
        rows = []
        with httpx.Client(headers=self.headers, timeout=45) as client:
            for start in range(0, len(texts), config.BATCH):
                batch = texts[start : start + config.BATCH]
                requests = [
                    {
                        "model": "models/" + self.model,
                        "content": {"parts": [{"text": prefix + text}]},
                        "outputDimensionality": 768,
                    }
                    for text in batch
                ]
                response = client.post(
                    BASE + self.model + ":batchEmbedContents",
                    json={"requests": requests},
                )
                response.raise_for_status()
                result = response.json().get("embeddings")
                if not isinstance(result, list) or len(result) != len(batch):
                    raise ValueError("Incomplete embeddings")
                for item in result:
                    vector = item.get("values")
                    if (
                        not isinstance(vector, list)
                        or len(vector) != 768
                        or any(type(v) not in (float, int) for v in vector)
                    ):
                        raise ValueError("Invalid embedding")
                    rows.append(vector)
        return rows

    def stream(self, system: str, payload: str) -> Iterator[str]:
        body = {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": payload}]}],
            "generationConfig": {"maxOutputTokens": 2048},
        }
        with httpx.stream(
            "POST",
            BASE + self.chat + ":streamGenerateContent?alt=sse",
            headers=self.headers,
            json=body,
            timeout=60,
        ) as response:
            if response.status_code == 429:
                response.read()
            response.raise_for_status()
            fields = []
            emitted = False
            for line in response.iter_lines():
                if line.startswith("data:"):
                    fields.append(line[5:].lstrip(" "))
                if line or not fields:
                    continue
                event = json.loads("\n".join(fields))
                fields.clear()
                if "error" in event or event.get("promptFeedback", {}).get(
                    "blockReason"
                ):
                    raise config.UserError(
                        "Gemini rejected the request. Try a different question."
                    )
                candidates = event.get("candidates", [])
                if not candidates and event.get("usageMetadata"):
                    continue
                if len(candidates) != 1:
                    raise ValueError("Unexpected candidate count")
                candidate = candidates[0]
                finish = candidate.get("finishReason")
                if finish not in (None, "STOP"):
                    raise config.UserError(
                        "Gemini blocked or truncated the answer. Try a narrower question."
                    )
                for part in candidate.get("content", {}).get("parts", []):
                    if part.get("thought"):
                        continue
                    token = part.get("text")
                    if not isinstance(token, str):
                        raise ValueError("Invalid text")
                    emitted = emitted or bool(token.strip())
                    yield token
                if finish == "STOP":
                    if emitted:
                        return
                    break
        raise config.UserError("Incomplete Gemini response. Please retry.")
