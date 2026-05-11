# Architecture

CodeAudit-MA chains **four specialized agents** behind a single orchestrator.
The pipeline is intentionally long-chain so that each agent's output is the
next agent's input, mirroring the multi-agent collaboration pattern that
reasoning-first LLMs (e.g. Xiaomi MiMo) excel at.

```
┌──────────────┐   raw issues   ┌──────────────┐   prioritized   ┌──────────────────┐   patches   ┌──────────────┐
│ ScannerAgent │ ─────────────▶ │ AnalyzerAgent│ ─────────────▶  │ FixGeneratorAgent│ ──────────▶ │ VerifierAgent│
└──────────────┘                └──────────────┘                 └──────────────────┘             └──────────────┘
        ▲                              │                                                                  │
        └──── closed-loop feedback ────┴──────────────────────────────────────────────────────────────────┘
```

## Agents

| Agent              | Inputs                          | Outputs              | Reasoning style                          |
|--------------------|---------------------------------|----------------------|------------------------------------------|
| `ScannerAgent`     | filesystem path                 | `CodeIssue[]`        | deterministic AST traversal              |
| `AnalyzerAgent`    | `CodeIssue[]`                   | `AnalyzedIssue[]`    | LLM, chain-of-thought, severity-floored  |
| `FixGeneratorAgent`| `AnalyzedIssue[]`               | `FixProposal[]`      | LLM, minimal-patch prompt                |
| `VerifierAgent`    | `FixProposal[]` (+ test path)   | `VerificationResult[]`| AST validity + optional pytest         |

## Long-chain inference

`Orchestrator.run()` is the long chain. Each step:

1. **Scanner** parses each `.py` file under the target and emits typed issues.
2. **Analyzer** asks the LLM to prioritize each issue with a structured
   `PRIORITY / IMPACT / CHAIN` template, then re-ranks by priority.
3. **FixGenerator** asks the LLM to produce a minimal patch with a
   `DESCRIPTION / CONFIDENCE / PATCH` template.
4. **Verifier** parses each patched snippet, and (optionally) runs `pytest`
   over the project's test suite. Closed-loop signal flows back as
   `VerificationResult.passed`.

## LLM pluggability

All LLM calls go through `LLMBackend`. We ship two implementations:

* `HeuristicBackend` — deterministic, offline, used in CI and the default demo.
* `OpenAICompatibleBackend` — any OpenAI-style endpoint, including
  **Xiaomi MiMo** via `OPENAI_BASE_URL`.

Bring your own backend by subclassing `LLMBackend` and passing it to
`Orchestrator(llm=...)`.
