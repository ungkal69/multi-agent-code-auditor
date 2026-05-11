from pathlib import Path

from codeaudit.agents.scanner import ScannerAgent
from codeaudit.llm.mock import HeuristicBackend
from codeaudit.models import IssueKind

FIXTURES = Path(__file__).parent / "fixtures" / "sample_code"


def _scanner() -> ScannerAgent:
    return ScannerAgent(HeuristicBackend())


def test_scanner_flags_bare_except_and_mutable_default():
    issues = _scanner().scan_file(FIXTURES / "bad_code.py")
    kinds = {issue.kind for issue in issues}
    assert IssueKind.BARE_EXCEPT in kinds
    assert IssueKind.MUTABLE_DEFAULT in kinds
    assert IssueKind.PRINT_DEBUG in kinds
    assert IssueKind.UNUSED_IMPORT in kinds


def test_scanner_flags_long_and_deeply_nested_functions():
    issues = _scanner().scan_file(FIXTURES / "bad_code.py")
    kinds = {issue.kind for issue in issues}
    assert IssueKind.LONG_FUNCTION in kinds
    assert IssueKind.DEEP_NESTING in kinds


def test_scanner_clean_file_has_no_serious_issues():
    issues = _scanner().scan_file(FIXTURES / "good_code.py")
    serious = [i for i in issues if i.kind not in {IssueKind.MISSING_DOCSTRING}]
    assert serious == []


def test_scanner_handles_syntax_errors_gracefully(tmp_path: Path):
    broken = tmp_path / "broken.py"
    broken.write_text("def oops(\n", encoding="utf-8")
    issues = _scanner().scan_file(broken)
    assert any("SyntaxError" in i.message for i in issues)
