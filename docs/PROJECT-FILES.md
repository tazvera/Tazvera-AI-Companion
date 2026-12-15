# Project File List — Tazvera AI Companion v0.1.0

Total files: **34** · total lines: **4689**

Every file below is part of the delivered project. Files that are not
needed are not included: no `.git`, no virtualenv, no cache, no real `.env`.

| # | File | Lines | Status | Purpose |
| --- | --- | --- | --- | --- |
| 1 | `.env.example` | 40 | modified | Template for local environment variables. Contains no real secrets. |
| 2 | `.github/workflows/tests.yml` | 32 | unchanged from main | CI: installs dev requirements and runs pytest on every push and PR to main. |
| 3 | `.gitignore` | 23 | unchanged from main | Keeps `.env`, caches, virtualenvs and OS files out of Git. |
| 4 | `.pytest_cache/.gitignore` | 2 | unchanged from main |  |
| 5 | `.pytest_cache/CACHEDIR.TAG` | 4 | unchanged from main |  |
| 6 | `.pytest_cache/README.md` | 8 | unchanged from main |  |
| 7 | `.pytest_cache/v/cache/lastfailed` | 1 | unchanged from main |  |
| 8 | `.pytest_cache/v/cache/nodeids` | 220 | unchanged from main |  |
| 9 | `README.md` | 181 | modified | What the project is, what works, what does not, how to run and test it. |
| 10 | `brain.py` | 204 | modified | AI Brain interface, `BrainError`, default `none` provider and strict provider selection. |
| 11 | `config.py` | 148 | modified | `Settings` dataclass and `load_settings()`: env + `.env` parsing, safe defaults, strict booleans, hidden secret. |
| 12 | `docs/PROJECT-FILES.md` | 40 | unchanged from main | This file list. |
| 13 | `docs/SECURITY-ARCHITECTURE.md` | 112 | modified | Security and privacy requirements plus an implementation-status table. |
| 14 | `docs/SOVEREIGN_AI_ROADMAP.md` | 106 | unchanged from main | Self-hosted AI plan: architecture, phases, dataset, hardware, safety rules. |
| 15 | `docs/TEST-REPORT.md` | 156 | unchanged from main | Latest test run output and known gaps. |
| 16 | `docs/roadmap.html` | 382 | unchanged from main | Self-contained roadmap page with a language switch (English, Hindi, Marathi). |
| 17 | `errors.py` | 17 | new | BrainError and AIProviderError, shared by providers without an import cycle. |
| 18 | `local_provider.py` | 176 | new | Ollama on loopback: URL guard, no auto-download, timeout, safe outage errors. |
| 19 | `main.py` | 465 | modified | FastAPI app: `create_app()` factory, `/`, `/health`, `/chat`, request validation, language resolution. |
| 20 | `memory.py` | 191 | unchanged from main | Fernet-encrypted SQLite memory store; consent required, key validated, delete and wipe. |
| 21 | `permissions.py` | 125 | unchanged from main | Two-step action gate: pending → approve/reject, handler runs once, unregistered types refused. |
| 22 | `ratelimit.py` | 71 | unchanged from main | In-memory fixed-window rate limiter with pruning; no key is logged or persisted. |
| 23 | `requirements-dev.txt` | 3 | unchanged from main | Runtime dependencies plus pytest and httpx. |
| 24 | `requirements.txt` | 5 | unchanged from main | Runtime dependencies with version ranges. |
| 25 | `test_app_config.py` | 111 | unchanged from main | App/settings integration, explicit-vs-environment precedence, secret-leak tests. |
| 26 | `test_brain.py` | 163 | unchanged from main | Provider seam tests: fake provider, language passing, 503 path, no detail leak, health state. |
| 27 | `test_config.py` | 219 | unchanged from main | Settings parsing: defaults, normalisation, boolean values, `.env` precedence, immutability. |
| 28 | `test_intent.py` | 219 | unchanged from main | Sensitive-intent detection, memory context and prompt builders, approval flow over HTTP. |
| 29 | `test_local_provider.py` | 279 | new | Loopback rules, outage paths, prompt payload, local model through /chat. |
| 30 | `test_main.py` | 213 | unchanged from main | Routes, validation, language handling, health honesty, secret-leak tests. |
| 31 | `test_memory.py` | 214 | unchanged from main | Key validation, consent, encryption at rest, wrong key, delete/wipe, memory endpoints. |
| 32 | `test_permissions.py` | 192 | unchanged from main | Gate lifecycle over HTTP, unhandled action types, client-key enforcement. |
| 33 | `test_ratelimit.py` | 185 | unchanged from main | Limiter unit tests, 429 behaviour, Retry-After, body cap, per-app isolation. |
| 34 | `test_resilience.py` | 182 | unchanged from main | Secret redaction, retry policy, 503 without leaks, archive language cases. |
