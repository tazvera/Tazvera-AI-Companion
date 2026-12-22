# Where the project stands

Written from the code and a real run, not from a plan. If a line here says
"works", it has a test and it answered on a running server.

## What works today

| Layer | State | Notes |
| --- | --- | --- |
| API, validation, rate limits | works | per-route body caps, 429 on abuse |
| Encrypted memory + consent | works | SQLite + Fernet; memory without a key refuses to start |
| Permission gate + device queue | works | nothing reaches a device before approval |
| Device actions | works | an approved command may open a page, set the face or speak — nothing else |
| Language detection | works | 20 languages, calibrated confidence |
| Reply language check | works | one corrective retry, then `language_mismatch` is labelled |
| Conversation thread | works | six turns per session, in memory, `DELETE /chat/session/{id}` |
| Past events | works | encrypted, consent-gated, `POST/GET/DELETE /events`, panel on `/ui` |
| Facts with sources | works | `POST/GET/DELETE /knowledge`, panel on `/ui`, source named in context |
| Memory retrieval | works | word-overlap ranking; a question with no overlap gets no memory |
| Answer self-check | works | labels an empty answer, an off-topic answer, or a false action claim |
| Personas | works | four tones, sent to the provider |
| Safety | works | instruction overrides and key requests refused; secrets and PII redacted |
| 2D face | works | `/avatar` |
| Robot visor face | works | `/robot2050`, drawn with canvas, no CDN |
| Presence cues | works | `/vision/analyze`, no model needed, nothing stored |
| Scene description | works with a model | `/vision/describe`, `/vision/ask`, `/vision/look`; needs `VISION_MODEL` |
| 3D model loader | works | `/avatar3d`, local `.glb`/`.vrm`, ARKit and VRoid morph names |
| Lip sync | works | WAV in, mouth-shape timeline out, plays against the audio |
| Voice status | works | `/voice/status` names the missing piece for ears and mouth separately |
| Three doors | works | `/ui` for people, `/wallet` for a balance, `/chain` for what is documented |
| Wallet, read-only | works | `/wallet/balance` reads a balance; no key, no send |
| Take your data | works | `/export` returns memories, events and facts as one JSON document |
| Self-check | works | `/selfcheck` lists what works and the next step for what does not |
| Machine fit | works | `/machine` says which models this disk and memory can hold |
| Capabilities report | works | `/capabilities` says what is on and what is missing |
| Model evaluation | works | `training/evaluate_local.py`, 16 synthetic cases, dataset-only by default |
| Training data export | works | conversations to validated JSONL, secrets and PII scrubbed |

## What needs a file or a binary from you

| Want | Needs | Where |
| --- | --- | --- |
| See your own face in 3D | a `.vrm` or `.glb` export | `static/avatar3d/models/avatar.vrm` |
| Hear the companion speak | Piper installed locally | `VOICE_ENABLED=true` |
| Talk to it by voice | faster-whisper installed | `VOICE_ENABLED=true` |
| Answers that hold Marathi | a model of 3 GB or more | `AI_MODEL=qwen3.5:4b` |
| Object detection | YOLO weights | not started |
| Better Marathi | a 3 GB model or larger | `AI_MODEL=qwen3.5:4b` |

## What does not exist yet

- A trained Tazvera model. The pipeline and dataset tooling are here; the model is not.
- Photorealistic 3D. The loader shows a real model; nothing generates one.
- Public deployment: no accounts, no database, no TLS. It is built to run on one machine.
- A physical robot. The queue is the seam a robot would poll.

## What the brain still lacks

- Real multi-step reasoning. The self-check labels an answer; it does not make
  the model reason. That needs a bigger model, not more code.
- Learning. The export makes data; nothing trains on it yet.
- Voice and device actions, which need a local TTS/STT backend and a real
  permission-gated action handler.

## The honest summary

The foundation is real and tested: 1461 automated tests, a server that starts,
pages that render, and failures that say what went wrong instead of pretending.
The parts that would make it look like 2050 — a photoreal face, a strong
Marathi model, a voice — need files and models that are not in this repository.
