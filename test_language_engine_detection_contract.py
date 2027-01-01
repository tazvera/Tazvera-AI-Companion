import pytest
from language_engine.detector import detect_universal_language


@pytest.mark.parametrize("text", [
    "नमस्कार, कसे आहात?", "मला मदत हवी आहे", "आज हवामान छान आहे",
    "कृपया हे समजावून सांगा", "माझे नाव ताजवेरा आहे",
    "नमस्ते, आप कैसे हैं?", "मुझे मदद चाहिए", "आज मौसम अच्छा है",
    "Hello, how are you?", "Please explain this clearly.",
])
def test_supported_language_samples_return_a_valid_result(text):
    result = detect_universal_language(text)
    assert isinstance(result.primary_language, str) and result.primary_language
    assert 0 <= result.confidence <= 1
    assert isinstance(result.requires_user_confirmation, bool)


@pytest.mark.parametrize("text", ["", " ", "\n", "\t", "12345", "!!!", "..."])
def test_non_linguistic_input_never_claims_high_confidence(text):
    result = detect_universal_language(text)
    assert 0 <= result.confidence <= 1
    assert result.requires_user_confirmation is True


@pytest.mark.parametrize("text", [
    "Hello नमस्कार", "नमस्कार hello", "મદદ hello",
    "wallet मध्ये मदत करा", "please मदत करा",
])
def test_code_mixed_input_has_valid_detection_contract(text):
    result = detect_universal_language(text)
    assert isinstance(result.primary_language, str)
    assert 0 <= result.confidence <= 1
    assert isinstance(result.requires_user_confirmation, bool)


def test_detection_result_exposes_real_contract_fields():
    result = detect_universal_language("Hello there")
    assert hasattr(result, "primary_language")
    assert hasattr(result, "confidence")
    assert hasattr(result, "requires_user_confirmation")


def test_confidence_is_finite_for_long_repeated_input():
    result = detect_universal_language("नमस्कार " * 500)
    assert result.confidence == result.confidence
    assert 0 <= result.confidence <= 1
