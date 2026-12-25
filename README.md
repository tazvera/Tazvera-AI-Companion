# Tazvera AI Companion

A privacy-first multilingual AI companion.

## Project Goals

- Honest current state: [docs/STATUS.md](docs/STATUS.md)
- Optional local semantic memory: [docs/SEMANTIC-MEMORY.md](docs/SEMANTIC-MEMORY.md)
- Checking the local model: [docs/LOCAL-BRAIN-EVAL.md](docs/LOCAL-BRAIN-EVAL.md)
- Planning and self-check: [docs/REASONING.md](docs/REASONING.md)
- Past events: [docs/LONG-TERM-MEMORY.md](docs/LONG-TERM-MEMORY.md)
- Putting a password on it: [docs/AUTH.md](docs/AUTH.md)
- Reaching it from elsewhere: [docs/DEPLOY.md](docs/DEPLOY.md)
- The eyes: [docs/VISION.md](docs/VISION.md)
- The ears and the mouth: [docs/VOICE.md](docs/VOICE.md)
- What a small machine can carry: [docs/MACHINE.md](docs/MACHINE.md)
- What an approved command may do: [docs/ACTIONS.md](docs/ACTIONS.md)
- Chain and wallet knowledge: [docs/ECOSYSTEM.md](docs/ECOSYSTEM.md)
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
- `POST /chat` — validated chat; answers through the configured provider, with an honest
  `brain_not_connected` status when none is set
- Settings loader (`config.load_settings`) with safe defaults, strict boolean parsing and `.env` support
- Secret protection: API key read from the environment only, hidden from `repr()`, never returned by any endpoint
- Request validation: message length cap (2000 characters), language allow-list, 422 on invalid input
- Language detection uses the universal engine: Unicode script segmentation,
  lexicons, a calibrated confidence score, a confirmation flag when unsure, and a
  built-in 20-language evaluation set (95.2% on its own 42 cases, measured here)
- Sensitive requests (money, wallets, transfers) create a pending action instead of
  a plain reply: `requires_approval: true` plus the action in `/actions/pending`
- Encrypted, consent-gated memory save/list/search/edit/delete/wipe; relevant memories are recalled into `/chat` only when lexical evidence matches the question. Long-term events use a separate encrypted store and are also recalled into `/chat`.
- Provider errors are scrubbed of API keys and tokens (`***REDACTED***`) and retried
  up to `AI_MAX_ATTEMPTS` times before a 503
- `scripts/verify_local_runtime.py` checks a local Ollama runtime and whether the
  model is installed, without downloading anything
- Path-aware request body caps (64 KB default; Voice/Vision routes use their configured higher limits) and a per-client rate limit on `/chat` (100 requests per 60 s, 429 with `Retry-After`)
- Roadmap for a fully local, self-hosted brain in `docs/SOVEREIGN_AI_ROADMAP.md`,
  and as a page with an English / Hindi / Marathi switch in `docs/roadmap.html`
- 1708 automated tests and a GitHub Actions workflow that runs them on every push and pull request

### NOT implemented yet — do not assume these work

- **A trained Tazvera model.** Replies come from a general base model through
  Ollama on loopback; Tazvera's own model does not exist yet. The provider seam
  itself works: `none` (no model) and `local` (Ollama), and anything else stops
  startup. `training/evaluate_local.py` measures whatever model you installed.
- **Language detection.** `language="auto"` uses the language engine (20 languages,
  calibrated confidence). Marathi and Hindi share a script, so the engine uses
  function-word markers; it can still be wrong on very short input, and a reply
  in the wrong language is labelled `language_mismatch` rather than passed off.
- **Voice.** Speech to text and text to speech exist and are consent-gated, but
  need a local backend (`faster-whisper` or `piper`); without one the API answers
  503. No audio was processed in this environment.
- **Permission system for actions.** The gate works (request → approve/reject,
  handler runs once), but no real action handlers exist yet, so an unregistered
  action type is refused instead of pretending to run.
- **Vision.** Non-identifying face *presence* only (OpenCV Haar or injected
  detector). Attention score and posture are reported as unknown unless a
  detector explicitly supplies them — presence alone never implies attention.
  No face recognition, no embeddings, nothing stored. Untested against a real
  camera here.
- **Chain intelligence.** `GET /chain/status` returns read-only node data from a
  loopback node; no node runs here, so only the mocked path is tested. Nothing can
  write to the chain: the method allow-list refuses signing and broadcasting.
- **Training dataset.** `dataset.py` builds quick seed files; `training/` is the
  real layer: curated records with category, quality, script and privacy rules,
  duplicate fingerprints, a stratified split, an evaluation gate (language,
  accuracy, refusal, leak-free) and a hashed training manifest. No model is
  trained by any of it.
- **Authentication.** Required before any public deployment. Rate limiting exists
  but is per process and in memory: a multi-worker deployment needs a shared store.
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

## Run on your own machine (with a local model)

See `docs/RUNNING-LOCALLY.md` for the Windows/macOS/Linux steps, the model size
table and the verification command.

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
| POST   | `/chat`   | Reply; `remember: true` stores it, `persona` sets tone, `session_id` keeps the thread |
| DELETE | `/chat/session/{id}` | Forget one conversation thread          |
| POST   | `/events` | Keep one past event (consent required)              |
| GET    | `/events` | List past events, or search them with `?query=`     |
| DELETE | `/events/{id}` | Forget one past event                          |
| POST   | `/knowledge` | Store a fact with the source it came from       |
| GET    | `/knowledge` | List facts, or search them with `?query=`       |
| POST   | `/ecosystem/facts` | Store a chain or wallet fact, with its source |
| GET    | `/ecosystem/coverage` | Which chain topics are documented |
| DELETE | `/knowledge/{id}` | Forget one fact                            |
| GET    | `/export` | Everything kept about the user, as one JSON document |
| POST   | `/login` | One password, one signed cookie (when enabled)      |
| POST   | `/logout` | Delete the cookie                                  |
| GET    | `/session` | Is auth on, and are you logged in                 |
| POST   | `/vision/describe` | Say what the camera sees, with a local vision model |
| POST   | `/vision/ask` | Look, then answer a question about the frame |
| POST   | `/vision/look` | Presence cue and description together |
| GET    | `/vision/status` | Can the eyes describe, and what is missing |
| POST   | `/vision/forget` | Drop the last description |
| GET    | `/voice/status` | Can it hear and speak, and what is missing |
| GET    | `/personas` | The personas a caller may ask for                |
| POST   | `/memory` | Store one encrypted memory (needs `user_consent`)    |
| GET    | `/memory` | List your decrypted memories                         |
| DELETE | `/memory/{id}` | Delete one memory                               |
| DELETE | `/memory` | Wipe every memory                                    |
| POST   | `/actions` | Request an action; nothing runs yet                 |
| GET    | `/actions/pending` | List actions waiting for approval            |
| POST   | `/actions/{id}/approve` | Run an approved action once            |
| POST   | `/actions/{id}/reject` | Refuse an action                        |
| GET    | `/device/commands` | Commands a device may act on now        |
| POST   | `/device/commands/{id}/deliver` | Hand a command over once   |
| DELETE | `/device/commands` | Forget every queued command             |
| GET    | `/ui`     | Chat window: persona, model and capability status, memories, approvals |
| GET    | `/avatar` | Animated face that renders the movement cues  |
| GET    | `/robot2050` | The 2050 visor face — a robot, not a human likeness |
| GET    | `/avatar3d` | WebGL head; local .glb/.vrm, live face cues, speaks and lip-syncs |
| GET    | `/brain/status` | Is a real model reachable, and is it installed? |
| GET    | `/capabilities` | What this machine can actually do, layer by layer |
| GET    | `/chain/status` | Read-only local chain node status               |
| POST   | `/voice/transcribe` | Local speech to text (needs microphone consent) |
| POST   | `/voice/speak` | Local text to speech, optionally with mouth shapes |
| POST   | `/vision/analyze` | Non-identifying presence cue from one frame |
| POST   | `/vision/movement` | Eye, lip, eyebrow and head movement cues      |
| POST   | `/avatar/state` | Turn those cues into avatar parameters (validated) |
| POST   | `/avatar/visemes` | Turn speech into a mouth-shape timeline       |
| POST   | `/vision/sequence` | Presence and attention summary over a burst |

Example:

```bash
curl -X POST http://127.0.0.1:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "नमस्कार", "language": "mr"}'
```

`status` values returned by `/chat`:

- `brain_not_connected` — no provider configured; the reply is a fixed line, not an answer
- `empty_message` — message was empty or whitespace only

## Configuration

All configuration comes from environment variables (or a local `.env`).

| Variable         | Default | Meaning                                        |
| ---------------- | ------- | ---------------------------------------------- |
| `AI_PROVIDER`    | `none`  | `none` = no brain, `local` = Ollama on this machine. Anything else stops startup. |
| `AI_API_KEY`     | empty   | Secret. Never logged, never returned, hidden from `repr()`. |
| `AI_MODEL`       | empty   | Model name, required when `AI_PROVIDER=local`   |
| `AI_BASE_URL`    | `http://127.0.0.1:11434` | Local runtime URL; non-loopback is refused |
| `CHAIN_RPC_URL`  | `http://127.0.0.1:26657` | Local chain node; non-loopback is refused |
| `VISION_ENABLED` | `false` | Camera analysis; off unless set |
| `VOICE_MAX_BYTES` | `5242880` | Largest accepted audio payload |
| `VOICE_MAX_SECONDS` | `60` | Longest accepted recording |
| `VISION_MAX_BYTES` | `4194304` | Largest accepted frame |
| `VISION_MAX_SEQUENCE_FRAMES` | `8` | Most frames in one burst request |
| `MEMORY_ENABLED` | `false` | Must be enabled explicitly by the user         |
| `VOICE_ENABLED`  | `false` | Must be enabled explicitly by the user         |
| `RATE_LIMIT_REQUESTS` | `100` | `/chat` requests allowed per client per window |
| `RATE_LIMIT_WINDOW_SECONDS` | `60` | Length of the rate-limit window |
| `MAX_REQUEST_BYTES` | `65536` | Largest accepted request body |
| `AI_TIMEOUT_SECONDS` | `30` | Time budget for one provider call |
| `AI_MAX_ATTEMPTS` | `3` | Attempts per provider call before an outage |
| `MEMORY_DB_PATH` | `tazvera_memory.db` | SQLite file for encrypted memories |
| `MEMORY_ENCRYPTION_KEY` | empty | Fernet key; required when memory is on |
| `CLIENT_API_KEY` | empty | Shared key for `X-Tazvera-Key`; empty = off |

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
├── brain.py                         # AI Brain interface + provider selection
├── chain_intelligence.py            # Read-only, loopback-only chain monitor
├── avatar.py                        # Movement cues → avatar parameters
├── chat_ui.py                       # The /ui chat page, no build step
├── language_engine/                 # Script segmentation, lexicons, confidence
    ├── detector.py                  # detect_universal_language()
    ├── models.py                    # Detection result contracts
    ├── profiles.py                  # Unicode ranges and lexicons
    ├── calibration.py               # Empirical confidence calibration
    ├── evaluation.py                # 20-language eval set and scoring
    └── brain_bridge.py              # Detection result to prompt directive
├── dataset.py                       # Training-sample validation and JSONL export
├── errors.py                        # BrainError shared by providers
├── local_provider.py                # Ollama on loopback; no cloud, no auto-download
├── local_voice.py                   # Consent-gated STT/TTS, local backends only
├── local_vision.py                  # Presence and attention cues, no identity
├── vision_cues.py                   # Eye, lip, eyebrow and head movement cues
├── redact.py                        # Secret and token scrubbing for logs
├── memory.py                        # Encrypted, consent-gated memory store
├── permissions.py                   # Request → approve/reject action gate
├── ratelimit.py                     # In-memory fixed-window rate limiter
├── requirements-dev.txt             # Runtime + test dependencies
├── requirements-vision.txt          # Optional: OpenCV + MediaPipe for real cameras
├── scripts/
    └── verify_local_runtime.py      # Safe local runtime check (no downloads)
├── training/
    ├── records.py                   # Curated records, privacy rules, dedup, split
    ├── evaluator.py                 # Language, accuracy, refusal and leak gates
    └── pipeline.py                  # Config validation, workspace and manifest
├── test_app_config.py               # App/settings integration and secret-leak tests
├── test_config.py                   # Settings parsing and precedence tests
├── test_main.py                     # Route, validation and language tests
├── test_brain.py                    # Provider seam, fake provider, 503 path
├── test_avatar.py                   # Cue mapping, persona choice, endpoint
├── test_chat_ui.py                  # Page is served, offline, calls /chat
├── test_chain.py                    # Loopback rules, method allow-list, 503
├── test_dataset.py                  # Language, secret and dedup rules
├── test_intent.py                   # Sensitive-intent gate, memory context, prompts
├── test_language_engine.py          # Script spans, confidence, code-mixing, offline imports
├── test_language_engine_phase2.py   # Calibration, 20-language eval, code-mixed scoring
├── test_request_limits.py           # Per-route body caps, rate limits, frame cap
├── test_vision.py                   # Consent, frame limits, burst summary
├── test_vision_cues.py              # Movement cues, honest unknown states, endpoint
├── test_voice.py                    # Consent, WAV limits, transcript language
├── test_local_provider.py           # Loopback rules, outages, local model over HTTP
├── test_memory.py                   # Consent, encryption at rest, delete/wipe
├── test_permissions.py              # Gate lifecycle, client key enforcement
├── test_ratelimit.py                # Limiter, 429 and body-cap tests
├── test_runtime_health.py           # Runtime probe, redaction, verify script
├── test_training_evaluator.py       # Language, refusal and leak gates
├── test_training_pipeline.py        # Config rules, manifest, reproducible split
├── test_training_records.py         # Record quality, privacy patterns, dedup
├── test_resilience.py               # Redaction, retries, language regression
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
