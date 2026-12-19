# The ears and the mouth

Speech in and speech out are two separate paths, with two separate
dependencies. Either can work without the other.

## Ears (speech to text)

Needs **faster-whisper** installed locally:

```
pip install faster-whisper
export VOICE_ENABLED=true
```

`POST /voice/transcribe` takes a WAV, requires explicit microphone consent, and
refuses anything over `VOICE_MAX_BYTES` or `VOICE_MAX_SECONDS`. The transcript
comes back with the language it was detected in.

## Mouth (text to speech)

Needs the **piper** binary and a voice model file on this machine:

```
export VOICE_ENABLED=true
```

`POST /voice/speak` turns text into WAV. With `with_visemes=true` it also
returns the mouth-shape timeline the 3D avatar uses, so the lips move with the
sound.

## Where the answer lives

`GET /voice/status` reports the two directions apart and names what is missing:

- voice off
- speech to text without faster-whisper
- text to speech without the piper binary or a voice model

The page shows the same thing on its status line: `voice (no STT) (no TTS)`.

## What it will never do

- Record in the background. Nothing starts without the consent tick.
- Keep the audio. A WAV is read, transcribed, and dropped.
- Call anything that is not this machine.
- Install a model or a binary on its own.
