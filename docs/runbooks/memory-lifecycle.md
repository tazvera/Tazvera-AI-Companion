# Memory Lifecycle and Retention

## Purpose

Keep stored memory bounded, consent-aware, and deletable.

## Source files and tests to inspect

- `long_term_memory.py`
- `memory.py`
- `memory_worth.py`
- `test_memory_lifecycle_hardening.py`
- `test_part18_delete.py`

## Operational guidance

Inspect every create, update, search, export, and delete path. Verify retention limits are enforced by the storage layer, deletion removes the intended records, and failed writes do not leave partially updated state. Keep consent decisions explicit and avoid logging memory contents.

This document is a review checklist, not a claim that the current implementation has passed these checks. The source code and executable tests are authoritative. Confirm each behavior against the checked-out revision before relying on it.

## Review sequence

1. Trace the complete request or data lifecycle from the public entry point to storage or provider boundary.
2. Identify trust boundaries and the exact validation performed at each boundary.
3. Check behavior for missing, malformed, oversized, and repeated input.
4. Check failure handling, timeouts, and partial-operation cleanup.
5. Confirm diagnostics do not disclose credentials or private user content.
6. Add focused regression tests for each discovered edge case.
7. Record the exact test command and observed result; never infer a pass from a successful commit.

## Regression checklist

- [ ] Valid requests retain the documented behavior.
- [ ] Missing prerequisites fail clearly and safely.
- [ ] Invalid input is rejected before expensive work.
- [ ] Repeated requests cannot create unintended duplicate effects.
- [ ] Failure paths leave state consistent.
- [ ] Sensitive values are absent from logs and error responses.
- [ ] Optional dependencies can fail without masking the failure.
- [ ] Existing tests and new regression tests are executed in CI.

## Incident notes

Capture the revision, environment, timestamp, non-sensitive error, and relevant request identifier. Do not include raw credentials, session cookies, private keys, recovery phrases, or private memory contents in reports. Preserve a reproducible test case whenever possible.

## Related references

- `long_term_memory.py`
- `docs/SECURITY-ARCHITECTURE.md`
- `docs/TEST-REPORT.md`
