# Project File List — Tazvera AI Companion v0.1.0

Total files: **58** · total lines: **8874**

Every file below is part of the delivered project. Files that are not
needed are not included: no `.git`, no virtualenv, no cache, no real `.env`.

| # | File | Lines | Status | Purpose |
| --- | --- | --- | --- | --- |
| 1 | `.env.example` | 42 | unchanged from main | Template for local environment variables. Contains no real secrets. |
| 2 | `.github/workflows/tests.yml` | 32 | unchanged from main | CI: installs dev requirements and runs pytest on every push and PR to main. |
| 3 | `.gitignore` | 23 | unchanged from main | Keeps `.env`, caches, virtualenvs and OS files out of Git. |
| 4 | `.pytest_cache/.gitignore` | 2 | unchanged from main |  |
| 5 | `.pytest_cache/CACHEDIR.TAG` | 4 | unchanged from main |  |
| 6 | `.pytest_cache/README.md` | 8 | unchanged from main |  |
| 7 | `.pytest_cache/v/cache/lastfailed` | 1 | unchanged from main |  |
| 8 | `.pytest_cache/v/cache/nodeids` | 405 | unchanged from main |  |
| 9 | `README.md` | 220 | modified | What the project is, what works, what does not, how to run and test it. |
| 10 | `brain.py` | 187 | unchanged from main | AI Brain interface, `BrainError`, default `none` provider and strict provider selection. |
| 11 | `chain_intelligence.py` | 187 | unchanged from main | Read-only chain monitor: loopback RPC, method allow-list, health alerts. |
| 12 | `config.py` | 151 | unchanged from main | `Settings` dataclass and `load_settings()`: env + `.env` parsing, safe defaults, strict booleans, hidden secret. |
| 13 | `dataset.py` | 157 | unchanged from main | Training-sample validation, secret scrubbing, deduplicated JSONL export, seed set. |
| 14 | `docs/PROJECT-FILES.md` | 64 | unchanged from main | This file list. |
| 15 | `docs/SECURITY-ARCHITECTURE.md` | 114 | unchanged from main | Security and privacy requirements plus an implementation-status table. |
| 16 | `docs/SOVEREIGN_AI_ROADMAP.md` | 106 | unchanged from main | Self-hosted AI plan: architecture, phases, dataset, hardware, safety rules. |
| 17 | `docs/TEST-REPORT.md` | 156 | unchanged from main | Latest test run output and known gaps. |
| 18 | `docs/UNIVERSAL-LANGUAGE-ENGINE.md` | 14 | unchanged from main | Design notes for the language engine. |
| 19 | `docs/roadmap.html` | 382 | unchanged from main | Self-contained roadmap page with a language switch (English, Hindi, Marathi). |
| 20 | `errors.py` | 17 | unchanged from main | BrainError and AIProviderError, shared by providers without an import cycle. |
| 21 | `language_engine/__init__.py` | 34 | modified | Package exports for the language engine. |
| 22 | `language_engine/brain_bridge.py` | 67 | modified | Turns a detection result into a prompt directive for the brain. |
| 23 | `language_engine/calibration.py` | 112 | new | Empirical confidence calibration from labelled samples. |
| 24 | `language_engine/detector.py` | 403 | modified | Script segmentation, lexicon scoring, confidence and confirmation prompt. |
| 25 | `language_engine/evaluation.py` | 258 | new | 20-language evaluation set, scoring and calibration report. |
| 26 | `language_engine/models.py` | 86 | modified | Detection result, candidate, span and voice-hook contracts. |
| 27 | `language_engine/profiles.py` | 177 | modified | Unicode script ranges and per-script lexicons. |
| 28 | `local_provider.py` | 269 | unchanged from main | Ollama on loopback: URL guard, no auto-download, timeout, safe outage errors. |
| 29 | `main.py` | 506 | unchanged from main | FastAPI app: `create_app()` factory, `/`, `/health`, `/chat`, request validation, language resolution. |
| 30 | `memory.py` | 191 | unchanged from main | Fernet-encrypted SQLite memory store; consent required, key validated, delete and wipe. |
| 31 | `permissions.py` | 125 | unchanged from main | Two-step action gate: pending → approve/reject, handler runs once, unregistered types refused. |
| 32 | `ratelimit.py` | 71 | unchanged from main | In-memory fixed-window rate limiter with pruning; no key is logged or persisted. |
| 33 | `redact.py` | 36 | unchanged from main | Literal and pattern-based secret scrubbing, shared by the brain and providers. |
| 34 | `requirements-dev.txt` | 3 | unchanged from main | Runtime dependencies plus pytest and httpx. |
| 35 | `requirements.txt` | 5 | unchanged from main | Runtime dependencies with version ranges. |
| 36 | `scripts/verify_local_runtime.py` | 96 | unchanged from main | Safe local Ollama check: reachability, installed models, optional trilingual prompt. |
| 37 | `test_app_config.py` | 111 | unchanged from main | App/settings integration, explicit-vs-environment precedence, secret-leak tests. |
| 38 | `test_brain.py` | 163 | unchanged from main | Provider seam tests: fake provider, language passing, 503 path, no detail leak, health state. |
| 39 | `test_chain.py` | 244 | unchanged from main | Loopback and method rules, node outages, /chain/status behaviour. |
| 40 | `test_config.py` | 219 | unchanged from main | Settings parsing: defaults, normalisation, boolean values, `.env` precedence, immutability. |
| 41 | `test_dataset.py` | 127 | unchanged from main | Language, secret, dedup and seed rules, CLI export. |
| 42 | `test_intent.py` | 219 | unchanged from main | Sensitive-intent detection, memory context and prompt builders, approval flow over HTTP. |
| 43 | `test_language_engine.py` | 147 | modified | Script spans, confidence, code-mixing, voice hook, offline-import check. |
| 44 | `test_language_engine_phase2.py` | 124 | new | Calibration, evaluation accuracy, code-mixed and confirmation behaviour. |
| 45 | `test_local_provider.py` | 382 | unchanged from main | Loopback rules, outage paths, prompt payload, local model through /chat. |
| 46 | `test_main.py` | 213 | unchanged from main | Routes, validation, language handling, health honesty, secret-leak tests. |
| 47 | `test_memory.py` | 214 | unchanged from main | Key validation, consent, encryption at rest, wrong key, delete/wipe, memory endpoints. |
| 48 | `test_permissions.py` | 192 | unchanged from main | Gate lifecycle over HTTP, unhandled action types, client-key enforcement. |
| 49 | `test_ratelimit.py` | 185 | unchanged from main | Limiter unit tests, 429 behaviour, Retry-After, body cap, per-app isolation. |
| 50 | `test_resilience.py` | 182 | unchanged from main | Secret redaction, retry policy, 503 without leaks, archive language cases. |
| 51 | `test_runtime_health.py` | 221 | unchanged from main | Runtime probe, no-download guarantee, redaction patterns, verify script. |
| 52 | `test_training_evaluator.py` | 152 | unchanged from main | Script, refusal and leak checks, promotion gate. |
| 53 | `test_training_pipeline.py` | 160 | unchanged from main | Config rules, manifest hashes, reproducible split, offline imports. |
| 54 | `test_training_records.py` | 231 | unchanged from main | Record validation, privacy patterns, fingerprints, split and seeds. |
| 55 | `training/__init__.py` | 5 | unchanged from main | Training package marker and scope note. |
| 56 | `training/evaluator.py` | 206 | unchanged from main | Evaluation gates: language script, keywords, refusal, leak-free, promotion rule. |
| 57 | `training/pipeline.py` | 154 | unchanged from main | Training config validation, workspace JSONL and hashed manifest. |
| 58 | `training/records.py` | 312 | unchanged from main | Curated records: categories, quality, script and privacy rules, dedup, split. |
