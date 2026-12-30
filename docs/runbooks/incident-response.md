# Companion Incident Triage Runbook

Operational guide accompanying [STATUS.md](STATUS.md).

## Purpose

Triage service failures without weakening security controls.

## Interfaces and references

- `/health`
- `/selfcheck`
- `/session`
- `429`
- `503`
- `logs`

## Operating principles

This guide documents operational checks only. It does not add capabilities or claim that checks have been executed. The current implementation and its tests are authoritative if any detail differs. Keep secrets and personal data out of logs, screenshots, and issue reports.

Start with health and self-check results, then isolate the failing subsystem. Record timestamps and request identifiers where available. Never paste secrets, session cookies, private keys, or recovery phrases into issue reports. Disable an optional subsystem rather than bypassing its guard.

## Before action

1. Identify the affected environment and component.
2. Collect timestamps and non-sensitive error details.
3. Check the documented health and diagnostic endpoints.
4. Compare current behavior with the feature documentation.
5. Change one variable at a time and preserve the ability to roll back.

## Checklist

- [ ] The observed failure is reproducible or its timing is recorded.
- [ ] Health and self-check results are captured.
- [ ] Authentication and permission boundaries remain enabled.
- [ ] Secrets, session cookies, private keys, and recovery phrases are not shared.
- [ ] Optional components are isolated without disabling unrelated functionality.
- [ ] Any rollback is documented and verified.
- [ ] Test and workflow results are recorded accurately.
- [ ] Follow-up work has an owner and a reproducible description.

## Failure handling

Do not hide failures by weakening security controls. If a security boundary may be compromised, stop rollout and restore the boundary before resuming normal operation. If an optional dependency is unavailable, disable it safely where supported and report the limitation clearly.

## Change record

| Field | Record |
| --- | --- |
| Date | UTC date and time |
| Environment | local, staging, production |
| Component | exact route or module |
| Symptom | concise observed behavior |
| Evidence | logs, tests, or workflow URL without secrets |
| Resolution | actual action and observed outcome |

## Related documentation

- [STATUS.md](STATUS.md)
- [Security architecture](../SECURITY-ARCHITECTURE.md)
- [Project status](../STATUS.md)

This runbook is guidance and does not assert that any incident, test, or release has passed.
