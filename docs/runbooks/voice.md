# Voice Feature Operations

> Operator guide accompanying [VOICE.md](VOICE.md).

## Purpose

Operate speech input and output as separate optional local capabilities.

## Scope

This guide documents operational checks only. It does not add capabilities, change security policy, or claim that checks have been executed. When this guide differs from the implementation, the implementation and its tests are authoritative.

## Interfaces and settings

- `/voice/transcribe`
- `/voice/speak`
- `/voice/status`
- `VOICE_ENABLED`
- `VOICE_MAX_BYTES`
- `VOICE_MAX_SECONDS`

## Before rollout

1. Identify the environment and the component being changed.
2. Read the linked feature document and inspect the current implementation.
3. Record configuration names without copying secret values.
4. Confirm prerequisites and expected failure behavior.
5. Make one focused change at a time.

## Operational checks

Require explicit microphone consent before transcription. Keep audio size and duration bounded. Verify STT and TTS independently, and confirm the status endpoint names missing local dependencies rather than claiming voice is ready.

- Confirm the feature is enabled only when its prerequisites exist.
- Confirm invalid, missing, and oversized input is rejected clearly.
- Confirm secrets and personal data are not returned or written to logs.
- Confirm repeated requests cannot duplicate sensitive effects.
- Confirm optional dependencies can be unavailable without falsely reporting success.
- Confirm unrelated core routes remain usable when this optional feature is disabled.

## Failure handling

Preserve the error and enough environment detail to reproduce it, excluding credentials and personal data. Do not weaken authentication, consent, validation, rate limits, or permission checks to hide a failure. If the feature is optional, disable it safely where supported. If a security boundary is affected, stop rollout until the boundary is restored and verified.

## Regression checklist

- [ ] Valid input follows the documented path.
- [ ] Missing configuration is reported clearly.
- [ ] Malformed and oversized input is rejected.
- [ ] Unauthorized requests are rejected.
- [ ] Retries do not duplicate sensitive effects.
- [ ] Error responses do not disclose secrets or internal exception details.
- [ ] Optional dependencies fail or fall back as documented.
- [ ] Unrelated functionality remains available.
- [ ] Documentation matches observed behavior.

## Change record

| Field | Record |
| --- | --- |
| Date | UTC date and time |
| Environment | local, staging, or production |
| Component | exact route, module, or setting |
| Change | concise description |
| Evidence | test or workflow result |
| Outcome | observed result, including failures |

## Related documentation

- [VOICE.md](VOICE.md)
- [Security architecture](../SECURITY-ARCHITECTURE.md)
- [Project status](../STATUS.md)

---

This runbook is guidance, not evidence that a test or deployment has passed.
