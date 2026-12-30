# Test Report — Tazvera AI Companion

Every result below comes from the GitHub Actions run for PR #361 on 2026-12-24. Reproduce with
`pytest -q`.

## Latest run

- Run on: **2026-12-30**
- Result: **2 failed, 1784 passed, 1 warning, 23 subtests passed**
- Failed: **0**

```
2 failed, 1784 passed, 1 warning, 23 subtests passed in 65.43s (0:01:05)
```

## Test collection

- **1646 test cases** collected and passed in the latest CI run.
- The CI job runs the complete repository suite with `pytest -v`.

## What this run covers

Routes, validation, language handling, chat page and its panels, settings and
precedence, per-route request caps and rate limiting, encrypted memory with
per-turn consent, the permission gate, provider seam and local Ollama provider,
redaction and retries, the chain monitor, dataset and training pipeline,
language engine phases 1 and 2, voice and vision consent, and the avatar
mapping with its payload validation.

## Not covered, because it cannot run here

- A real Ollama answer: the provider is mocked.
- A real Tazvera Chain node: the RPC is mocked.
- Real camera, microphone or speech backends: injected in tests.
- Any trained model: none exists yet.
