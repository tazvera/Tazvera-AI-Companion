# Project File List — Tazvera AI Companion v0.1.0

Total files: **27** · total lines: **3028**

Every file below is part of the delivered project. Files that are not
needed are not included: no `.git`, no virtualenv, no cache, no real `.env`.

| # | File | Lines | Status | Purpose |
| --- | --- | --- | --- | --- |
| 1 | `.env.example` | 36 | modified | Template for local environment variables. Contains no real secrets. |
| 2 | `.github/workflows/tests.yml` | 32 | unchanged from main | CI: installs dev requirements and runs pytest on every push and PR to main. |
| 3 | `.gitignore` | 23 | unchanged from main | Keeps `.env`, caches, virtualenvs and OS files out of Git. |
| 4 | `.pytest_cache/.gitignore` | 2 | unchanged from main |  |
| 5 | `.pytest_cache/CACHEDIR.TAG` | 4 | unchanged from main |  |
| 6 | `.pytest_cache/README.md` | 8 | unchanged from main |  |
| 7 | `.pytest_cache/v/cache/lastfailed` | 1 | unchanged from main |  |
| 8 | `.pytest_cache/v/cache/nodeids` | 145 | unchanged from main |  |
| 9 | `README.md` | 166 | modified | What the project is, what works, what does not, how to run and test it. |
| 10 | `brain.py` | 64 | unchanged from main | AI Brain interface, `BrainError`, default `none` provider and strict provider selection. |
| 11 | `config.py` | 139 | modified | `Settings` dataclass and `load_settings()`: env + `.env` parsing, safe defaults, strict booleans, hidden secret. |
| 12 | `docs/PROJECT-FILES.md` | 40 | unchanged from main | This file list. |
| 13 | `docs/SECURITY-ARCHITECTURE.md` | 111 | modified | Security and privacy requirements plus an implementation-status table. |
| 14 | `docs/TEST-REPORT.md` | 156 | unchanged from main | Latest test run output and known gaps. |
| 15 | `main.py` | 415 | modified | FastAPI app: `create_app()` factory, `/`, `/health`, `/chat`, request validation, language resolution. |
| 16 | `memory.py` | 191 | new | Fernet-encrypted SQLite memory store; consent required, key validated, delete and wipe. |
| 17 | `permissions.py` | 125 | new | Two-step action gate: pending → approve/reject, handler runs once, unregistered types refused. |
| 18 | `ratelimit.py` | 71 | unchanged from main | In-memory fixed-window rate limiter with pruning; no key is logged or persisted. |
| 19 | `requirements-dev.txt` | 3 | unchanged from main | Runtime dependencies plus pytest and httpx. |
| 20 | `requirements.txt` | 5 | modified | Runtime dependencies with version ranges. |
| 21 | `test_app_config.py` | 111 | modified | App/settings integration, explicit-vs-environment precedence, secret-leak tests. |
| 22 | `test_brain.py` | 157 | unchanged from main | Provider seam tests: fake provider, language passing, 503 path, no detail leak, health state. |
| 23 | `test_config.py` | 219 | unchanged from main | Settings parsing: defaults, normalisation, boolean values, `.env` precedence, immutability. |
| 24 | `test_main.py` | 213 | unchanged from main | Routes, validation, language handling, health honesty, secret-leak tests. |
| 25 | `test_memory.py` | 214 | new | Key validation, consent, encryption at rest, wrong key, delete/wipe, memory endpoints. |
| 26 | `test_permissions.py` | 192 | new | Gate lifecycle over HTTP, unhandled action types, client-key enforcement. |
| 27 | `test_ratelimit.py` | 185 | unchanged from main | Limiter unit tests, 429 behaviour, Retry-After, body cap, per-app isolation. |

## This branch (`feat/memory-permissions`)

Ported from the `Tazvera-AI-Companion-v0.2.0.zip` archive, keeping what
held up under review and dropping what did not.

Taken: encrypted memory store, consent-first writes, list/delete/wipe,
the request → approve/reject permission gate, and the Marathi/Hindi
marker-based language detection.

Dropped from the archive, with reasons:

- `get_valid_fernet_key()` generated a throwaway key when none was set,
  which silently orphaned every stored memory on the next start. Now the
  key is required and validated, and startup fails instead.
- A hardcoded default client key (`dev-local-tazvera-key`) in source. The
  key is now empty by default and the check is off until one is set.
- `allow_origins=["*"]` together with `allow_credentials=True`. Not ported.
- `/voice/stt` returned `detail=f"...: {exc}"`, leaking internals. No such
  handler exists here; voice was not ported at all (needs Google network
  services that cannot be verified from this environment).
- The Gemini provider was not ported: it needs `google-genai` plus a real
  API key, and a live call cannot be verified here. `brain.py` still
  selects only the `none` provider.
