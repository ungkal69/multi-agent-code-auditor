"""LLM backend abstraction."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class LLMMessage:
    role: str
    content: str


class LLMBackend(ABC):
    """Minimal chat-style LLM interface used by every agent."""

    name: str = "base"

    @abstractmethod
    def chat(self, messages: list[LLMMessage], *, temperature: float = 0.2) -> str:
        """Run a chat completion and return the assistant's reply text."""

    def reason(self, system: str, user: str, *, temperature: float = 0.2) -> str:
        """Convenience helper for the common system+user pattern."""
        return self.chat(
            [LLMMessage("system", system), LLMMessage("user", user)],
            temperature=temperature,
        )
