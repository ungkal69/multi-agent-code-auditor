"""FixGeneratorAgent — proposes minimal refactor patches per issue."""

from __future__ import annotations

import re
import textwrap

from codeaudit.agents.base import Agent
from codeaudit.llm.base import LLMMessage
from codeaudit.models import AnalyzedIssue, FixProposal, IssueKind

_SYSTEM_PROMPT = """\
You are FixGeneratorAgent, a careful refactoring assistant.
For each analyzed issue, produce a minimal patch that preserves behavior.
Emit:
  DESCRIPTION: <one or two sentences>
  CONFIDENCE: <0.0..1.0>
  PATCH:
  # --- begin patch ---
  <new code>
  # --- end patch ---
Prefer the smallest safe change. Never invent unrelated edits.
"""


class FixGeneratorAgent(Agent):
    """Generates :class:`FixProposal`s using the configured LLM backend."""

    name = "fix_generator"

    def generate(self, analyzed: list[AnalyzedIssue]) -> list[FixProposal]:
        return [self._generate_one(item) for item in analyzed]

    def _generate_one(self, analyzed: AnalyzedIssue) -> FixProposal:
        issue = analyzed.issue
        user_prompt = (
            f"Issue: {issue.kind.value} (priority {analyzed.priority})\n"
            f"Impact: {analyzed.impact_summary}\n"
            f"File: {issue.file}:{issue.line}\n"
            f"Original message: {issue.message}\n"
            f"Snippet:\n{issue.snippet or '<unavailable>'}\n\n"
            "Propose a minimal patch."
        )
        raw = self.llm.chat(
            [LLMMessage("system", _SYSTEM_PROMPT), LLMMessage("user", user_prompt)],
            temperature=0.2,
        )
        description = _extract_field(raw, "DESCRIPTION") or _default_description(issue.kind)
        confidence = _extract_confidence(raw)
        patch = _extract_patch(raw) or _default_patch(issue.kind, issue.snippet)
        return FixProposal(
            issue=analyzed,
            fix_description=description,
            patched_snippet=patch,
            confidence=confidence,
        )


def _extract_field(text: str, name: str) -> str | None:
    match = re.search(rf"{name}\s*:\s*(.+)", text, flags=re.IGNORECASE)
    if not match:
        return None
    return match.group(1).strip().splitlines()[0].strip()


def _extract_confidence(text: str) -> float:
    match = re.search(r"CONFIDENCE\s*:\s*([0-9]*\.?[0-9]+)", text, flags=re.IGNORECASE)
    if not match:
        return 0.5
    try:
        value = float(match.group(1))
    except ValueError:
        return 0.5
    return max(0.0, min(1.0, value))


def _extract_patch(text: str) -> str | None:
    match = re.search(
        r"#\s*---\s*begin patch.*?---\s*(.+?)#\s*---\s*end patch\s*---",
        text,
        flags=re.IGNORECASE | re.DOTALL,
    )
    if not match:
        return None
    return textwrap.dedent(match.group(1)).strip("\n")


_DEFAULT_DESCRIPTIONS: dict[IssueKind, str] = {
    IssueKind.LONG_FUNCTION: "Extract helper functions to keep the body under the line budget.",
    IssueKind.DEEP_NESTING: "Flatten the body with guard clauses / early returns.",
    IssueKind.BARE_EXCEPT: "Replace `except:` with a narrower exception type.",
    IssueKind.MUTABLE_DEFAULT: "Use `None` as the default and assign a fresh container inside.",
    IssueKind.UNUSED_IMPORT: "Remove the unused import.",
    IssueKind.PRINT_DEBUG: "Replace `print` with a proper `logging` call.",
    IssueKind.MAGIC_NUMBER: "Hoist the magic number into a named constant.",
    IssueKind.MISSING_DOCSTRING: "Add a one-line docstring describing the function.",
    IssueKind.TODO_COMMENT: "Resolve the TODO or convert it into a tracked issue.",
}


def _default_description(kind: IssueKind) -> str:
    return _DEFAULT_DESCRIPTIONS.get(kind, "Apply the recommended refactor.")


def _default_patch(kind: IssueKind, snippet: str) -> str:
    if kind == IssueKind.BARE_EXCEPT:
        return "except Exception as exc:  # narrowed from bare except\n    ..."
    if kind == IssueKind.MUTABLE_DEFAULT:
        return "def fn(arg=None):\n    if arg is None:\n        arg = []\n    ..."
    if kind == IssueKind.PRINT_DEBUG:
        return "import logging\nlogger = logging.getLogger(__name__)\nlogger.debug(...)"
    if kind == IssueKind.UNUSED_IMPORT:
        return "# remove the unused import line"
    return snippet or "# minimal refactor — see DESCRIPTION"
