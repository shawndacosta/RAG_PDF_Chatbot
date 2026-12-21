import json
from collections.abc import Iterator
from typing import Protocol
import httpx
import config


class Encoder(Protocol):
    def embed(self, texts: list[str]) -> list[list[float]]: ...


class Generator(Protocol):
    def stream(self, system: str, payload: str) -> Iterator[str]: ...


class Mistral:
    def __init__(self, key: str):
        self.headers = {"Authorization": f"Bearer {key}"}

    def embed(self, texts: list[str]) -> list[list[float]]:
        rows = []
        with httpx.Client(headers=self.headers, timeout=45) as client:
            for start in range(0, len(texts), config.BATCH):
                batch = texts[start : start + config.BATCH]
                response = client.post(
                    "https://api.mistral.ai/v1/embeddings",
                    json={"model": config.EMBED, "input": batch},
                )
                response.raise_for_status()
                result = sorted(response.json()["data"], key=lambda item: item["index"])
                if [item["index"] for item in result] != list(range(len(batch))):
                    raise ValueError("Incomplete embeddings")
                rows.extend(item["embedding"] for item in result)
        return rows

    def stream(self, system: str, payload: str) -> Iterator[str]:
        body = {
            "model": config.CHAT,
            "stream": True,
            "temperature": 0,
            "max_tokens": 600,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": payload},
            ],
        }
        with httpx.stream(
            "POST",
            "https://api.mistral.ai/v1/chat/completions",
            headers=self.headers,
            json=body,
            timeout=60,
        ) as response:
            response.raise_for_status()
            for line in response.iter_lines():
                if line.startswith("data:"):
                    value = line[5:].strip()
                    if value == "[DONE]":
                        return
                    if token := json.loads(value)["choices"][0]["delta"].get("content"):
                        yield token
        raise ValueError("Interrupted stream")
