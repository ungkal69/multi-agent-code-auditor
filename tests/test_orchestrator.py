from pathlib import Path

from codeaudit.llm.mock import HeuristicBackend
from codeaudit.orchestrator import Orchestrator

FIXTURES = Path(__file__).parent / "fixtures" / "sample_code"


def test_orchestrator_end_to_end_on_bad_code():
    report = Orchestrator(HeuristicBackend()).run(FIXTURES / "bad_code.py")
    assert report.issues_found > 0
    assert len(report.analyzed) == len(report.proposals) == len(report.verifications)

    priorities = [a.priority for a in report.analyzed]
    assert priorities == sorted(priorities, reverse=True)
    assert all(p.confidence >= 0.0 for p in report.proposals)
    assert any(v.passed for v in report.verifications)
    assert report.extra["llm_backend"] == "heuristic"


def test_orchestrator_returns_clean_summary_for_good_code():
    report = Orchestrator(HeuristicBackend()).run(FIXTURES / "good_code.py")
    assert "No issues detected" in report.summary or report.issues_found <= 1


def test_orchestrator_caps_issues_at_max_issues():
    orch = Orchestrator(HeuristicBackend(), max_issues=2)
    report = orch.run(FIXTURES / "bad_code.py")
    assert len(report.analyzed) <= 2
    assert report.extra["truncated"] is True
