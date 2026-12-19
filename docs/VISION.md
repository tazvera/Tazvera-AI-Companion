# The eyes

Two different jobs, often confused:

- **Presence.** Is someone there, are they looking this way? This is local and
  cheap (a Haar cascade), and needs no model.
- **Description.** What is in front of the camera? This needs a vision model
  installed on the same machine.

Both are consent-gated, size-capped, and neither writes a frame to disk.

## The ten pieces

1. **Presence cues** — `POST /vision/analyze`, `/vision/sequence`,
   `/vision/movement`. No model, no storage, no identity.
2. **Description** — `POST /vision/describe` asks a local vision model what it
   sees. Loopback only.
3. **Look and ask** — `POST /vision/ask` describes the frame, then asks the local
   model the question with that description as context.
4. **Honest status** — `GET /vision/status` says whether it can describe and
   names every missing piece: vision off, no model, no backend.
5. **A short memory** — the last description is kept in memory for 60 seconds so
   a follow-up question does not re-upload the frame. Never on disk.
6. **Forget** — `POST /vision/forget` drops that description immediately.
7. **Ask again without the frame** — `use_last_scene: true` answers from the
   remembered scene, or `409` if nothing was seen recently.
8. **Both eyes at once** — `POST /vision/look` returns the presence cue and the
   description together; without a model it returns the cue and says why.
9. **The page** — a "What I see" panel: consent tick, Look, Ask about it, Use in
   chat, Forget what you saw. Opening it shows the reason when the eyes cannot
   describe.
10. **The report** — `/capabilities` carries `vision.model` and
    `vision.can_describe`, so one call answers "can this machine see".

## What it needs from you

A vision model, pulled by you, never by this project:

```
ollama pull llava
export VISION_MODEL=llava
export VISION_ENABLED=true
```

About 4–5 GB. If that is too much for the machine, nothing breaks: presence
cues still work, and every description endpoint says exactly what is missing.

## What it will never do

- Store a frame, a description, or an embedding of either.
- Recognise or name a person. There is no face database and no identity field.
- Call anything that is not loopback.
- Download a model on its own.
