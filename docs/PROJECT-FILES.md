# Project File List — Tazvera AI Companion v0.1.0

Total files: **29** · total lines: **3691**

Every file below is part of the delivered project. Files that are not
needed are not included: no `.git`, no virtualenv, no cache, no real `.env`.

| # | File | Lines | Status | Purpose |
| --- | --- | --- | --- | --- |
| 1 | `.env.example` | 38 | modified | Template for local environment variables. Contains no real secrets. |
| 2 | `.github/workflows/tests.yml` | 32 | unchanged from main | CI: installs dev requirements and runs pytest on every push and PR to main. |
| 3 | `.gitignore` | 23 | unchanged from main | Keeps `.env`, caches, virtualenvs and OS files out of Git. |
| 4 | `.pytest_cache/.gitignore` | 2 | unchanged from main |  |
| 5 | `.pytest_cache/CACHEDIR.TAG` | 4 | unchanged from main |  |
| 6 | `.pytest_cache/README.md` | 8 | unchanged from main |  |
| 7 | `.pytest_cache/v/cache/lastfailed` | 1 | unchanged from main |  |
| 8 | `.pytest_cache/v/cache/nodeids` | 186 | unchanged from main |  |
| 9 | `README.md` | 174 | modified | What the project is, what works, what does not, how to run and test it. |
| 10 | `brain.py` | 203 | modified | AI Brain interface, `BrainError`, default `none` provider and strict provider selection. |
| 11 | `config.py` | 145 | modified | `Settings` dataclass and `load_settings()`: env + `.env` parsing, safe defaults, strict booleans, hidden secret. |
| 12 | `docs/PROJECT-FILES.md` | 51 | unchanged from main | This file list. |
| 13 | `docs/SECURITY-ARCHITECTURE.md` | 111 | modified | Security and privacy requirements plus an implementation-status table. |
| 14 | `docs/TEST-REPORT.md` | 156 | unchanged from main | Latest test run output and known gaps. |
| 15 | `main.py` | 464 | modified | FastAPI app: `create_app()` factory, `/`, `/health`, `/chat`, request validation, language resolution. |
| 16 | `memory.py` | 191 | unchanged from main | Fernet-encrypted SQLite memory store; consent required, key validated, delete and wipe. |
| 17 | `permissions.py` | 125 | unchanged from main | Two-step action gate: pending → approve/reject, handler runs once, unregistered types refused. |
| 18 | `ratelimit.py` | 71 | unchanged from main | In-memory fixed-window rate limiter with pruning; no key is logged or persisted. |
| 19 | `requirements-dev.txt` | 3 | unchanged from main | Runtime dependencies plus pytest and httpx. |
| 20 | `requirements.txt` | 5 | unchanged from main | Runtime dependencies with version ranges. |
| 21 | `test_app_config.py` | 111 | unchanged from main | App/settings integration, explicit-vs-environment precedence, secret-leak tests. |
| 22 | `test_brain.py` | 163 | unchanged from main | Provider seam tests: fake provider, language passing, 503 path, no detail leak, health state. |
| 23 | `test_config.py` | 219 | unchanged from main | Settings parsing: defaults, normalisation, boolean values, `.env` precedence, immutability. |
| 24 | `test_intent.py` | 219 | unchanged from main | Sensitive-intent detection, memory context and prompt builders, approval flow over HTTP. |
| 25 | `test_main.py` | 213 | unchanged from main | Routes, validation, language handling, health honesty, secret-leak tests. |
| 26 | `test_memory.py` | 214 | unchanged from main | Key validation, consent, encryption at rest, wrong key, delete/wipe, memory endpoints. |
| 27 | `test_permissions.py` | 192 | unchanged from main | Gate lifecycle over HTTP, unhandled action types, client-key enforcement. |
| 28 | `test_ratelimit.py` | 185 | unchanged from main | Limiter unit tests, 429 behaviour, Retry-After, body cap, per-app isolation. |
| 29 | `test_resilience.py` | 182 | new | Secret redaction, retry policy, 503 without leaks, archive language cases. |

## This branch (`feat/provider-resilience`)

From the `Step1-Tests` archive: its test file was written against a
different codebase (`core/ai_adapters`), so the behaviour was ported
rather than the tests.

- `brain.redact_secrets()` and `AIProviderError`: any API key quoted
  inside a provider's error text becomes `***REDACTED***` before it can
  reach a log.
- `brain.generate_with_attempts()` plus `AI_MAX_ATTEMPTS` (default 3):
  transient `BrainError` failures retry; a programming error does not.
- The archive's six Marathi/Hindi sentences are now regression tests for
  `resolve_language`; all six pass with the current marker list.
- Not adopted: its `200` + fallback reply when the provider is down. This
  API keeps the honest `503` so a caller can tell a real answer from an
  outage.
