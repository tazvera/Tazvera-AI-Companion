# Test Report — Tazvera AI Companion

Every number below comes from an actual run of this repository, not from
expectations. Reproduce it with `pytest -q`.

## Latest run

- Date: 2026-12-16
- Result: **472 passed, 1 warning, 23 subtests passed**
- Command: `pytest -q`

```
472 passed, 1 warning, 23 subtests passed in 2.09s
```

## What the suite covers

| Area | Test file |
| --- | --- |
| Routes, validation, language, health | `test_main.py` |
| Settings, parsing, precedence | `test_config.py` |
| App factory and settings wiring | `test_app_config.py` |
| Provider seam, fake provider, 503 | `test_brain.py` |
| Local Ollama provider, loopback rules | `test_local_provider.py` |
| Runtime probe, redaction, verify script | `test_runtime_health.py` |
| Secret scrubbing and retries | `test_resilience.py` |
| Sensitive intent, memory context | `test_intent.py` |
| Encrypted memory, consent | `test_memory.py` |
| Permission gate, client key | `test_permissions.py` |
| Rate limiting, body caps | `test_ratelimit.py` |
| Per-route caps, frame cap | `test_request_limits.py` |
| Chain monitor, method allow-list | `test_chain.py` |
| Dataset validation and export | `test_dataset.py` |
| Training records, gates, manifest | `test_training_records.py`, `test_training_evaluator.py`, `test_training_pipeline.py` |
| Language engine phase 1 and 2 | `test_language_engine.py`, `test_language_engine_phase2.py` |
| Voice and vision consent | `test_voice.py`, `test_vision.py` |

## Not covered, because it does not run here

- A real Ollama answer: the provider is mocked. `scripts/verify_local_runtime.py`
  is the way to test it on a machine that has a model.
- A real Tazvera Chain node: the RPC is mocked.
- Real camera, microphone, or speech backends: injected in tests.
- Any trained model: none exists yet.
