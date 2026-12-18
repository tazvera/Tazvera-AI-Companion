# Where the project stands

Written from the code and a real run, not from a plan. If a line here says
"works", it has a test and it answered on a running server.

## What works today

| Layer | State | Notes |
| --- | --- | --- |
| API, validation, rate limits | works | per-route body caps, 429 on abuse |
| Encrypted memory + consent | works | SQLite + Fernet; memory without a key refuses to start |
| Permission gate + device queue | works | nothing reaches a device before approval |
| Language detection | works | 20 languages, calibrated confidence |
| Reply language check | works | one corrective retry, then `language_mismatch` is labelled |
| Conversation thread | works | six turns per session, in memory, `DELETE /chat/session/{id}` |
| Personas | works | four tones, sent to the provider |
| Safety | works | instruction overrides and key requests refused; secrets and PII redacted |
| 2D face | works | `/avatar` |
| Robot visor face | works | `/robot2050`, drawn with canvas, no CDN |
| 3D model loader | works | `/avatar3d`, local `.glb`/`.vrm`, ARKit and VRoid morph names |
| Lip sync | works | WAV in, mouth-shape timeline out, plays against the audio |
| Capabilities report | works | `/capabilities` says what is on and what is missing |

## What needs a file or a binary from you

| Want | Needs | Where |
| --- | --- | --- |
| See your own face in 3D | a `.vrm` or `.glb` export | `static/avatar3d/models/avatar.vrm` |
| Hear the companion speak | Piper installed locally | `VOICE_ENABLED=true` |
| Talk to it by voice | faster-whisper installed | `VOICE_ENABLED=true` |
| Answers that hold Marathi | a model of 3 GB or more | `AI_MODEL=qwen3.5:4b` |
| Object detection | YOLO weights | not started |

## What does not exist yet

- A trained Tazvera model. The pipeline and dataset tooling are here; the model is not.
- Photorealistic 3D. The loader shows a real model; nothing generates one.
- Public deployment: no accounts, no database, no TLS. It is built to run on one machine.
- A physical robot. The queue is the seam a robot would poll.

## The honest summary

The foundation is real and tested: 764 automated tests, a server that starts,
pages that render, and failures that say what went wrong instead of pretending.
The parts that would make it look like 2050 — a photoreal face, a strong
Marathi model, a voice — need files and models that are not in this repository.
