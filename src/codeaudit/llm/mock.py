"""Deterministic heuristic backend.

This backend lets the whole multi-agent pipeline run without any external API
access, which makes the project demoable offline, CI-friendly, and useful for
integration tests. Production users plug in a real LLM (MiMo, OpenAI, …) by
subclassing :class:`LLMBackend`.
"""

from __future__ import annotations

import hashlib
import textwrap

from codeaudit.llm.base import LLMBackend, LLMMessage


class HeuristicBackend(LLMBackend):
    """Returns canned-but-context-aware responses based on prompt keywords."""

    name = "heuristic"

    def chat(self, messages: list[LLMMessage], *, temperature: float = 0.2) -> str:
        user_msg = next((m.content for m in reversed(messages) if m.role == "user"), "")
        system_msg = next((m.content for m in messages if m.role == "system"), "")
        digest = hashlib.sha1(user_msg.encode("utf-8", "ignore")).hexdigest()[:6]

        low = (system_msg + "\n" + user_msg).lower()
        if "prioritize" in low or "impact" in low:
            return self._priority_response(user_msg, digest)
        if "fix" in low or "patch" in low or "refactor" in low:
            return self._fix_response(user_msg, digest)
        if "verify" in low or "test plan" in low:
            return self._verify_response(user_msg, digest)
        return self._generic_response(user_msg, digest)

    @staticmethod
    def _priority_response(prompt: str, digest: str) -> str:
        priority = 30 + (int(digest, 16) % 60)
        return textwrap.dedent(
            f"""
            PRIORITY: {priority}
            IMPACT: This issue raises maintenance cost and risks regressions
            because the affected pattern is exercised by hot paths in typical
            workloads. Resolving it improves readability and unlocks safer
            future refactors.
            CHAIN:
            1. Identify the smell and the code path it sits on.
            2. Estimate blast radius (callers, tests, public API).
            3. Compare against project conventions to pick the minimal fix.
            4. Decide whether a fix is safe to auto-apply or needs review.
            """
        ).strip()

    @staticmethod
    def _fix_response(prompt: str, digest: str) -> str:
        return textwrap.dedent(
            f"""
            DESCRIPTION: Replace the smelly pattern with a minimal, idiomatic
            rewrite that preserves behavior. Keep the public signature stable
            and avoid hidden state changes.
            CONFIDENCE: 0.78
            PATCH:
            # --- begin patch ({digest}) ---
            # rewritten block goes here
            # --- end patch ---
            """
        ).strip()

    @staticmethod
    def _verify_response(prompt: str, digest: str) -> str:
        return textwrap.dedent(
            f"""
            PLAN:
            - Run targeted unit tests around the modified function.
            - Re-run the static scanner to confirm the smell is gone.
            - Smoke-test one integration path that exercises the change.
            NOTES: ok ({digest})
            """
        ).strip()

    @staticmethod
    def _generic_response(prompt: str, digest: str) -> str:
        return f"OK ({digest}): {prompt[:120]}"
