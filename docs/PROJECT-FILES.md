# Project File List — Tazvera AI Companion v0.1.0

Total files: **20** · total lines: **1743**

Every file below is part of the delivered project. Files that are not
needed are not included: no `.git`, no virtualenv, no cache, no real `.env`.

| # | File | Lines | Status | Purpose |
| --- | --- | --- | --- | --- |
| 1 | `.env.example` | 23 | modified | Template for local environment variables. Contains no real secrets. |
| 2 | `.github/workflows/tests.yml` | 32 | unchanged from main | CI: installs dev requirements and runs pytest on every push and PR to main. |
| 3 | `.gitignore` | 23 | unchanged from main | Keeps `.env`, caches, virtualenvs and OS files out of Git. |
| 4 | `.pytest_cache/.gitignore` | 2 | unchanged from main |  |
| 5 | `.pytest_cache/CACHEDIR.TAG` | 4 | unchanged from main |  |
| 6 | `.pytest_cache/README.md` | 8 | unchanged from main |  |
| 7 | `.pytest_cache/v/cache/nodeids` | 88 | unchanged from main |  |
| 8 | `README.md` | 143 | modified | What the project is, what works, what does not, how to run and test it. |
| 9 | `config.py` | 126 | modified | `Settings` dataclass and `load_settings()`: env + `.env` parsing, safe defaults, strict booleans, hidden secret. |
| 10 | `docs/PROJECT-FILES.md` | 53 | unchanged from main | This file list. |
| 11 | `docs/SECURITY-ARCHITECTURE.md` | 111 | modified | Security and privacy requirements plus an implementation-status table. |
| 12 | `docs/TEST-REPORT.md` | 156 | unchanged from main | Latest test run output and known gaps. |
| 13 | `main.py` | 194 | modified | FastAPI app: `create_app()` factory, `/`, `/health`, `/chat`, request validation, language resolution. |
| 14 | `ratelimit.py` | 71 | new | In-memory fixed-window rate limiter with pruning; no key is logged or persisted. |
| 15 | `requirements-dev.txt` | 3 | unchanged from main | Runtime dependencies plus pytest and httpx. |
| 16 | `requirements.txt` | 4 | unchanged from main | Runtime dependencies with version ranges. |
| 17 | `test_app_config.py` | 102 | unchanged from main | App/settings integration, explicit-vs-environment precedence, secret-leak tests. |
| 18 | `test_config.py` | 202 | modified | Settings parsing: defaults, normalisation, boolean values, `.env` precedence, immutability. |
| 19 | `test_main.py` | 213 | unchanged from main | Routes, validation, language handling, health honesty, secret-leak tests. |
| 20 | `test_ratelimit.py` | 185 | new | Limiter unit tests, 429 behaviour, Retry-After, body cap, per-app isolation. |

## This branch (`feat/api-hardening`)

- `ratelimit.py` (new): in-memory fixed-window limiter, per client, with
  expired-key pruning and no client identifier logged or stored.
- `main.py`: HTTP middleware that rejects bodies over the cap (413) before
  parsing, and rate limits `/chat` (429 + `Retry-After`). `/` and `/health`
  are deliberately not limited.
- `config.py`: `RATE_LIMIT_REQUESTS`, `RATE_LIMIT_WINDOW_SECONDS`,
  `MAX_REQUEST_BYTES`, all parsed strictly — zero, negative and non-numeric
  values stop startup.
- `test_ratelimit.py` (new) and `test_config.py`: 25 new tests; suite is 86.
