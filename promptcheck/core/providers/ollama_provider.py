"""Ollama provider — runs local open models via the Ollama HTTP API. Free, no API key.

Requires Ollama running locally (https://ollama.com) with at least one model
pulled, e.g. `ollama pull mistral`. Uses only the standard library so this
provider works without any extra dependency.
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

from .base import Completion


class OllamaProvider:
    def __init__(self, base_url: str | None = None) -> None:
        self._base_url = (base_url or os.environ.get("OLLAMA_HOST") or "http://localhost:11434").rstrip("/")

    def complete(self, *, model: str, system: str | None, prompt: str) -> Completion:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        body = json.dumps({"model": model, "messages": messages, "stream": False}).encode()
        request = urllib.request.Request(
            f"{self._base_url}/api/chat",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        start = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                data = json.loads(response.read())
        except urllib.error.URLError as exc:
            raise RuntimeError(
                f"Could not reach Ollama at {self._base_url}. Is it running? "
                f"(start it with `ollama serve`, or `ollama run {model}`)"
            ) from exc
        latency_ms = (time.perf_counter() - start) * 1000

        return Completion(
            text=data["message"]["content"],
            input_tokens=data.get("prompt_eval_count", 0),
            output_tokens=data.get("eval_count", 0),
            latency_ms=latency_ms,
        )
