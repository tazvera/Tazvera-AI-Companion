# What this machine can carry

A small computer is not a problem to be worked around; it is a fact to be
respected. `GET /machine` reads two numbers — free disk and total memory — and
answers three questions.

## What it holds back

- **3 GB of disk** for the system, the database and your own files.
- **2 GB of memory** for the operating system and the browser.

A model gets what is left. A 4.7 GB vision model on a laptop with 6 GB free is
not a feature; it is a mistake waiting to happen.

## What it tells you

| Field | Meaning |
| --- | --- |
| `recommended_text_model` | the largest text model that fits |
| `vision_model_fits` | whether a vision model can be held at all |
| `notes` | what to leave off, in plain words |
| `warnings` | settings that already ask for more than the hardware has |
| `suggested_env` | the variables to set, ready to copy |

`suggested_env` returns `AI_MODEL` and `VISION_ENABLED`. When a vision model
does not fit it sets `VISION_ENABLED=false`, because turning it on would only
produce 503s and a slower machine.

## On a small machine

The companion still works: chat, memory, facts, events, the page and the avatar
all run. What you give up is scene description and speech, which need models
that do not fit.

`/selfcheck` follows the same rule — it will not tell you to download something
`/machine` says cannot be held.

## What it will never do

- Measure anything beyond free disk and total memory.
- Send those numbers anywhere.
- Install, delete or resize anything.
