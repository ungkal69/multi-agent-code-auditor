"""LLM backend interfaces.

Agents call LLMs through the :class:`LLMBackend` abstraction so they can be
plugged into different providers (MiMo, OpenAI, Anthropic, Gemini, local
model, or the deterministic heuristic backend used for offline demos / tests).
"""

from codeaudit.llm.base import LLMBackend, LLMMessage
from codeaudit.llm.mock import HeuristicBackend

__all__ = ["LLMBackend", "LLMMessage", "HeuristicBackend"]
