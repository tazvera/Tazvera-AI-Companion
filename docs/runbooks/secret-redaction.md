# Secret Redaction and Diagnostic Logging

## Purpose

Prevent credentials and private material from leaking through diagnostics.

## Source files and tests to inspect

- `redact.py`
- `safety.py`
- `test_pii.py`
- `test_safety.py`
- `logs`

## Operational guidance

Review redaction at every logging boundary, including exception messages and nested structures. Test common API-token, session-cookie, private-key, and wallet-secret formats. Redaction should preserve useful diagnostic context without retaining the secret itself.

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

- `redact.py`
- `docs/SECURITY-ARCHITECTURE.md`
- `docs/TEST-REPORT.md`
