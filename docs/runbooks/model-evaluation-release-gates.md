# Model Evaluation and Release Gates

## Purpose

Make model changes measurable and reproducible before they are recommended for release.

## Source files and tests to inspect

- `training/evaluator.py`
- `training/evaluate_local.py`
- `ecosystem_eval.py`
- `test_training_evaluator.py`
- `test_evaluate_local.py`
- `test_model_eval.py`

## Operating guidance

A model response that looks plausible is not evidence of correctness. Evaluate against a fixed, versioned set of cases and record the model, prompt, runtime, and evaluator revision. Keep safety, grounding, language quality, and refusal behavior visible as separate dimensions. This checklist does not claim that any evaluation has passed.

## Review sequence

1. Identify the exact model artifact and runtime configuration.
2. Pin the evaluation dataset and evaluator revision.
3. Separate correctness, grounding, safety, language, and latency measurements.
4. Inspect failed examples instead of relying only on an aggregate score.
5. Compare results against the previous known baseline.
6. Confirm that evaluation fixtures do not leak into training data.
7. Store reproducible results without including private prompts or credentials.

## Regression checklist

- [ ] Evaluation inputs are versioned and reproducible.
- [ ] Model and runtime identity are recorded.
- [ ] Safety and refusal cases are included.
- [ ] Grounding and unsupported-claim cases are included.
- [ ] Marathi and other supported-language cases are represented.
- [ ] Failures remain visible in reports.
- [ ] Baseline comparisons use the same cases and scoring rules.
- [ ] No unexecuted evaluation is reported as passing.

## Change record

Record model identifier, artifact checksum, runtime version, dataset revision, evaluator revision, command, and observed results. Do not store user secrets in evaluation fixtures.

## Related references

- `training/evaluator.py`
- `docs/LOCAL-BRAIN-EVAL.md`
- `docs/TEST-REPORT.md`
