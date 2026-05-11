"""Typer-based CLI entrypoint."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from codeaudit.orchestrator import Orchestrator

app = typer.Typer(add_completion=False, help="Multi-Agent Code Quality Auditor.")
console = Console()


@app.command()
def audit(
    target: Path = typer.Argument(..., exists=True, help="File or directory to audit."),
    json_out: bool = typer.Option(False, "--json", help="Print the full report as JSON."),
    run_tests: bool = typer.Option(False, "--run-tests", help="Run pytest for closed-loop verification."),
    tests_path: Path | None = typer.Option(None, "--tests-path", help="Pytest target path."),
    max_issues: int = typer.Option(50, "--max-issues", help="Truncate scanner output to N issues."),
) -> None:
    """Run the full multi-agent audit pipeline on TARGET."""
    orch = Orchestrator(max_issues=max_issues)
    report = orch.run(target, run_tests=run_tests, tests_path=tests_path)

    if json_out:
        typer.echo(json.dumps(report.model_dump(mode="json"), indent=2))
        return

    console.rule("[bold]CodeAudit-MA")
    console.print(f"[bold cyan]Target:[/] {report.target}")
    console.print(f"[bold cyan]Backend:[/] {report.extra.get('llm_backend')}")
    console.print(f"[bold cyan]Summary:[/] {report.summary}\n")

    if not report.analyzed:
        return

    table = Table(title="Top issues", show_lines=True)
    table.add_column("#", justify="right", no_wrap=True)
    table.add_column("Pri", justify="right")
    table.add_column("Kind")
    table.add_column("Location")
    table.add_column("Confidence", justify="right")
    table.add_column("Verified", justify="center")
    table.add_column("Description")

    for i, (analyzed, proposal, verification) in enumerate(
        zip(report.analyzed, report.proposals, report.verifications, strict=True),
        start=1,
    ):
        issue = analyzed.issue
        table.add_row(
            str(i),
            str(analyzed.priority),
            issue.kind.value,
            f"{issue.file}:{issue.line}",
            f"{proposal.confidence:.2f}",
            "yes" if verification.passed else "no",
            proposal.fix_description,
        )
    console.print(table)


@app.command()
def serve(
    host: str = typer.Option("127.0.0.1", help="Bind host."),
    port: int = typer.Option(8000, help="Bind port."),
) -> None:
    """Start the FastAPI server (frontend + JSON API)."""
    import uvicorn

    uvicorn.run("codeaudit.server:app", host=host, port=port, reload=False)


if __name__ == "__main__":  # pragma: no cover
    app()
