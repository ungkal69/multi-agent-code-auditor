"""Run the full multi-agent pipeline on the bundled sample fixture.

Usage::

    python examples/demo.py
"""

from __future__ import annotations

from pathlib import Path
from pprint import pp

from codeaudit.orchestrator import Orchestrator


def main() -> None:
    sample = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "sample_code" / "bad_code.py"
    report = Orchestrator().run(sample)
    print(report.summary)
    print()
    for idx, analyzed in enumerate(report.analyzed, start=1):
        issue = analyzed.issue
        print(f"[{idx:>2}] pri={analyzed.priority:>3}  {issue.kind.value:<20} {issue.file}:{issue.line}")
        for step in analyzed.reasoning_chain[:3]:
            print(f"      - {step}")
    print()
    print("Proposals:")
    pp([p.fix_description for p in report.proposals])


if __name__ == "__main__":
    main()
