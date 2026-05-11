"""ScannerAgent — AST-based static scan for common code smells."""

from __future__ import annotations

import ast
from pathlib import Path

from codeaudit.agents.base import Agent
from codeaudit.models import CodeIssue, IssueKind, Severity

# Heuristic thresholds; deliberately conservative.
_MAX_FUNC_LINES = 40
_MAX_NESTING_DEPTH = 4


class ScannerAgent(Agent):
    """Walks Python source files and yields :class:`CodeIssue` records.

    The scanner is intentionally deterministic (AST-based) — LLM-driven
    review is left to the Analyzer / FixGenerator stages where reasoning
    quality matters more than enumeration speed.
    """

    name = "scanner"

    def scan_path(self, path: str | Path) -> list[CodeIssue]:
        target = Path(path)
        files: list[Path]
        if target.is_dir():
            files = sorted(p for p in target.rglob("*.py") if "site-packages" not in p.parts)
        elif target.is_file():
            files = [target]
        else:
            raise FileNotFoundError(f"Target not found: {target}")

        issues: list[CodeIssue] = []
        for file in files:
            issues.extend(self.scan_file(file))
        return issues

    def scan_file(self, file: Path) -> list[CodeIssue]:
        source = file.read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(source, filename=str(file))
        except SyntaxError as exc:
            return [
                CodeIssue(
                    kind=IssueKind.TODO_COMMENT,
                    file=str(file),
                    line=exc.lineno or 1,
                    message=f"SyntaxError: {exc.msg}",
                    severity=Severity.CRITICAL,
                )
            ]

        issues: list[CodeIssue] = []
        lines = source.splitlines()
        issues.extend(self._scan_text(file, lines))
        issues.extend(self._scan_ast(file, tree, lines))
        return issues

    @staticmethod
    def _scan_text(file: Path, lines: list[str]) -> list[CodeIssue]:
        issues: list[CodeIssue] = []
        for idx, raw in enumerate(lines, start=1):
            stripped = raw.strip()
            if stripped.startswith("print(") or stripped.startswith("print "):
                issues.append(
                    CodeIssue(
                        kind=IssueKind.PRINT_DEBUG,
                        file=str(file),
                        line=idx,
                        message="Debug `print` left in source — prefer the `logging` module.",
                        snippet=raw,
                        severity=Severity.LOW,
                    )
                )
            if "TODO" in stripped or "FIXME" in stripped:
                issues.append(
                    CodeIssue(
                        kind=IssueKind.TODO_COMMENT,
                        file=str(file),
                        line=idx,
                        message="Unresolved TODO/FIXME comment.",
                        snippet=raw,
                        severity=Severity.LOW,
                    )
                )
        return issues

    def _scan_ast(self, file: Path, tree: ast.AST, lines: list[str]) -> list[CodeIssue]:
        issues: list[CodeIssue] = []
        imported_names: dict[str, int] = {}
        used_names: set[str] = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
                issues.extend(self._scan_function(file, node, lines))
            elif isinstance(node, ast.ExceptHandler) and node.type is None:
                issues.append(
                    CodeIssue(
                        kind=IssueKind.BARE_EXCEPT,
                        file=str(file),
                        line=node.lineno,
                        message="Bare `except:` catches BaseException — narrow the type.",
                        severity=Severity.HIGH,
                    )
                )
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    imported_names[alias.asname or alias.name.split(".")[0]] = node.lineno
            elif isinstance(node, ast.ImportFrom):
                if node.module == "__future__":
                    continue
                for alias in node.names:
                    if alias.name == "*":
                        continue
                    imported_names[alias.asname or alias.name] = node.lineno
            elif isinstance(node, ast.Name):
                used_names.add(node.id)
            elif isinstance(node, ast.Attribute):
                if isinstance(node.value, ast.Name):
                    used_names.add(node.value.id)

        for name, line_no in imported_names.items():
            if name not in used_names:
                issues.append(
                    CodeIssue(
                        kind=IssueKind.UNUSED_IMPORT,
                        file=str(file),
                        line=line_no,
                        message=f"Imported name `{name}` is never used.",
                        severity=Severity.LOW,
                    )
                )
        return issues

    def _scan_function(
        self,
        file: Path,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
        lines: list[str],
    ) -> list[CodeIssue]:
        issues: list[CodeIssue] = []
        end_line = getattr(node, "end_lineno", node.lineno) or node.lineno
        length = end_line - node.lineno + 1
        if length > _MAX_FUNC_LINES:
            issues.append(
                CodeIssue(
                    kind=IssueKind.LONG_FUNCTION,
                    file=str(file),
                    line=node.lineno,
                    end_line=end_line,
                    message=(
                        f"Function `{node.name}` is {length} lines long (> {_MAX_FUNC_LINES}); "
                        "consider extracting helpers."
                    ),
                    severity=Severity.MEDIUM,
                )
            )

        depth = _max_block_depth(node)
        if depth > _MAX_NESTING_DEPTH:
            issues.append(
                CodeIssue(
                    kind=IssueKind.DEEP_NESTING,
                    file=str(file),
                    line=node.lineno,
                    end_line=end_line,
                    message=(
                        f"Function `{node.name}` reaches nesting depth {depth} "
                        f"(> {_MAX_NESTING_DEPTH}); flatten with guard clauses."
                    ),
                    severity=Severity.MEDIUM,
                )
            )

        for default in node.args.defaults:
            if isinstance(default, ast.List | ast.Dict | ast.Set):
                issues.append(
                    CodeIssue(
                        kind=IssueKind.MUTABLE_DEFAULT,
                        file=str(file),
                        line=node.lineno,
                        message=(
                            f"Function `{node.name}` uses a mutable default argument — "
                            "use `None` and assign inside the body."
                        ),
                        severity=Severity.HIGH,
                    )
                )
                break

        if ast.get_docstring(node) is None and not node.name.startswith("_"):
            issues.append(
                CodeIssue(
                    kind=IssueKind.MISSING_DOCSTRING,
                    file=str(file),
                    line=node.lineno,
                    message=f"Public function `{node.name}` is missing a docstring.",
                    severity=Severity.LOW,
                )
            )

        return issues


def _max_block_depth(node: ast.AST, depth: int = 0) -> int:
    nested_types = (
        ast.For,
        ast.While,
        ast.If,
        ast.With,
        ast.Try,
        ast.AsyncFor,
        ast.AsyncWith,
    )
    best = depth
    for child in ast.iter_child_nodes(node):
        child_depth = depth + 1 if isinstance(child, nested_types) else depth
        best = max(best, _max_block_depth(child, child_depth))
    return best
