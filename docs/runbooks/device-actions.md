# Device Action Allowlist Operations

Operational guide accompanying [ACTIONS.md](ACTIONS.md).

## Purpose

Keep the device bridge limited to the documented action allowlist.

## Interfaces and settings

- `open_page`
- `set_avatar_state`
- `say`
- `/device/commands`
- `/actions/pending`
- `500 characters`

## Operating principles

This guide documents operational checks only. It does not add capabilities or claim that checks have been executed. The implementation and its tests are authoritative if any detail differs. Keep secrets out of source control, logs, screenshots, and issue reports.

Only document and expose actions that have a bounded, testable effect. Reject unknown names and out-of-range arguments. Do not add filesystem, shell, remote-machine, wallet-signing, or money-moving actions to this interface.

## Before rollout

1. Identify the target environment and exact component.
2. Read the linked feature document and inspect the current implementation.
3. Record configuration names without copying secret values.
4. Confirm prerequisites and expected failure behavior.
5. Make one focused change at a time.

## Regression checklist

- [ ] Required configuration is present and valid.
- [ ] Missing configuration produces a clear failure.
- [ ] Invalid and oversized input is rejected.
- [ ] Unauthorized requests are rejected.
- [ ] Secrets and personal data are absent from responses and logs.
- [ ] Repeated requests cannot duplicate sensitive effects.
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

- [ACTIONS.md](ACTIONS.md)
- [Security architecture](../SECURITY-ARCHITECTURE.md)
- [Project status](../STATUS.md)

This is an operational checklist, not evidence of a passing test or healthy deployment.
