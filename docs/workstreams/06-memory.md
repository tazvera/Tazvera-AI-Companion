# [Tazvera AI 06/10] Multilingual semantic memory and provenance

> Draft implementation workstream. This PR is intentionally opened as a hand-off slot; implementation is not complete yet.

## Goal
Improve approved memory retrieval across Marathi, Hindi and English with provenance and reliable deletion.

## First required action: inspect current code
Inspect memory_retrieval.py, semantic_memory.py, long_term_memory.py and memory.py before changing retrieval.
Do not assume a module exists; verify exact files and call paths in this branch before edits. Record findings and cite file paths/line ranges in the PR discussion.

## Acceptance criteria
- [ ] No cross-user or unconsented memory retrieval.
- [ ] Every result carries source/provenance.
- [ ] Delete/wipe removes derived indexes and caches.
- [ ] Offline lexical fallback works without network access.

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
