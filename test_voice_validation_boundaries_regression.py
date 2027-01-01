import io, wave
import pytest
from local_voice import AudioInputValidationError, VoiceConsentError, LocalVoiceEngine, inspect_wav_bytes, resolve_transcript_language

def wav_bytes(rate=8000, channels=1, width=2, seconds=1):
    stream = io.BytesIO()
    with wave.open(stream, "wb") as wav:
        wav.setnchannels(channels)
        wav.setsampwidth(width)
        wav.setframerate(rate)
        wav.writeframes(b"\0" * int(rate * channels * width * seconds))
    return stream.getvalue()

@pytest.mark.parametrize("rate", [8000, 16000, 22050, 44100, 48000])
def test_supported_sample_rates_have_expected_duration(rate):
    assert inspect_wav_bytes(wav_bytes(rate=rate)) == pytest.approx(1.0, abs=.01)

@pytest.mark.parametrize("channels", [1, 2])
def test_mono_and_stereo_wav_are_parsed(channels):
    assert inspect_wav_bytes(wav_bytes(channels=channels)) == pytest.approx(1.0, abs=.01)

@pytest.mark.parametrize("width", [1, 2, 3, 4])
def test_pcm_sample_widths_are_parsed(width):
    assert inspect_wav_bytes(wav_bytes(width=width)) == pytest.approx(1.0, abs=.01)

@pytest.mark.parametrize("payload", [b"", b"not wav", b"RIFF", b"RIFFxxxxWAVE"])
def test_malformed_wav_is_rejected(payload):
    with pytest.raises(AudioInputValidationError):
        inspect_wav_bytes(payload)

def test_payload_limit_is_checked_before_decode():
    payload = wav_bytes()
    with pytest.raises(AudioInputValidationError, match="byte limit"):
        inspect_wav_bytes(payload, max_bytes=len(payload)-1)

def test_exact_payload_limit_is_allowed():
    payload = wav_bytes()
    assert inspect_wav_bytes(payload, max_bytes=len(payload)) == pytest.approx(1.0, abs=.01)

def test_duration_limit_rejects_recording_over_limit():
    with pytest.raises(AudioInputValidationError, match="duration"):
        inspect_wav_bytes(wav_bytes(seconds=2), max_seconds=1)

def test_duration_equal_to_limit_is_allowed():
    assert inspect_wav_bytes(wav_bytes(seconds=2), max_seconds=2) == pytest.approx(2.0, abs=.01)

def test_voice_requires_literal_consent():
    engine = LocalVoiceEngine(stt_callable=lambda *_: ("hello", "en", .9))
    for consent in (False, 0, 1, "true", None):
        with pytest.raises(VoiceConsentError):
            engine.transcribe(wav_bytes(), microphone_consent=consent)

@pytest.mark.parametrize("preferred,transcript,backend,expected", [
    ("auto", "नमस्कार, कसे आहात?", "en", "mr"),
    ("auto", "नमस्ते, आप कैसे हैं?", "en", "hi"),
    ("auto", "hello there", "mr", "en"),
    ("hi", "hello there", "en", "hi"),
    ("mr", "hello there", "en", "mr"),
    ("auto", "123456", "xx", "en"),
])
def test_transcript_language_resolution(preferred, transcript, backend, expected):
    assert resolve_transcript_language(preferred, transcript, backend) == expected

def test_empty_transcript_is_not_returned_as_success():
    engine = LocalVoiceEngine(stt_callable=lambda *_: ("  ", "en", .9))
    with pytest.raises(AudioInputValidationError, match="empty transcript"):
        engine.transcribe(wav_bytes(), microphone_consent=True)

def test_confidence_is_bounded():
    engine = LocalVoiceEngine(stt_callable=lambda *_: ("hello", "en", 8.0))
    result = engine.transcribe(wav_bytes(), microphone_consent=True)
    assert 0 <= result.confidence <= 1
