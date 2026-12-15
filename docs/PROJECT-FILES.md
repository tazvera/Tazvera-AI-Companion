# Project File List — Tazvera AI Companion v0.1.0

Total files: **41** · total lines: **5917**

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
| 8 | `.pytest_cache/v/cache/nodeids` | 292 | unchanged from main |  |
| 9 | `README.md` | 198 | modified | What the project is, what works, what does not, how to run and test it. |
| 10 | `brain.py` | 187 | modified | AI Brain interface, `BrainError`, default `none` provider and strict provider selection. |
| 11 | `chain_intelligence.py` | 187 | unchanged from main | Read-only chain monitor: loopback RPC, method allow-list, health alerts. |
| 12 | `config.py` | 151 | unchanged from main | `Settings` dataclass and `load_settings()`: env + `.env` parsing, safe defaults, strict booleans, hidden secret. |
| 13 | `dataset.py` | 157 | unchanged from main | Training-sample validation, secret scrubbing, deduplicated JSONL export, seed set. |
| 14 | `docs/PROJECT-FILES.md` | 47 | unchanged from main | This file list. |
| 15 | `docs/SECURITY-ARCHITECTURE.md` | 114 | modified | Security and privacy requirements plus an implementation-status table. |
| 16 | `docs/SOVEREIGN_AI_ROADMAP.md` | 106 | unchanged from main | Self-hosted AI plan: architecture, phases, dataset, hardware, safety rules. |
| 17 | `docs/TEST-REPORT.md` | 156 | unchanged from main | Latest test run output and known gaps. |
| 18 | `docs/roadmap.html` | 382 | unchanged from main | Self-contained roadmap page with a language switch (English, Hindi, Marathi). |
| 19 | `errors.py` | 17 | unchanged from main | BrainError and AIProviderError, shared by providers without an import cycle. |
| 20 | `local_provider.py` | 226 | modified | Ollama on loopback: URL guard, no auto-download, timeout, safe outage errors. |
| 21 | `main.py` | 489 | modified | FastAPI app: `create_app()` factory, `/`, `/health`, `/chat`, request validation, language resolution. |
| 22 | `memory.py` | 191 | unchanged from main | Fernet-encrypted SQLite memory store; consent required, key validated, delete and wipe. |
| 23 | `permissions.py` | 125 | unchanged from main | Two-step action gate: pending → approve/reject, handler runs once, unregistered types refused. |
| 24 | `ratelimit.py` | 71 | unchanged from main | In-memory fixed-window rate limiter with pruning; no key is logged or persisted. |
| 25 | `redact.py` | 36 | new | Literal and pattern-based secret scrubbing, shared by the brain and providers. |
| 26 | `requirements-dev.txt` | 3 | unchanged from main | Runtime dependencies plus pytest and httpx. |
| 27 | `requirements.txt` | 5 | unchanged from main | Runtime dependencies with version ranges. |
| 28 | `scripts/verify_local_runtime.py` | 96 | new | Safe local Ollama check: reachability, installed models, optional trilingual prompt. |
| 29 | `test_app_config.py` | 111 | unchanged from main | App/settings integration, explicit-vs-environment precedence, secret-leak tests. |
| 30 | `test_brain.py` | 163 | unchanged from main | Provider seam tests: fake provider, language passing, 503 path, no detail leak, health state. |
| 31 | `test_chain.py` | 244 | unchanged from main | Loopback and method rules, node outages, /chain/status behaviour. |
| 32 | `test_config.py` | 219 | unchanged from main | Settings parsing: defaults, normalisation, boolean values, `.env` precedence, immutability. |
| 33 | `test_dataset.py` | 127 | unchanged from main | Language, secret, dedup and seed rules, CLI export. |
| 34 | `test_intent.py` | 219 | unchanged from main | Sensitive-intent detection, memory context and prompt builders, approval flow over HTTP. |
| 35 | `test_local_provider.py` | 279 | unchanged from main | Loopback rules, outage paths, prompt payload, local model through /chat. |
| 36 | `test_main.py` | 213 | unchanged from main | Routes, validation, language handling, health honesty, secret-leak tests. |
| 37 | `test_memory.py` | 214 | unchanged from main | Key validation, consent, encryption at rest, wrong key, delete/wipe, memory endpoints. |
| 38 | `test_permissions.py` | 192 | unchanged from main | Gate lifecycle over HTTP, unhandled action types, client-key enforcement. |
| 39 | `test_ratelimit.py` | 185 | unchanged from main | Limiter unit tests, 429 behaviour, Retry-After, body cap, per-app isolation. |
| 40 | `test_resilience.py` | 182 | unchanged from main | Secret redaction, retry policy, 503 without leaks, archive language cases. |
| 41 | `test_runtime_health.py` | 221 | new | Runtime probe, no-download guarantee, redaction patterns, verify script. |
