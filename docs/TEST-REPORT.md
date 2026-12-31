# Test Report — Tazvera AI Companion

This records the latest completed GitHub Actions test run for PR #588. Reproduce with
`pytest -q`.

## Latest run

- Run on: **2026-12-31**
- Result: **8 failed, 2501 passed, 1 warning, 37 subtests passed**
- Failed: **8**

```
8 failed, 2501 passed, 1 warning, 37 subtests passed in 96.91s (0:01:36)
```

## Test collection

- **2509 test cases** collected in the latest CI run; 8 failed and 2501 passed.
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
