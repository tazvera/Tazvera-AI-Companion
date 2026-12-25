# [Tazvera AI 05/10] Privacy-safe local vision pipeline

> Draft implementation workstream. This PR is intentionally opened as a hand-off slot; implementation is not complete yet.

## Goal
Add optional local object detection with explicit camera consent and no biometric identification.

## First required action: inspect current code
Inspect local_vision.py, vision routes, UI camera lifecycle and model-loading behavior.
Do not assume a module exists; verify exact files and call paths in this branch before edits. Record findings and cite file paths/line ranges in the PR discussion.

## Acceptance criteria
- [ ] No consent means no frame processing.
- [ ] Frames are not persisted by default.
- [ ] No face recognition, identity embeddings or emotion inference.
- [ ] Model weights load only from explicitly configured local paths.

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
