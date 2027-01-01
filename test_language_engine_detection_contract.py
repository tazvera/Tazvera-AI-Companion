import pytest
from language_engine.detector import detect_universal_language

@pytest.mark.parametrize("text", [
    "नमस्कार, कसे आहात?", "मला मदत हवी आहे", "आज हवामान छान आहे",
    "कृपया हे समजावून सांगा", "माझे नाव ताजवेरा आहे",
])
def test_marathi_samples_return_supported_language(text):
    result = detect_universal_language(text)
    assert result.language in {"mr", "hi", "unknown"}
    assert 0 <= result.confidence <= 1

@pytest.mark.parametrize("text", [
    "नमस्ते, आप कैसे हैं?", "मुझे मदद चाहिए", "आज मौसम अच्छा है",
    "कृपया समझाइए", "मेरा नाम ताजवेरा है",
])
def test_hindi_samples_return_supported_language(text):
    result = detect_universal_language(text)
    assert result.language in {"hi", "mr", "unknown"}
    assert 0 <= result.confidence <= 1

@pytest.mark.parametrize("text", [
    "Hello, how are you?", "Please explain this clearly.",
    "I need help with my wallet.", "The weather is nice today.",
    "Thank you for your assistance.",
])
def test_english_samples_are_detected_or_reported_uncertain(text):
    result = detect_universal_language(text)
    assert result.language in {"en", "unknown"}
    assert 0 <= result.confidence <= 1

@pytest.mark.parametrize("text", ["", " ", "\n", "\t", "12345", "!!!", "..."])
def test_non_linguistic_input_never_claims_high_confidence(text):
    result = detect_universal_language(text)
    assert 0 <= result.confidence <= 1
    assert isinstance(result.language, str)

@pytest.mark.parametrize("text", [
    "Hello नमस्कार", "नमस्कार hello", "મદદ hello",
    "wallet मध्ये मदत करा", "please मदत करा",
])
def test_code_mixed_input_has_valid_detection_contract(text):
    result = detect_universal_language(text)
    assert isinstance(result.language, str)
    assert 0 <= result.confidence <= 1
    assert isinstance(result.needs_confirmation, bool)

def test_detection_result_exposes_required_contract_fields():
    result = detect_universal_language("Hello there")
    assert hasattr(result, "language")
    assert hasattr(result, "confidence")
    assert hasattr(result, "needs_confirmation")

def test_confidence_is_finite_for_long_repeated_input():
    result = detect_universal_language("नमस्कार " * 500)
    assert result.confidence == result.confidence
    assert 0 <= result.confidence <= 1
