# Model training pipeline workstream

> Draft hand-off PR. The implementation is not complete yet.

## Goal
Create a governed, reproducible route to evaluate and train a local Tazvera model without claiming one exists prematurely.

## Acceptance criteria
- [ ] Dataset builds reproducibly from pinned manifests.
- [ ] Unconsented personal conversations are excluded.
- [ ] PII/secret scans block unsafe exports.
- [ ] Per-language and safety evaluation results are reported.

## Required workflow
- Audit the current implementation and cite exact file paths/lines before editing.
- Add regression tests first; implement only this workstream.
- Run focused tests and the full `pytest -q` suite; fix and rerun all failures.
- Never weaken/delete tests to obtain green CI.
- Report exact test counts and CI run URL; separate hardware/model checks from CI.
- Do not merge until required checks are green and maintainer approval is given.
