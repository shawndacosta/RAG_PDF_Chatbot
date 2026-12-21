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
        self.model = config.EMBED
        self.headers = {"Authorization": f"Bearer {key}"}

    def embed(self, texts: list[str]) -> list[list[float]]:
        rows = []
        with httpx.Client(headers=self.headers, timeout=45) as client:
            for start in range(0, len(texts), config.BATCH):
                batch = texts[start : start + config.BATCH]
                response = client.post(
                    "https://api.mistral.ai/v1/embeddings",
                    json={"model": self.model, "input": batch},
                )
                response.raise_for_status()
                result = sorted(response.json()["data"], key=lambda item: item["index"])
                if [item["index"] for item in result] != list(range(len(batch))):
                    raise ValueError("Incomplete embeddings")
                for item in result:
                    vector = item["embedding"]
                    if (
                        type(item["index"]) is not int
                        or not isinstance(vector, list)
                        or not vector
                        or any(type(x) not in (int, float) for x in vector)
                    ):
                        raise ValueError("Malformed embedding")
                    rows.append(vector)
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
            stopped = False
            emitted = False
            fields = []
            for line in response.iter_lines():
                if line.startswith("data:"):
                    fields.append(line[5:].lstrip(" "))
                if line or not fields:
                    continue
                value = "\n".join(fields).strip()
                fields.clear()
                if value == "[DONE]":
                    if stopped and emitted:
                        return
                    break
                event = json.loads(value)
                if "error" in event:
                    raise ValueError("Provider error")
                choices = event["choices"]
                if choices == [] and event.get("usage"):
                    continue
                if stopped or len(choices) != 1 or choices[0].get("index", 0) != 0:
                    raise ValueError("Unexpected stream event")
                choice = choices[0]
                finish = choice.get("finish_reason")
                if finish not in (None, "stop"):
                    raise config.UserError(
                        "Incomplete answer. Try a narrower question."
                    )
                stopped = finish == "stop"
                token = choice["delta"].get("content")
                if token is not None and not isinstance(token, str):
                    raise ValueError("Invalid content")
                if token:
                    emitted = emitted or bool(token.strip())
                    yield token
        raise config.UserError("Stream interrupted. Please retry.")
