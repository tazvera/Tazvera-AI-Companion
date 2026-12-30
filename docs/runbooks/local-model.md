# Local Model Runtime Operations

Operational guide accompanying [RUNNING-LOCALLY.md](RUNNING-LOCALLY.md).

## Purpose

Run the companion against a model hosted on the same machine.

## Interfaces and settings

- `AI_PROVIDER`
- `AI_MODEL`
- `AI_BASE_URL`
- `/health`
- `Ollama`
- `verify_local_runtime.py`

## Operating principles

This guide documents operational checks only. It does not add capabilities or claim that checks have been executed. The implementation and its tests are authoritative if any detail differs. Keep secrets out of source control, logs, screenshots, and issue reports.

Check the local runtime before starting the app. Select an installed model explicitly for repeatable deployments. Keep the provider endpoint loopback-only and distinguish a reachable runtime from a model that is actually installed.

## Before rollout

1. Identify the target environment and exact component.
2. Read the linked feature document and inspect the current implementation.
3. Record configuration names without copying secret values.
4. Confirm prerequisites and expected failure behavior.
5. Make one focused change at a time.

## Regression checklist

- [ ] Required configuration is present and valid.
- [ ] Missing dependencies are reported clearly.
- [ ] Invalid input is rejected without a traceback in the public response.
- [ ] Optional components can be disabled without breaking unrelated routes.
- [ ] No credentials or private data appear in logs or responses.
- [ ] Retrying a failed operation cannot duplicate side effects.
- [ ] The observed behavior agrees with the feature documentation.
- [ ] Test and workflow outcomes are recorded accurately.

## Failure handling

Capture enough non-sensitive detail to reproduce the failure. Do not bypass authentication, validation, consent, or permission checks. Disable an optional component safely when possible. Stop rollout if a security boundary is affected until it is restored and verified.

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

- [RUNNING-LOCALLY.md](RUNNING-LOCALLY.md)
- [Security architecture](../SECURITY-ARCHITECTURE.md)
- [Project status](../STATUS.md)

This checklist is guidance, not evidence that a test or deployment has passed.
