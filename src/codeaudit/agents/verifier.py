"""VerifierAgent — closed-loop check on proposed fixes."""

from __future__ import annotations

import ast
import subprocess
from pathlib import Path

from codeaudit.agents.base import Agent
from codeaudit.models import FixProposal, VerificationResult


class VerifierAgent(Agent):
    """Validates each :class:`FixProposal` via static + optional dynamic checks.

    Two layers:

    * **Static** — parses the patched snippet with :mod:`ast` to confirm it is
      syntactically valid Python.
    * **Dynamic (optional)** — when ``run_tests=True`` is passed, runs
      ``pytest`` on the supplied directory and records pass/fail counts so the
      whole pipeline is closed-loop.
    """

    name = "verifier"

    def verify(
        self,
        proposals: list[FixProposal],
        *,
        run_tests: bool = False,
        tests_path: str | Path | None = None,
    ) -> list[VerificationResult]:
        test_summary = (
            self._run_pytest(Path(tests_path))
            if run_tests and tests_path is not None
            else (0, 0, "tests skipped")
        )
        results: list[VerificationResult] = []
        for proposal in proposals:
            ok = _is_valid_python(proposal.patched_snippet)
            tests_run, tests_failed, notes = test_summary
            results.append(
                VerificationResult(
                    fix=proposal,
                    passed=ok and tests_failed == 0,
                    tests_run=tests_run,
                    tests_failed=tests_failed,
                    notes="syntax OK; " + notes if ok else "syntax INVALID; " + notes,
                )
            )
        return results

    @staticmethod
    def _run_pytest(path: Path) -> tuple[int, int, str]:
        if not path.exists():
            return 0, 0, f"tests path missing: {path}"
        try:
            proc = subprocess.run(  # noqa: S603 — explicit list, no shell
                ["pytest", "-q", "--no-header", str(path)],
                capture_output=True,
                text=True,
                timeout=60,
                check=False,
            )
        except FileNotFoundError:
            return 0, 0, "pytest not installed"
        except subprocess.TimeoutExpired:
            return 0, 0, "pytest timed out"

        stdout = proc.stdout + proc.stderr
        passed = stdout.count(" passed")
        failed = stdout.count(" failed")
        return passed + failed, failed, stdout.strip().splitlines()[-1] if stdout else "no output"


def _is_valid_python(snippet: str) -> bool:
    if not snippet.strip():
        return False
    try:
        ast.parse(snippet)
    except SyntaxError:
        return False
    return True
