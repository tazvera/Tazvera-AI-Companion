# Tazvera AI Companion

A privacy-first multilingual AI companion.

## Project Goals

- Hindi, Marathi and English communication
- Privacy-first architecture
- Secure AI integration
- User-controlled memory
- Voice interaction
- Permission-based actions
- Future desktop and mobile support

## Current Status

Version: 0.1.0

### Implemented and tested

- FastAPI application factory (`create_app`) and module-level `app`
- `GET /` — project name, version and running status
- `GET /health` — liveness plus provider and feature-flag summary (never the API key)
- `POST /chat` — validated placeholder chat endpoint, honest `brain_not_connected` status
- Settings loader (`config.load_settings`) with safe defaults, strict boolean parsing and `.env` support
- Secret protection: API key read from the environment only, hidden from `repr()`, never returned by any endpoint
- Request validation: message length cap (2000 characters), language allow-list, 422 on invalid input
- 61 automated tests and a GitHub Actions workflow that runs them on every push and pull request

### NOT implemented yet — do not assume these work

- **AI Brain / real replies.** `/chat` returns a fixed placeholder sentence. No model is called.
- **Language detection.** `language="auto"` uses a placeholder script check (Devanagari → Marathi, else English). Hindi and Marathi share a script, so Hindi input currently gets the Marathi reply.
- **Memory.** `MEMORY_ENABLED` is parsed and reported, but no memory is stored anywhere.
- **Voice.** `VOICE_ENABLED` is parsed and reported, but no audio in or out.
- **Permission system for actions.** Documented only, in `docs/SECURITY-ARCHITECTURE.md`.
- **Rate limiting and authentication.** Required before any public deployment.
- **Database / persistence.** None.

## Requirements

- Python 3.12+
- pip

## Installation

```bash
pip install -r requirements-dev.txt
cp .env.example .env      # optional, for local values; never commit .env
```

## Run Tests

```bash
pytest -v
```

## Run Development Server

```bash
uvicorn main:app --reload
```

Open the API documentation at:

http://127.0.0.1:8000/docs

## API

| Method | Path      | Purpose                                              |
| ------ | --------- | ---------------------------------------------------- |
| GET    | `/`       | Project name, version, status                        |
| GET    | `/health` | Health, `brain` state, provider, memory/voice flags  |
| POST   | `/chat`   | Placeholder reply; validates input and language      |

Example:

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "नमस्कार", "language": "mr"}'
```

`status` values returned by `/chat`:

- `brain_not_connected` — placeholder reply, AI Brain not connected
- `empty_message` — message was empty or whitespace only

## Configuration

All configuration comes from environment variables (or a local `.env`).

| Variable         | Default | Meaning                                        |
| ---------------- | ------- | ---------------------------------------------- |
| `AI_PROVIDER`    | `none`  | Provider name, lowercased. `none` = no brain.  |
| `AI_API_KEY`     | empty   | Secret. Never logged, never returned, hidden from `repr()`. |
| `AI_MODEL`       | empty   | Model name                                     |
| `MEMORY_ENABLED` | `false` | Must be enabled explicitly by the user         |
| `VOICE_ENABLED`  | `false` | Must be enabled explicitly by the user         |

Booleans accept `true/false`, `1/0`, `yes/no`, `on/off`. Any other value raises `ValueError` at startup rather than silently enabling a privacy feature.

## Project Structure

```
Tazvera-AI-Companion/
├── .env.example                     # Template only, contains no secrets
├── .github/workflows/tests.yml      # CI: pytest on push/PR to main
├── .gitignore                       # Ignores .env, caches, virtualenvs
├── README.md
├── config.py                        # Settings dataclass + load_settings
├── main.py                          # FastAPI app, routes, validation
├── requirements.txt                 # Runtime dependencies
├── requirements-dev.txt             # Runtime + test dependencies
├── test_app_config.py               # App/settings integration and secret-leak tests
├── test_config.py                   # Settings parsing and precedence tests
├── test_main.py                     # Route, validation and language tests
└── docs/
    ├── SECURITY-ARCHITECTURE.md     # Security and privacy requirements
    ├── PROJECT-FILES.md             # Complete file list
    └── TEST-REPORT.md               # Latest test run output
```

## Security Principles

- Never commit API keys or passwords.
- Keep secrets in environment variables.
- Do not store private user data without consent.
- Require user approval before sensitive actions.
- Test security before adding new features.

See `docs/SECURITY-ARCHITECTURE.md` for the full requirements.

## License

To be decided.
