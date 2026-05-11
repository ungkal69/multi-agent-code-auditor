# CodeAudit-MA

**Multi-Agent Code Quality Auditor** — a long-chain, multi-agent pipeline that
automatically scans a Python project for technical debt, prioritises issues
through chain-of-thought reasoning, generates minimal refactor patches, and
verifies them in a closed loop with the test suite.

> Built to showcase **long-chain inference + multi-agent collaboration**.
> Plug in any LLM (OpenAI-compatible, MiMo, local) or run fully offline
> with the bundled heuristic backend.

---

## Why

Manual code review is the dominant token sink for any team adopting AI coding
assistants: every developer pastes a slightly different prompt, drives
slightly different style fixes, and re-asks the model to verify its own
patches. CodeAudit-MA replaces that ad-hoc flow with a **deterministic
pipeline of four specialised agents**, so the model only handles the parts
that genuinely need reasoning — and every reasoning step has a fixed,
testable input/output contract.

## Architecture

```
ScannerAgent ──▶ AnalyzerAgent ──▶ FixGeneratorAgent ──▶ VerifierAgent
   AST sweep      long-chain         minimal patch         syntax + pytest
                  reasoning                                (closed loop)
```

See [`docs/architecture.md`](docs/architecture.md) for the full diagram and
per-agent contract.

| Agent              | Role                                                                 |
|--------------------|----------------------------------------------------------------------|
| `ScannerAgent`     | Deterministic AST sweep — flags long functions, deep nesting, bare `except`, mutable defaults, unused imports, debug `print`, missing docstrings, TODOs. |
| `AnalyzerAgent`    | LLM chain-of-thought: prioritises each issue (1–100), explains impact, emits a reasoning chain. |
| `FixGeneratorAgent`| LLM: proposes the smallest behaviour-preserving patch + confidence. |
| `VerifierAgent`    | Closed-loop check: validates each patched snippet with `ast`, then optionally runs `pytest`. |

All LLM calls go through `LLMBackend`. Two implementations ship out of the
box:

* `HeuristicBackend` — fully offline, deterministic, used in CI / demos.
* `OpenAICompatibleBackend` — any OpenAI-style endpoint (OpenAI, MiMo, vLLM,
  Ollama).

## Quickstart

```bash
# 1. install (editable + dev extras)
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"

# 2. run the bundled demo
python examples/demo.py

# 3. audit any Python file or directory
codeaudit audit path/to/your/project --json

# 4. start the web UI + JSON API
codeaudit serve
# open http://127.0.0.1:8000
```

## Wiring up a real LLM (OpenAI / MiMo)

```python
from codeaudit.llm.openai_backend import OpenAICompatibleBackend
from codeaudit.orchestrator import Orchestrator

llm = OpenAICompatibleBackend(
    model="mimo-7b-rl",                 # or any MiMo / OpenAI model id
    base_url="https://your-mimo-endpoint/v1",
    api_key="…",
)
report = Orchestrator(llm).run("path/to/project")
print(report.summary)
```

## HTTP API

```bash
curl -X POST http://127.0.0.1:8000/api/audit/snippet \
    -H "Content-Type: application/json" \
    -d '{"code": "def f(items=[]):\n    return items"}'
```

Endpoints:

| Method | Path                  | Description                          |
|--------|-----------------------|--------------------------------------|
| GET    | `/api/health`         | health probe                         |
| POST   | `/api/audit/snippet`  | audit an inline code snippet         |
| POST   | `/api/audit/upload`   | audit an uploaded `.py` or `.zip`    |
| GET    | `/`                   | minimal web UI (served from `frontend/`) |

## Testing

```bash
pytest -q
ruff check src tests
```

CI runs the same two commands; see `.github/workflows/ci.yml`.

## Project layout

```
src/codeaudit/
    agents/         # Scanner / Analyzer / FixGenerator / Verifier
    llm/            # backend interface + heuristic + OpenAI-compatible
    orchestrator.py # long-chain pipeline driver
    server.py       # FastAPI app + frontend mount
    cli.py          # `codeaudit audit` / `codeaudit serve`
frontend/           # vanilla HTML/CSS/JS UI
tests/              # pytest suite + sample fixtures
examples/demo.py    # one-shot offline demo
docs/architecture.md
```

## Licence

MIT.
