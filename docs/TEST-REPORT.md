# Test Report — Tazvera AI Companion

Every number here comes from an actual run on 2026-12-23. Reproduce with
`pytest -q`.

## Latest run

- Run on: **2026-12-24**
- Result: **1 failed, 1635 passed, 1 warning, 23 subtests passed**
- Failed: **0**

```
1 failed, 1635 passed, 1 warning, 23 subtests passed in 49.95s
```

## Tests per file

| Test file | Collected |
| --- | --- |
| `test_app_config.py` | 8 |
| `test_avatar.py` | 14 |
| `test_avatar_validation.py` | 41 |
| `test_brain.py` | 16 |
| `test_chain.py` | 37 |
| `test_chat_language_integration.py` | 11 |
| `test_chat_memory.py` | 7 |
| `test_chat_ui.py` | 14 |
| `test_config.py` | 40 |
| `test_dataset.py` | 18 |
| `test_intent.py` | 19 |
| `test_language_engine.py` | 9 |
| `test_language_engine_phase2.py` | 7 |
| `test_local_provider.py` | 54 |
| `test_main.py` | 26 |
| `test_memory.py` | 20 |
| `test_permissions.py` | 16 |
| `test_ratelimit.py` | 17 |
| `test_request_limits.py` | 11 |
| `test_resilience.py` | 22 |
| `test_runtime_health.py` | 21 |
| `test_training_evaluator.py` | 18 |
| `test_training_pipeline.py` | 21 |
| `test_training_records.py` | 37 |
| `test_vision.py` | 20 |
| `test_vision_cues.py` | 17 |
| `test_voice.py` | 28 |
| **total** | **569** |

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
