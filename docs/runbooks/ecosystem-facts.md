# Grounded Chain and Wallet Answers

Operational guide accompanying [ECOSYSTEM.md](ECOSYSTEM.md).

## Purpose

Answer ecosystem questions only from sourced, current facts.

## Interfaces and settings

- `/ecosystem/facts`
- `/ecosystem/import`
- `network`
- `transactions`
- `security`
- `fees`
- `wallet`
- `official`
- `unfinished`

## Operating principles

This guide documents operational checks only. It does not add capabilities or claim that checks have been executed. The implementation and its tests are authoritative if any detail differs. Keep secrets out of source control, logs, screenshots, and issue reports.

Require a source for every stored fact. Keep official capabilities separate from unfinished work. Review fee, network, and security facts whenever the product changes; do not let a model invent missing values.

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

- [ECOSYSTEM.md](ECOSYSTEM.md)
- [Security architecture](../SECURITY-ARCHITECTURE.md)
- [Project status](../STATUS.md)

This is an operational checklist, not evidence of a passing test or healthy deployment.
