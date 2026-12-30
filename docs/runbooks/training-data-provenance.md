# Training Data Provenance and Dataset Review

## Purpose

Keep training and evaluation records traceable, consent-aware, and suitable for their intended use.

## Source files and tests to inspect

- `dataset.py`
- `training/records.py`
- `training/export.py`
- `test_dataset.py`
- `test_training_records.py`
- `test_training_export.py`

## Operating guidance

Do not treat every conversation or imported record as training data by default. Verify the source, permitted purpose, consent state, and removal behavior before exporting records. Separate evaluation examples from training examples to reduce leakage. This checklist does not claim that these controls have been executed or verified.

## Review sequence

1. Trace record ingestion through normalization, storage, filtering, and export.
2. Identify the source and consent metadata retained for each record.
3. Check that records without required provenance are excluded.
4. Check that deleted or withdrawn records are excluded from future exports.
5. Verify that evaluation fixtures are not accidentally included in training output.
6. Inspect export formats for identifiers and private conversation content.
7. Add regression tests for missing provenance, revoked consent, and deletion.

## Regression checklist

- [ ] Each exportable record has traceable provenance.
- [ ] Consent requirements are checked before export.
- [ ] Withdrawn or deleted records are excluded.
- [ ] Evaluation data remains isolated from training data.
- [ ] Exported records do not contain unnecessary personal data.
- [ ] Malformed records fail safely and are counted transparently.
- [ ] Tests cover filtering and export boundaries.

## Change record

Record dataset revision, source category, consent policy version, export command, output checksum, and observed test results. Never attach private user records or credentials to a public issue.

## Related references

- `dataset.py`
- `training/records.py`
- `training/export.py`
- `docs/AI-AGENT-REPORTS.md`
