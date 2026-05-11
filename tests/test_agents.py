from codeaudit.agents.analyzer import AnalyzerAgent
from codeaudit.agents.fix_generator import FixGeneratorAgent
from codeaudit.agents.verifier import VerifierAgent
from codeaudit.llm.mock import HeuristicBackend
from codeaudit.models import CodeIssue, IssueKind, Severity


def _backend() -> HeuristicBackend:
    return HeuristicBackend()


def _issue(kind: IssueKind = IssueKind.BARE_EXCEPT) -> CodeIssue:
    return CodeIssue(
        kind=kind,
        file="example.py",
        line=10,
        message="example",
        snippet="try:\n    pass\nexcept:\n    pass",
        severity=Severity.HIGH,
    )


def test_analyzer_returns_chain_and_respects_severity_floor():
    analyzed = AnalyzerAgent(_backend()).analyze([_issue()])
    assert analyzed[0].priority >= 70  # severity HIGH floor
    assert analyzed[0].reasoning_chain  # non-empty chain


def test_fix_generator_produces_patch_and_confidence():
    analyzed = AnalyzerAgent(_backend()).analyze([_issue()])
    proposals = FixGeneratorAgent(_backend()).generate(analyzed)
    assert proposals[0].patched_snippet
    assert 0.0 <= proposals[0].confidence <= 1.0
    assert proposals[0].fix_description


def test_verifier_marks_valid_python_as_passed():
    analyzed = AnalyzerAgent(_backend()).analyze([_issue()])
    proposals = FixGeneratorAgent(_backend()).generate(analyzed)
    proposals[0].patched_snippet = "x = 1\n"  # force a syntactically valid snippet
    results = VerifierAgent(_backend()).verify(proposals)
    assert results[0].passed is True


def test_verifier_marks_invalid_python_as_failed():
    analyzed = AnalyzerAgent(_backend()).analyze([_issue()])
    proposals = FixGeneratorAgent(_backend()).generate(analyzed)
    proposals[0].patched_snippet = "def broken(\n"  # invalid syntax
    results = VerifierAgent(_backend()).verify(proposals)
    assert results[0].passed is False
