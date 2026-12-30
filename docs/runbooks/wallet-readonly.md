# Read-only Wallet Integration Operations

Operational guide accompanying [WALLET.md](WALLET.md).

## Purpose

Keep wallet context strictly observational and incapable of signing or sending.

## Interfaces and settings

- `WALLET_READ_URL`
- `WALLET_ADDRESS`
- `WALLET_NET`
- `read_only`
- `503`
- `RPC`

## Operating principles

This guide documents checks only; it does not add capabilities or claim that checks have been executed. The current implementation and its tests are authoritative if any detail differs. Keep secrets out of source control, logs, screenshots, and issue reports.

Configure only trusted read endpoints. A missing network RPC setting should produce a clear unavailable response. Never place seed phrases, private keys, signing endpoints, or transaction submission capabilities in this integration.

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

- [WALLET.md](WALLET.md)
- [Security architecture](../SECURITY-ARCHITECTURE.md)
- [Project status](../STATUS.md)

This is an operational checklist, not evidence of a passing test or healthy deployment.
