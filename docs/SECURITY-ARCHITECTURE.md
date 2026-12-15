
# Tazvera AI Companion — Security Architecture

## 1. Core Principle

Security and user privacy must come before features.

No feature should bypass security controls.

## 2. Privacy Principles

- Collect only necessary data.
- Do not store conversations without user consent.
- Do not expose private user information.
- Provide a way to disable memory.
- Never use private conversations for training without explicit consent.

## 3. API Key Protection

- Never hardcode API keys.
- Read secrets from environment variables.
- Never return secrets in API responses.
- Never write secrets to application logs.
- Keep `.env` files out of Git.

## 4. User Permission System

The companion must ask for permission before:

- Sending messages on behalf of the user.
- Accessing private files.
- Performing financial actions.
- Executing system commands.
- Sharing personal information.

No automatic financial transaction signing.

## 5. Memory Security

- Memory must be disabled by default.
- Store only information approved by the user.
- Protect stored memory.
- Allow users to review and delete their data.
- Do not store passwords, private keys or recovery phrases.

## 6. AI Provider Security

- Keep AI provider credentials on the backend.
- Validate all provider responses.
- Apply request timeouts.
- Handle provider errors safely.
- Never trust AI output as executable instructions.

## 7. API Security

- Validate incoming requests.
- Limit request size.
- Add rate limiting before public deployment.
- Avoid exposing internal error details.
- Use HTTPS in production.

## 8. Testing Requirements

- Test invalid input.
- Test empty input.
- Test missing configuration.
- Test permission boundaries.
- Test secret leakage prevention.
- Test memory disabled behavior.

## 9. Development Rules

- Write tests before implementation.
- Make one focused change at a time.
- Never weaken tests to make CI pass.
- Require green CI before merging.
- Review security impact before adding features.

## 10. Current Security Status

This document defines design requirements.

It does not mean all security controls are implemented.
Security must be verified through code review and testing.

## 11. Implementation Status (v0.1.0)

This table records what is actually enforced in code today. Anything marked
"planned" is a requirement, not a working control.

| Requirement | Status | Where |
| --- | --- | --- |
| Secrets only from the environment | Implemented | `config.load_settings` |
| Secret hidden from logs / `repr()` | Implemented | `Settings.ai_api_key` (`repr=False`) |
| Secret scrubbing in error text | Implemented: literal secrets plus Google, OpenAI, GitHub and Bearer token shapes are replaced with `***REDACTED***` | `redact.py` |
| Secret never returned by an endpoint | Implemented and tested | `test_health_does_not_expose_api_key` |
| `.env` kept out of Git | Implemented | `.gitignore`, `.env.example` only |
| Memory disabled by default | Implemented (flag only, no memory exists) | `Settings.memory_enabled` |
| Voice disabled by default | Implemented (flag only, no voice exists) | `Settings.voice_enabled` |
| Request validation | Implemented | `ChatRequest` (`max_length`, `Language` allow-list) |
| Per-route request size | Implemented: 64 KB for JSON routes, `VOICE_MAX_BYTES` for `/voice/*`, `VISION_MAX_BYTES` for `/vision/*`, capped again at 4x for a frame burst | `main.guard_request` |
| Rate limit every expensive route | Implemented: `/chat`, `/voice/*` and `/vision/*` share the limiter; `/` and `/health` stay unlimited so monitoring never gets a 429 | `ratelimit.py`, `main.RATE_LIMITED_PATHS` |
| Limit request size | Implemented: per-message cap of 2000 characters plus a global body cap of 64 KB (413) | `main.MAX_MESSAGE_LENGTH`, `Settings.max_request_bytes` |
| Errors do not leak internals | Implemented: no stack traces in responses; 422 bodies are FastAPI's standard validation detail | FastAPI defaults |
| Rate limiting | Implemented for `/chat`: in-memory fixed window, 100 requests / 60 s per client, 429 with `Retry-After`. Per process only; a multi-worker deployment needs a shared store. | `ratelimit.py`, `Settings.rate_limit_requests` |
| Authentication / user accounts | Optional shared client key (`X-Tazvera-Key`), enforced only when `CLIENT_API_KEY` is set. No per-user accounts. | `main.require_client_key` |
| Permission system for actions | Implemented as a gate: request → approve/reject, handler runs once, unregistered types refused. `/chat` routes money/wallet/transfer requests into it instead of answering them. No real handlers yet. | `permissions.py`, `brain.detect_sensitive_intent` |
| Memory encryption, review and delete | Implemented: Fernet-encrypted SQLite, consent required, list/delete/wipe; startup fails without a valid key | `memory.py` |
| Voice and camera need consent | Implemented: transcription requires `microphone_consent=true`, frame analysis requires `camera_consent=true`, both are 403 otherwise, and both are off unless enabled | `local_voice.py`, `local_vision.py` |
| No biometric identity stored | Implemented: vision returns presence, attention and posture only, with `frame_retained` and `biometric_identity_stored` always false. No face recognition, no embeddings. | `local_vision.py` |
| Chain access is read-only | Implemented: loopback-only RPC, a six-method allow-list, and a keyword block that refuses sign/send/broadcast/consensus methods before a request is built. No signing, no keys, no consensus control. | `chain_intelligence.py` |
| Local provider stays local | Implemented: `local_provider.py` refuses any non-loopback host or non-http scheme at startup, never downloads a model, and turns every failure into a 503 | `local_provider.py` |
| Provider timeouts and response validation | Timeout (`AI_TIMEOUT_SECONDS`) is handed to every provider; transient failures retry up to `AI_MAX_ATTEMPTS`; provider error text is scrubbed of secrets (`redact_secrets`) and the API answers 503 with a fixed message. No provider is connected yet, so nothing is actually timed out. | `brain.py`, `Settings.ai_timeout_seconds` |
| HTTPS in production | Deployment concern, not in code | — |

Boolean settings fail loudly on an unrecognised value, so a typo such as
`MEMORY_ENABLED=maybe` stops startup instead of silently changing a
privacy-relevant behaviour.
