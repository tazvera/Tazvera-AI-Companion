# Project File List — Tazvera AI Companion v0.1.0

Total files: **22** · total lines: **1975**

Every file below is part of the delivered project. Files that are not
needed are not included: no `.git`, no virtualenv, no cache, no real `.env`.

| # | File | Lines | Status | Purpose |
| --- | --- | --- | --- | --- |
| 1 | `.env.example` | 23 | unchanged from main | Template for local environment variables. Contains no real secrets. |
| 2 | `.github/workflows/tests.yml` | 32 | unchanged from main | CI: installs dev requirements and runs pytest on every push and PR to main. |
| 3 | `.gitignore` | 23 | unchanged from main | Keeps `.env`, caches, virtualenvs and OS files out of Git. |
| 4 | `.pytest_cache/.gitignore` | 2 | unchanged from main |  |
| 5 | `.pytest_cache/CACHEDIR.TAG` | 4 | unchanged from main |  |
| 6 | `.pytest_cache/README.md` | 8 | unchanged from main |  |
| 7 | `.pytest_cache/v/cache/nodeids` | 101 | unchanged from main |  |
| 8 | `README.md` | 147 | modified | What the project is, what works, what does not, how to run and test it. |
| 9 | `brain.py` | 60 | new | AI Brain interface, `BrainError`, default `none` provider and strict provider selection. |
| 10 | `config.py` | 126 | unchanged from main | `Settings` dataclass and `load_settings()`: env + `.env` parsing, safe defaults, strict booleans, hidden secret. |
| 11 | `docs/PROJECT-FILES.md` | 41 | unchanged from main | This file list. |
| 12 | `docs/SECURITY-ARCHITECTURE.md` | 111 | modified | Security and privacy requirements plus an implementation-status table. |
| 13 | `docs/TEST-REPORT.md` | 156 | unchanged from main | Latest test run output and known gaps. |
| 14 | `main.py` | 220 | modified | FastAPI app: `create_app()` factory, `/`, `/health`, `/chat`, request validation, language resolution. |
| 15 | `ratelimit.py` | 71 | unchanged from main | In-memory fixed-window rate limiter with pruning; no key is logged or persisted. |
| 16 | `requirements-dev.txt` | 3 | unchanged from main | Runtime dependencies plus pytest and httpx. |
| 17 | `requirements.txt` | 4 | unchanged from main | Runtime dependencies with version ranges. |
| 18 | `test_app_config.py` | 105 | modified | App/settings integration, explicit-vs-environment precedence, secret-leak tests. |
| 19 | `test_brain.py` | 138 | new | Provider seam tests: fake provider, language passing, 503 path, no detail leak, health state. |
| 20 | `test_config.py` | 202 | unchanged from main | Settings parsing: defaults, normalisation, boolean values, `.env` precedence, immutability. |
| 21 | `test_main.py` | 213 | unchanged from main | Routes, validation, language handling, health honesty, secret-leak tests. |
| 22 | `test_ratelimit.py` | 185 | unchanged from main | Limiter unit tests, 429 behaviour, Retry-After, body cap, per-app isolation. |

## This branch (`feat/brain-interface`)

- `brain.py` (new): `BrainProvider` protocol, `NullProvider` (`name = "none"`),
  `BrainError` for safe failures, and `build_provider()` which refuses any
  provider name that is not implemented instead of faking one.
- `main.py`: `/chat` goes through the provider; `None` keeps the honest
  placeholder, a reply becomes `status="ok"`, and `BrainError` becomes a 503
  with no provider detail in the body. `/health` reports `brain: connected`
  only when a real provider is in place.
- `test_brain.py` (new) plus updates to `test_app_config.py`, where fake
  provider names now have to pass a provider explicitly — the deliberate
  behaviour change is that an unsupported `AI_PROVIDER` stops startup.
