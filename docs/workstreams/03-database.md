# [Tazvera AI 03/10] Durable database and safe schema migrations

> Draft implementation workstream. This PR is intentionally opened as a hand-off slot; implementation is not complete yet.

## Goal
Introduce durable transactional persistence and versioned migrations.

## First required action: inspect current code
Audit current stores, persistence paths, encryption, retention and deletion before selecting a database design.
Do not assume a module exists; verify exact files and call paths in this branch before edits. Record findings and cite file paths/line ranges in the PR discussion.

## Acceptance criteria
- [ ] Restart persistence is covered by tests.
- [ ] Migrations and interrupted-write recovery are tested.
- [ ] Backup/restore round trip passes.
- [ ] Secrets and wallet private keys are never persisted in plaintext.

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
