# Secure device bridge workstream

> Draft hand-off PR. The implementation is not complete yet.

## Goal
Implement typed allow-listed device actions with exact-payload approvals, expiry, replay protection and auditability.

## Acceptance criteria
- [ ] No device action runs without explicit approval.
- [ ] Approvals expire and cannot be replayed or altered.
- [ ] Unknown action types and invalid arguments fail closed.
- [ ] Arbitrary shell, unrestricted filesystem and financial signing remain disabled.

## Required workflow
- Audit the current implementation and cite exact file paths/lines before editing.
- Add regression tests first; implement only this workstream.
- Run focused tests and the full `pytest -q` suite; fix and rerun all failures.
- Never weaken/delete tests to obtain green CI.
- Report exact test counts and CI run URL; separate hardware/model checks from CI.
- Do not merge until required checks are green and maintainer approval is given.
