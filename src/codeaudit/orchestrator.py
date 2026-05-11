"""Pipeline orchestrator that chains all four agents together."""

from __future__ import annotations

import time
from pathlib import Path

from codeaudit.agents import (
    AnalyzerAgent,
    FixGeneratorAgent,
    ScannerAgent,
    VerifierAgent,
)
from codeaudit.llm.base import LLMBackend
from codeaudit.llm.mock import HeuristicBackend
from codeaudit.models import AuditReport


class Orchestrator:
    """Coordinates Scanner -> Analyzer -> FixGenerator -> Verifier.

    This is the long-chain inference loop: each agent's output becomes the
    next agent's input, and the final :class:`AuditReport` summarises the
    whole closed-loop pass.
    """

    def __init__(
        self,
        llm: LLMBackend | None = None,
        *,
        max_issues: int = 50,
    ) -> None:
        self.llm = llm or HeuristicBackend()
        self.max_issues = max_issues
        self.scanner = ScannerAgent(self.llm)
        self.analyzer = AnalyzerAgent(self.llm)
        self.fixer = FixGeneratorAgent(self.llm)
        self.verifier = VerifierAgent(self.llm)

    def run(
        self,
        target: str | Path,
        *,
        run_tests: bool = False,
        tests_path: str | Path | None = None,
    ) -> AuditReport:
        start = time.perf_counter()
        raw_issues = self.scanner.scan_path(target)
        truncated = raw_issues[: self.max_issues]
        analyzed = self.analyzer.analyze(truncated)
        proposals = self.fixer.generate(analyzed)
        verifications = self.verifier.verify(
            proposals,
            run_tests=run_tests,
            tests_path=tests_path,
        )

        elapsed = time.perf_counter() - start
        summary = _build_summary(len(raw_issues), analyzed, verifications, elapsed)
        return AuditReport(
            target=str(target),
            issues_found=len(raw_issues),
            analyzed=analyzed,
            proposals=proposals,
            verifications=verifications,
            summary=summary,
            elapsed_seconds=round(elapsed, 3),
            extra={
                "llm_backend": self.llm.name,
                "truncated": len(raw_issues) > self.max_issues,
            },
        )


def _build_summary(total, analyzed, verifications, elapsed) -> str:  # type: ignore[no-untyped-def]
    if not analyzed:
        return f"No issues detected ({elapsed:.2f}s)."
    top = analyzed[0]
    passed = sum(1 for v in verifications if v.passed)
    return (
        f"Scanned {total} issue(s); analyzed {len(analyzed)}; "
        f"{passed}/{len(verifications)} proposed fixes verified. "
        f"Top priority: {top.issue.kind.value} at {top.issue.file}:{top.issue.line} "
        f"(priority {top.priority}). Elapsed {elapsed:.2f}s."
    )
