"""Base agent class."""

from __future__ import annotations

from codeaudit.llm.base import LLMBackend


class Agent:
    """Common base for all agents in the pipeline."""

    name: str = "agent"

    def __init__(self, llm: LLMBackend) -> None:
        self.llm = llm

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} llm={self.llm.name}>"
