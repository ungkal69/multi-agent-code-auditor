"""AnalyzerAgent — long-chain reasoning over scanner output."""

from __future__ import annotations

import re

from codeaudit.agents.base import Agent
from codeaudit.llm.base import LLMMessage
from codeaudit.models import AnalyzedIssue, CodeIssue, Severity

_SYSTEM_PROMPT = """\
You are AnalyzerAgent, a senior code reviewer.
Your job is to prioritize each reported issue and explain — step by step — \
why it matters in the surrounding codebase.
Always emit:
  PRIORITY: <int 1..100>
  IMPACT: <one-line summary>
  CHAIN:
  1. ...
  2. ...
  3. ...
Higher PRIORITY = more urgent.
"""

_SEVERITY_FLOOR = {
    Severity.LOW: 20,
    Severity.MEDIUM: 45,
    Severity.HIGH: 70,
    Severity.CRITICAL: 90,
}


class AnalyzerAgent(Agent):
    """Turns raw issues into prioritized, reasoned :class:`AnalyzedIssue`s."""

    name = "analyzer"

    def analyze(self, issues: list[CodeIssue]) -> list[AnalyzedIssue]:
        analyzed = [self._analyze_one(issue) for issue in issues]
        analyzed.sort(key=lambda a: a.priority, reverse=True)
        return analyzed

    def _analyze_one(self, issue: CodeIssue) -> AnalyzedIssue:
        user_prompt = (
            f"Issue kind: {issue.kind.value}\n"
            f"Severity (scanner): {issue.severity.value}\n"
            f"File: {issue.file}:{issue.line}\n"
            f"Message: {issue.message}\n"
            f"Snippet:\n{issue.snippet or '<unavailable>'}\n\n"
            "Prioritize this issue and walk through the impact analysis."
        )
        raw = self.llm.chat(
            [LLMMessage("system", _SYSTEM_PROMPT), LLMMessage("user", user_prompt)],
            temperature=0.1,
        )
        priority = _extract_priority(raw, issue.severity)
        impact = _extract_field(raw, "IMPACT") or issue.message
        chain = _extract_chain(raw)
        return AnalyzedIssue(
            issue=issue,
            priority=priority,
            impact_summary=impact,
            reasoning_chain=chain,
        )


def _extract_priority(text: str, severity: Severity) -> int:
    match = re.search(r"PRIORITY\s*:\s*(\d{1,3})", text, flags=re.IGNORECASE)
    floor = _SEVERITY_FLOOR[severity]
    if not match:
        return floor
    value = int(match.group(1))
    value = max(1, min(100, value))
    return max(floor, value)


def _extract_field(text: str, name: str) -> str | None:
    match = re.search(rf"{name}\s*:\s*(.+)", text, flags=re.IGNORECASE)
    if not match:
        return None
    return match.group(1).strip().splitlines()[0].strip()


def _extract_chain(text: str) -> list[str]:
    chain: list[str] = []
    in_chain = False
    for line in text.splitlines():
        if line.strip().upper().startswith("CHAIN"):
            in_chain = True
            continue
        if not in_chain:
            continue
        stripped = line.strip()
        if not stripped:
            if chain:
                break
            continue
        cleaned = re.sub(r"^[\d\.\-\)\s]+", "", stripped)
        if cleaned:
            chain.append(cleaned)
    return chain or ["Reasoning chain unavailable."]
