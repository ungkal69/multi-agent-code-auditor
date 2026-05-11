"""Optional OpenAI-compatible backend (also works with MiMo via OpenAI API).

This backend is only imported lazily — it is *not* required to run the demo.
Install the ``openai`` extra to use it::

    pip install -e ".[openai]"
"""

from __future__ import annotations

import os
from typing import Any

from codeaudit.llm.base import LLMBackend, LLMMessage


class OpenAICompatibleBackend(LLMBackend):
    """Talks to any OpenAI-compatible chat-completion endpoint.

    Works out of the box with:

    * OpenAI (``OPENAI_API_KEY`` only)
    * Xiaomi MiMo (set ``base_url`` to the MiMo endpoint)
    * Self-hosted vLLM / Ollama with the OpenAI compatibility layer
    """

    name = "openai-compatible"

    def __init__(
        self,
        *,
        model: str = "gpt-4o-mini",
        api_key: str | None = None,
        base_url: str | None = None,
        client: Any | None = None,
    ) -> None:
        if client is not None:
            self.client = client
        else:
            try:
                from openai import OpenAI  # type: ignore[import-not-found]
            except ImportError as exc:  # pragma: no cover — optional dep
                raise RuntimeError(
                    "Install the `openai` extra to use OpenAICompatibleBackend: "
                    'pip install -e ".[openai]"'
                ) from exc
            self.client = OpenAI(
                api_key=api_key or os.getenv("OPENAI_API_KEY"),
                base_url=base_url or os.getenv("OPENAI_BASE_URL"),
            )
        self.model = model

    def chat(self, messages: list[LLMMessage], *, temperature: float = 0.2) -> str:
        response = self.client.chat.completions.create(
            model=self.model,
            temperature=temperature,
            messages=[{"role": m.role, "content": m.content} for m in messages],
        )
        return response.choices[0].message.content or ""
