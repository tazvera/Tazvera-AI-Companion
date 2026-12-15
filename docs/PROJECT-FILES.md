# Project File List — Tazvera AI Companion v0.1.0

Total files: **14** · total lines: **1240**

Every file below is part of the delivered project. Files that are not
needed are not included: no `.git`, no virtualenv, no cache, no real `.env`,
and no duplicate copies.

| # | File | Lines | Status | Purpose |
| --- | --- | --- | --- | --- |
| 1 | `.env.example` | 16 | modified | Template for local environment variables. Contains no real secrets. |
| 2 | `.github/workflows/tests.yml` | 32 | modified | CI: installs dev requirements and runs pytest on every push and PR to main. |
| 3 | `.gitignore` | 23 | unchanged from main | Keeps `.env`, caches, virtualenvs and OS files out of Git. |
| 4 | `README.md` | 136 | modified | What the project is, what works, what does not, how to run and test it. |
| 5 | `config.py` | 88 | modified | `Settings` dataclass and `load_settings()`: env + `.env` parsing, safe defaults, strict booleans, hidden secret. |
| 6 | `docs/PROJECT-FILES.md` | 52 | new | This file list. |
| 7 | `docs/SECURITY-ARCHITECTURE.md` | 111 | modified | Security and privacy requirements plus an implementation-status table. |
| 8 | `docs/TEST-REPORT.md` | 156 | new | Latest test run output and known gaps. |
| 9 | `main.py` | 143 | modified | FastAPI app: `create_app()` factory, `/`, `/health`, `/chat`, request validation, language resolution. |
| 10 | `requirements-dev.txt` | 3 | modified | Runtime dependencies plus pytest and httpx. |
| 11 | `requirements.txt` | 4 | modified | Runtime dependencies with version ranges. |
| 12 | `test_app_config.py` | 102 | new | App/settings integration, explicit-vs-environment precedence, secret-leak tests. |
| 13 | `test_config.py` | 161 | modified | Settings parsing: defaults, normalisation, boolean values, `.env` precedence, immutability. |
| 14 | `test_main.py` | 213 | modified | Routes, validation, language handling, health honesty, secret-leak tests. |

## Changes against `main`

- `main.py`: refactored into a `create_app(settings=None)` factory (needed by
  `test_app_config.py`), settings stored on `app.state`, `/health` now reports
  the real brain state and provider instead of a hardcoded string, `ChatRequest`
  gained a length cap and a language allow-list, replies follow the requested
  language.
- `config.py`: `.env` support added (explicit path, real environment wins),
  provider normalisation documented.
- `test_main.py`, `test_config.py`, `test_app_config.py`: existing tests kept
  unchanged, new tests added for every new function and validation rule.
- `test_app_config.py` comes from PR #3. The duplicate `ttest_app_config.py`
  that PR #3 also added was **not** included: it is a byte-identical copy
  created by mistake.
- `requirements.txt`: added `python-dotenv` (needed for `.env` support) and
  version ranges so installs are reproducible.
- `README.md`: rewritten to separate what works from what does not.
- `docs/SECURITY-ARCHITECTURE.md`: implementation-status table added.
- `.github/workflows/tests.yml`: `actions/checkout` and `actions/setup-python`
  moved to v7 (Node 20 is deprecated on GitHub runners). `.gitignore`: unchanged.

## Deliberately absent

- `.env` — only `.env.example` is shipped; no real key, password or secret is
  anywhere in the archive.
- `.git/`, `__pycache__/`, `.pytest_cache/`, `.venv/` — excluded.
- `LICENSE` — the README still says "To be decided"; choosing a licence is
  your decision, so none was invented.
