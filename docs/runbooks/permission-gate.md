# Permission Gate Operations

> Operational companion to [ACTIONS.md](ACTIONS.md).

## Purpose

Keep device actions behind explicit approval and one-time execution.

## Scope and boundaries

This runbook describes operator checks; it does not grant new capabilities or change the application's security model.
Use the current implementation and its tests as the authority when a detail differs from this guide.
Do not treat a successful HTTP response as proof that an external action completed.
Keep secrets in the deployment environment or approved secret store, never in source files or support messages.

## Relevant interfaces and settings

- `/actions/pending`
- `/device/commands`
- `/device/commands/{id}/execute`
- `open_page`
- `set_avatar_state`
- `say`

## Before making a change

1. Identify the environment and the exact component being changed.
2. Read the linked feature document and the corresponding implementation.
3. Record the current configuration without copying secret values.
4. Confirm the intended behavior and the failure behavior.
5. Make one focused change at a time so regressions can be isolated.

## Operational checks

- Confirm the feature is enabled only when its prerequisites are present.
- Confirm invalid input is rejected with a clear, bounded error.
- Confirm disabled or unavailable dependencies do not silently appear healthy.
- Confirm sensitive values are not included in responses or logs.
- Confirm the documented limits are enforced at the boundary, not only in the UI.
- Confirm retrying a failed request cannot duplicate a sensitive operation.
- Confirm optional functionality can be disabled without disabling unrelated core routes.
- Confirm the operator can distinguish a configuration problem from a dependency outage.

## Failure handling

When a check fails, preserve the error and the environment details needed to reproduce it, excluding credentials and personal data.
Do not weaken authentication, consent, validation, rate limits, or permission checks to make the symptom disappear.
If the feature is optional, disable it safely and keep the rest of the service available where supported.
If the failure affects a security boundary, stop rollout until the boundary has been restored and verified.

## Regression checklist

- [ ] Expected valid input follows the documented path.
- [ ] Missing configuration is reported clearly.
- [ ] Malformed and oversized input is rejected.
- [ ] Unauthorized requests are rejected.
- [ ] Repeated requests do not cause duplicate sensitive effects.
- [ ] Error responses do not disclose secrets or internal exception details.
- [ ] Optional dependencies fail closed or fall back as documented.
- [ ] Existing unrelated functionality remains available.
- [ ] Documentation matches the observed behavior.

## Change record

For each operational change, record:

| Field | Value to record |
| --- | --- |
| Date | UTC date and time |
| Environment | local, staging, or production |
| Component | exact route, module, or setting |
| Change | concise description |
| Evidence | test or workflow result |
| Outcome | observed result, including failures |

## Related documentation

- [ACTIONS.md](ACTIONS.md)
- [Security architecture](../SECURITY-ARCHITECTURE.md)
- [Project status](../STATUS.md)

---

This runbook is operational guidance. It does not claim that a check has been run or that a deployment is healthy.