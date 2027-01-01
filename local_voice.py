"""Local voice: speech to text and text to speech, on this machine only.

Ported from the v0.8.0 pack and extended here:

- the size and duration caps come from settings instead of module constants;
- a transcript with ``auto`` language is resolved through the language engine,
  so the caller gets a real answer instead of echoing "auto";
- a backend is required: if neither a callable nor a local binary is present,
  the call fails with a clear outage instead of returning fake audio or text.

Nothing in this module opens a network connection, and nothing runs without
explicit microphone consent.
"""

import base64
import io
import os
import shutil
import subprocess
import tempfile
import wave
from collections.abc import Callable
from dataclasses import dataclass

from language_engine import detect_universal_language

SUPPORTED_VOICE_LANGUAGES = frozenset({"en", "hi", "mr"})

DEFAULT_MAX_AUDIO_BYTES = 5 * 1024 * 1024
DEFAULT_MAX_DURATION_SECONDS = 60.0
MAX_SYNTHESIS_CHARACTERS = 2000
SYNTHESIS_TIMEOUT_SECONDS = 20


class VoiceConsentError(PermissionError):
    """Raised when audio is processed without explicit microphone consent."""


class AudioInputValidationError(ValueError):
    """Raised for an oversized, too long, or malformed audio payload."""


class VoiceEngineUnavailableError(RuntimeError):
    """Raised when no local STT or TTS backend is available."""


@dataclass(frozen=True)
class VoiceInputResult:
    transcript: str
    detected_language: str
    confidence: float
    duration_seconds: float
    backend: str


@dataclass(frozen=True)
class VoiceOutputResult:
    language: str
    audio_base64: str
    mime_type: str
    backend: str


def inspect_wav_bytes(
    wav_bytes: bytes,
    max_bytes: int = DEFAULT_MAX_AUDIO_BYTES,
    max_seconds: float = DEFAULT_MAX_DURATION_SECONDS,
) -> float:
    """Validate the WAV payload and return its duration in seconds."""
    if not wav_bytes:
        raise AudioInputValidationError("Audio payload cannot be empty.")

    if len(wav_bytes) > max_bytes:
        raise AudioInputValidationError(
            f"Audio payload exceeds the {max_bytes}-byte limit."
        )

    try:
        with wave.open(io.BytesIO(wav_bytes), "rb") as handle:
            frames = handle.getnframes()
            rate = handle.getframerate()
            if rate <= 0:
                raise AudioInputValidationError("Invalid WAV sample rate.")
            duration = frames / float(rate)
    except (wave.Error, EOFError) as error:
        raise AudioInputValidationError(f"Invalid WAV audio: {error}") from None

    if duration <= 0.0:
        raise AudioInputValidationError("Audio duration must be greater than zero.")

    if duration > max_seconds:
        raise AudioInputValidationError(
            f"Audio duration ({duration:.1f}s) exceeds the {max_seconds}s limit."
        )

    return round(duration, 3)


def resolve_transcript_language(
    requested: str, transcript: str, backend_language: str
) -> str:
    """Decide which language the transcript is in.

    An explicit choice wins; ``auto`` is resolved from the transcript itself,
    and the backend's own guess is the last resort.
    """
    if requested in SUPPORTED_VOICE_LANGUAGES:
        return requested

    detected = detect_universal_language(transcript).primary_language
    if detected in SUPPORTED_VOICE_LANGUAGES:
        return detected

    if backend_language in SUPPORTED_VOICE_LANGUAGES:
        return backend_language

    return "en"


class LocalVoiceEngine:
    """Consent-gated, offline speech to text and text to speech."""

    def __init__(
        self,
        stt_callable: Callable[[bytes, str], tuple[str, str, float]] | None = None,
        tts_callable: Callable[[str, str], bytes] | None = None,
        piper_binary: str = "piper",
        piper_model_path: str = "",
        max_audio_bytes: int = DEFAULT_MAX_AUDIO_BYTES,
        max_duration_seconds: float = DEFAULT_MAX_DURATION_SECONDS,
    ) -> None:
        self._stt_callable = stt_callable
        self._tts_callable = tts_callable
        self.piper_binary = piper_binary
        self.piper_model_path = piper_model_path
        self.max_audio_bytes = max_audio_bytes
        self.max_duration_seconds = max_duration_seconds

    def transcribe(
        self,
        wav_bytes: bytes,
        microphone_consent: bool = False,
        preferred_language: str = "auto",
    ) -> VoiceInputResult:
        if microphone_consent is not True:
            raise VoiceConsentError(
                "Explicit microphone consent is required before processing voice."
            )

        duration = inspect_wav_bytes(
            wav_bytes, self.max_audio_bytes, self.max_duration_seconds
        )

        requested = (preferred_language or "auto").strip().lower()
        if requested != "auto" and requested not in SUPPORTED_VOICE_LANGUAGES:
            raise AudioInputValidationError(
                f"Unsupported voice language {requested!r}. Supported: en, hi, mr."
            )

        if self._stt_callable is not None:
            text, backend_language, confidence = self._stt_callable(wav_bytes, requested)
            clean_text = (text or "").strip()
            if not clean_text:
                raise AudioInputValidationError("The local STT returned an empty transcript.")

            return VoiceInputResult(
                transcript=clean_text,
                detected_language=resolve_transcript_language(
                    requested, clean_text, backend_language
                ),
                confidence=round(max(0.0, min(0.98, float(confidence))), 4),
                duration_seconds=duration,
                backend="local_stt_callable",
            )

        try:
            from faster_whisper import WhisperModel  # type: ignore
        except ImportError:
            raise VoiceEngineUnavailableError(
                "No local STT runtime: faster-whisper is not installed and no "
                "callable was injected."
            ) from None

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as temp_wav:
            temp_wav.write(wav_bytes)
            temp_wav.flush()

            model = WhisperModel("small", device="cpu", compute_type="int8")
            segments, info = model.transcribe(
                temp_wav.name, language=None if requested == "auto" else requested
            )
            transcript = " ".join(segment.text.strip() for segment in segments).strip()
            if not transcript:
                raise AudioInputValidationError("The local STT returned an empty transcript.")

            backend_language = getattr(
                info, "language", requested if requested != "auto" else "en"
            )
            probability = float(getattr(info, "language_probability", 0.85))

        return VoiceInputResult(
            transcript=transcript,
            detected_language=resolve_transcript_language(
                requested, transcript, backend_language
            ),
            confidence=round(min(0.98, probability), 4),
            duration_seconds=duration,
            backend="faster_whisper_local",
        )

    def synthesize(self, text: str, language: str = "en") -> VoiceOutputResult:
        clean_text = (text or "").strip()

        if not clean_text:
            raise AudioInputValidationError("Cannot synthesize empty text.")

        if len(clean_text) > MAX_SYNTHESIS_CHARACTERS:
            raise AudioInputValidationError(
                f"Text exceeds the {MAX_SYNTHESIS_CHARACTERS}-character limit."
            )

        chosen = (language or "en").strip().lower()
        if chosen not in SUPPORTED_VOICE_LANGUAGES:
            raise AudioInputValidationError(
                f"Unsupported TTS language {chosen!r}. Supported: en, hi, mr."
            )

        if self._tts_callable is not None:
            audio = self._tts_callable(clean_text, chosen)
            if not audio:
                raise VoiceEngineUnavailableError("The local TTS callable returned no audio.")

            return VoiceOutputResult(
                language=chosen,
                audio_base64=base64.b64encode(audio).decode("ascii"),
                mime_type="audio/wav",
                backend="local_tts_callable",
            )

        binary = shutil.which(self.piper_binary)
        model_ready = bool(self.piper_model_path) and os.path.exists(self.piper_model_path)

        if not binary or not model_ready:
            raise VoiceEngineUnavailableError(
                "No local TTS runtime: the Piper binary or its voice model is not "
                "configured."
            )

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=True) as output_wav:
            completed = subprocess.run(
                [binary, "--model", self.piper_model_path, "--output_file", output_wav.name],
                input=clean_text.encode("utf-8"),
                capture_output=True,
                timeout=SYNTHESIS_TIMEOUT_SECONDS,
                check=False,
            )

            if completed.returncode != 0:
                raise VoiceEngineUnavailableError("Local Piper synthesis failed.")

            output_wav.seek(0)
            audio = output_wav.read()

        if not audio:
            raise VoiceEngineUnavailableError("Local Piper produced no audio.")

        return VoiceOutputResult(
            language=chosen,
            audio_base64=base64.b64encode(audio).decode("ascii"),
            mime_type="audio/wav",
            backend="piper_local",
        )


def voice_status(
    config,
    stt_present: bool,
    tts_present: bool,
) -> dict:
    """Why the ears or the mouth cannot work, in one place.

    Speech in and speech out fail for different reasons, so they are reported
    separately rather than as one boolean.
    """
    enabled = bool(getattr(config, "voice_enabled", False))

    reasons = []
    if not enabled:
        reasons.append("Voice is off: set VOICE_ENABLED=true.")

    if not stt_present:
        reasons.append(
            "Speech to text needs faster-whisper installed locally."
        )
    if not tts_present:
        reasons.append(
            "Text to speech needs the piper binary and a voice model file."
        )

    return {
        "enabled": enabled,
        "speech_to_text": bool(enabled and stt_present),
        "text_to_speech": bool(enabled and tts_present),
        "reasons": reasons,
        "max_audio_bytes": getattr(config, "voice_max_bytes", 0),
        "max_seconds": getattr(config, "voice_max_seconds", 0),
    }
