# [Tazvera AI 04/10] Local multilingual voice pipeline

> Draft implementation workstream. This PR is intentionally opened as a hand-off slot; implementation is not complete yet.

## Goal
Complete opt-in local STT/TTS with interruption, cancellation and Marathi/Hindi/English evaluation.

## First required action: inspect current code
Inspect local_voice.py, local_provider.py, voice routes, UI and installed local runtime dependencies.
Do not assume a module exists; verify exact files and call paths in this branch before edits. Record findings and cite file paths/line ranges in the PR discussion.

## Acceptance criteria
- [ ] No background recording; explicit microphone consent.
- [ ] No cloud endpoint or automatic model download.
- [ ] Missing dependencies reported honestly.
- [ ] Hardware-only validation separated from CI.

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
