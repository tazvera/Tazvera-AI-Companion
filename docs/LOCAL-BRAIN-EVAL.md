# Checking the local brain

`training/evaluate_local.py` measures how an already-installed local model
answers ten synthetic cases. It trains nothing, and it does not make the model
smarter — it tells you whether the model you have is good enough to use.

## Dataset only (default, no model, no network)

```
python -m training.evaluate_local
```

This validates `training/eval_cases.jsonl` and prints the counts. Every case is
`indeterminate` because nothing was asked. Use it in CI and before a run.

## Live, against the model you already installed

```
python -m training.evaluate_local --live --model qwen2.5:3b
```

- Only loopback Ollama is accepted; a cloud address is refused.
- Nothing is downloaded. If the model is not installed, the tool says so and
  exits non-zero.
- `--timeout` must be a positive number.
- Answers are judged, not printed: you get pass / fail / indeterminate per case
  and a per-language summary. `--json` gives the whole report.

Exit codes: `0` all judged cases passed, `1` something failed, `2` the dataset
or the address is unusable, `3` the model never answered.

## Through the app, not just the model

```
python -m training.evaluate_local --live --model qwen2.5:3b --pipeline
```

Without `--pipeline` the harness asks the model directly: that measures the
model. With it, each case goes through `/chat`, so the persona, the memory
retrieval and the fact store are all in play — that measures the companion.
Both score the same way, and both print the same report.

## What the score means

Each case says what it expects in plain terms: the right script, a marker
phrase, or the absence of a fact it should have ignored. A case with no marker
to judge by is reported `indeterminate` instead of being pushed into pass or
fail.

That makes this a check, not a proof. Marker matching cannot tell a good answer
from a lucky one, and a small model's answers vary between runs — run it twice
before believing a number.

## What it does not do

- It does not train or fine-tune anything.
- It does not download a model; that is a manual step, and it costs data and
  disk.
- It does not touch settings, memory, encryption or the wallet paths.
- Zero API cost is not zero cost: the electricity and the hardware are yours.

The model being measured is a general base model. Tazvera's own model does not
exist yet.
