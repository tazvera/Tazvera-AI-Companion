# [Tazvera AI 02/10] Authentication, user isolation and session security

> Draft implementation workstream. This PR is intentionally opened as a hand-off slot; implementation is not complete yet.

## Goal
Implement explicit user/session boundaries and fail-closed authorization.

## First required action: inspect current code
Audit session/auth middleware, chat/session ownership, memory, export, action approval and CSRF/origin handling before changing code.
Do not assume a module exists; verify exact files and call paths in this branch before edits. Record findings and cite file paths/line ranges in the PR discussion.

## Acceptance criteria
- [ ] Cross-user read/write/approval isolation tests pass.
- [ ] Expired, revoked and missing credentials fail closed.
- [ ] Secrets never appear in logs or API responses.
- [ ] Local single-user mode remains usable with documented boundaries.

## Required engineering workflow
1. Add focused regression tests before implementation.
2. Implement only within this workstream; do not modify main or unrelated branches.
3. Run focused tests, then the full `pytest -q` suite.
4. Fix failures and rerun; never delete/weaken tests to obtain a green result.
5. Report exact passed/failed/skipped counts and CI run URL.
6. Keep hardware/model checks distinct from CI results.
7. Do not merge until all required checks are green and maintainer approval is given.

## Status
- [ ] Code audit
- [ ] Tests added
- [ ] Implementation complete
- [ ] Full test suite green
- [ ] CI green
- [ ] Review approved
