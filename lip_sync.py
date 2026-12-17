"""Turn speech into mouth shapes.

Layer 5 of the 10D plan: a viseme timeline the avatar can play while the audio
runs. It reads the waveform, not the words, so it works in Marathi, Hindi and
English alike, and it needs no model and no network.

A viseme is a mouth shape; the six here are enough to look like speech.
"""

import io
import wave
from dataclasses import dataclass

VISEMES = ("rest", "A", "E", "I", "O", "U")

# How far each shape opens the mouth, for the avatar's mouth_open parameter.
MOUTH_OPEN = {"rest": 0.0, "A": 0.9, "E": 0.55, "I": 0.3, "O": 0.75, "U": 0.45}


@dataclass(frozen=True)
class VisemeFrame:
    index: int
    time_ms: int
    viseme: str
    amplitude: float
    mouth_open: float


def viseme_for(amplitude: float, brightness: float = 0.0) -> str:
    """Pick a mouth shape from loudness and high-frequency content.

    Louder and duller sounds open wider (A, O); quieter and brighter ones
    narrow (I, E). It is an approximation, and it says so: the shape follows
    the sound, not the phoneme.
    """
    level = max(0.0, min(1.0, float(amplitude)))
    bright = max(0.0, min(1.0, float(brightness)))

    if level < 0.04:
        return "rest"
    if level > 0.65 and bright < 0.5:
        return "A"
    if level > 0.55:
        return "O"
    if bright > 0.6:
        return "I"
    if bright > 0.3:
        return "E"
    return "U"


def read_wav(audio: bytes) -> tuple[int, int, bytes]:
    """Return (sample_rate, sample_width, pcm) for a mono or multi-channel WAV."""
    with wave.open(io.BytesIO(audio), "rb") as handle:
        rate = handle.getframerate()
        width = handle.getsampwidth()
        channels = handle.getnchannels()
        frames = handle.readframes(handle.getnframes())

    if channels > 1:
        # keep the first channel; the shape of speech is the same in both
        step = width * channels
        frames = b"".join(frames[i:i + width] for i in range(0, len(frames), step))

    return rate, width, frames


def _samples(pcm: bytes, width: int) -> list[int]:
    if width != 2:
        raise ValueError("Only 16-bit audio is supported.")

    values = []
    for index in range(0, len(pcm) - 1, 2):
        value = int.from_bytes(pcm[index:index + 2], "little", signed=True)
        values.append(value)
    return values


def visemes_from_wav(audio: bytes, frames_per_second: int = 25) -> list[VisemeFrame]:
    """Slice the audio into frames and give each one a mouth shape."""
    rate, width, pcm = read_wav(audio)
    samples = _samples(pcm, width)

    if not samples:
        return []

    window = max(1, rate // frames_per_second)
    loudest = max(1, max(abs(value) for value in samples))
    timeline: list[VisemeFrame] = []

    for index, start in enumerate(range(0, len(samples), window)):
        chunk = samples[start:start + window]
        if not chunk:
            break

        peak = max(abs(value) for value in chunk) / loudest
        # crude brightness: how much the sign flips inside the window
        flips = sum(
            1 for a, b in zip(chunk, chunk[1:]) if (a < 0) != (b < 0)
        )
        brightness = min(1.0, flips / max(1, len(chunk) / 3))

        viseme = viseme_for(peak, brightness)
        timeline.append(
            VisemeFrame(
                index=index,
                time_ms=int(index * 1000 / frames_per_second),
                viseme=viseme,
                amplitude=round(peak, 4),
                mouth_open=MOUTH_OPEN[viseme],
            )
        )

    return timeline
