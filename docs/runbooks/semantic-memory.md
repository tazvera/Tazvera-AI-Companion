# Semantic Memory Operations

Operational guide accompanying [SEMANTIC-MEMORY.md](SEMANTIC-MEMORY.md).

## Purpose

Enable local semantic retrieval only when its model is already available.

## Interfaces and settings

- `MEMORY_SEMANTIC_ENABLED`
- `MEMORY_EMBEDDING_MODEL_PATH`
- `MEMORY_SEMANTIC_THRESHOLD`
- `local_files_only`
- `trust_remote_code`
- `lexical fallback`

## Operating principles

This guide documents checks only; it does not add capabilities or claim that checks have been executed. The current implementation and its tests are authoritative if any detail differs. Keep secrets out of source control, logs, screenshots, and issue reports.

Keep semantic retrieval optional and local. Do not trigger model downloads at runtime. Missing packages or model paths should fall back to lexical retrieval without taking chat offline.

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

- [SEMANTIC-MEMORY.md](SEMANTIC-MEMORY.md)
- [Security architecture](../SECURITY-ARCHITECTURE.md)
- [Project status](../STATUS.md)

This is an operational checklist, not evidence of a passing test or healthy deployment.
