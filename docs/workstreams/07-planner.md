# [Tazvera AI 07/10] Evidence-based reasoning and task planner

> Draft implementation workstream. This PR is intentionally opened as a hand-off slot; implementation is not complete yet.

## Goal
Build bounded, resumable multi-step plans with evidence-backed progress states.

## First required action: inspect current code
Inspect reasoning.py, brain.py, asking.py, reply_retry.py and selfcheck.py; distinguish text claims from actual execution.
Do not assume a module exists; verify exact files and call paths in this branch before edits. Record findings and cite file paths/line ranges in the PR discussion.

## Acceptance criteria
- [ ] A step cannot be marked complete without tool/result evidence.
- [ ] Sensitive actions pause for explicit approval.
- [ ] Budgets prevent loops and runaway execution.
- [ ] Failures have safe retry/cancel paths.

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
