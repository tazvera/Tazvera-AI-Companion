# Memory Operations and User Consent

Operational guide accompanying [LONG-TERM-MEMORY.md](LONG-TERM-MEMORY.md).

## Purpose

Treat memory writes as consent-gated data operations.

## Interfaces and settings

- `MEMORY_ENABLED`
- `MEMORY_ENCRYPTION_KEY`
- `POST /events`
- `GET /events`
- `DELETE /events`
- `user_consent`

## Operating principles

This guide documents checks only; it does not add capabilities or claim that checks have been executed. The current implementation and its tests are authoritative if any detail differs. Keep secrets out of source control, logs, screenshots, and issue reports.

Keep memory disabled unless its encryption key and storage are configured. Verify create, search, single-delete, and delete-all behavior. Disabled memory must fail clearly and never silently store plaintext.

## Before rollout

1. Identify the target environment and exact component.
2. Read the linked feature document and inspect the implementation.
3. Record configuration names, never secret values.
4. Confirm prerequisites and expected failure behavior.
5. Make one focused change at a time.

## Checks

- [ ] The feature is enabled only when prerequisites are present.
- [ ] Missing configuration produces a clear failure.
- [ ] Malformed and oversized inputs are rejected.
- [ ] Unauthorized requests are rejected.
- [ ] Secrets and personal data are absent from responses and logs.
- [ ] Retries cannot duplicate sensitive effects.
- [ ] Optional dependencies fail or fall back as documented.
- [ ] Disabling this feature leaves unrelated routes usable.
- [ ] Documentation matches observed behavior.

## Failure handling

Preserve enough non-sensitive detail to reproduce a failure. Do not weaken authentication, consent, validation, rate limits, or permission checks to hide a symptom. Disable an optional subsystem safely where supported. Stop rollout if a security boundary is affected until it is restored and verified.

## Change record

| Field | Record |
| --- | --- |
| Date | UTC date and time |
| Environment | local, staging, production |
| Component | route, module, or setting |
| Change | concise description |
| Evidence | test or workflow result |
| Outcome | observed result, including failures |

## Related documentation

- [LONG-TERM-MEMORY.md](LONG-TERM-MEMORY.md)
- [Security architecture](../SECURITY-ARCHITECTURE.md)
- [Project status](../STATUS.md)

This is an operational checklist, not evidence of a passing test or healthy deployment.
